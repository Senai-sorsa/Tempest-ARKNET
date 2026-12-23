"""V3 s1.184 (opt-in): random numbers above 18 km that change along a corridor and from launch hour to launch hour.

Served port of docs/ideas/upper_levels_2026-12-22/scripts_along_track/corridor_noise.py (numpy only, no refit).
low(...)  19-34 km: the standard normal vectors of StratExt.sample for every anchor, mixed between anchors by the learned
          place-dependent fields of kernels4.npz (c4_wave_kernels.py, fit 2016-19).
high(...) above 34 km: the vectors of one F1a draw (keys [seed, 34], [seed, 35], [seed, 36]) for every anchor, mixed by one
          plain kernel .778 exp(-(chord / 1381 km)^.946) exp(-hours / 57) (u3_simple_kernel.py, u2_lidar_nights.py).
Each anchor's vectors stay iid N(0, 1), so each column keeps its spread and height links; row 0 (the first anchor at the
first launch hour) is exactly the array the served seed gives.
"""
from __future__ import annotations

import numpy as np

K0, M = 5, 5
HIGH = (.778, 1380.691, .946, 57.)
LOW_LEVELS = 12                     # 19-30 km of strat_ext.EXT_M feed the weight net (u, v, T: 36 log spreads)


def _sig(x):
    return 1 / (1 + np.exp(-x))


def chord(la, lo):
    la, lo = np.radians(la), np.radians(lo)
    x = np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]
    return 6371. * np.sqrt(np.maximum(((x[:, None] - x[None]) ** 2).sum(-1), 0))


def load(path) -> dict:
    with np.load(path) as z:
        return {k: z[k] for k in z.files}


def features(la, doy, lsd):
    """doy: the c4 season phase, (hours since 1970 / 24) mod 365.2425."""
    s, p = np.sin(np.radians(la)), doy * 2 * np.pi / 365.2425
    return np.c_[la / 60, np.abs(la) / 60, np.cos(np.radians(3 * la)), np.cos(p) * s, np.sin(p) * s, np.cos(2 * p), np.sin(2 * p), lsd]


def weights(k, F):
    """(anchors, fields + 1, modes); the last field is never shared."""
    x = (F - k["mu"]) / k["sg"]
    h = x @ k["f_0_weight"].T + k["f_0_bias"]
    h = h * _sig(h)
    y = (h @ k["f_2_weight"].T + k["f_2_bias"]).reshape(len(F), K0 + M + 1, 8) @ k["g"] + k["b"]
    y = np.exp(y - y.max(1, keepdims=True))
    return y / y.sum(1, keepdims=True)


def low_cov(k, la, lo, hours, doy, lsd):
    """(modes, anchors, anchors) correlation of each vertical mode between anchors."""
    c = np.maximum(chord(la, lo), 1e-2)
    H = np.maximum(np.abs(hours[:, None] - hours[None]), 1e-3)
    dh = hours[:, None] - hours[None]
    dl = np.abs(la[:, None] - la[None]) * 111.2
    dn = np.radians((lo[:, None] - lo[None] + 180) % 360 - 180)
    K = [np.exp(-(c / np.exp(k["L"][i])) ** (2 * _sig(k["p"][i])) - (dl / np.exp(k["M"][i])) ** 2
                - (H / np.exp(k["t"][i])) ** (2 * _sig(k["r"][i]))) for i in range(K0)]
    K += [np.cos((i + 1) * dn - k["wo"][i] * dh / 24) * np.exp(-(dl / np.exp(k["wM"][i])) ** 2 - np.abs(dh) / np.exp(k["wt"][i])
                                                             - (c / np.exp(k["wL"][i])) ** 2) for i in range(M)]
    w = np.sqrt(weights(k, features(la, doy, lsd)))
    C = np.einsum("akm,bkm,kab->mab", w[:, :-1], w[:, :-1], np.array(K))
    i = np.arange(len(la))
    C[:, i, i] = 1.
    return C


def low(k, Lg, la, lo, hours, doy, lsd, n, seed):
    """Lg: the served height-link factor (StratExt.L); lsd (anchors, 36): member-mean log predicted spread of u, v, T at
    19-30 km. -> (anchors, n, 42) standard normal vectors for StratExt.sample's e; row 0 = default_rng(seed)'s draw."""
    Q = np.linalg.solve(Lg, k["V"] * np.sqrt(k["lam"]))
    u, _, vt = np.linalg.svd(Q)
    Q = u @ vt
    A = len(la)
    z = np.stack([np.random.default_rng(seed if a == 0 else [seed, 1184, a]).standard_normal((n, len(Q))) for a in range(A)]) @ Q
    L = np.linalg.cholesky(low_cov(k, la, lo, hours, doy, lsd) + 1e-9 * np.eye(A))
    e = np.einsum("mab,bnm->anm", L, z) @ Q.T
    e[0] = np.random.default_rng(seed).standard_normal((n, len(Q)))
    return e


def high(key, shape, la, lo, hours):
    """key: the served seed list, e.g. [seed, 34]. -> ((anchors, *shape), C); row 0 = default_rng(key)'s draw."""
    s, L, p, tau = HIGH
    A = len(la)
    C = s * np.exp(-(chord(la, lo) / L) ** p - np.abs(hours[:, None] - hours[None]) / tau)
    C[np.arange(A), np.arange(A)] = 1.
    z = np.stack([np.random.default_rng(list(key) + ([] if a == 0 else [1184, a])).standard_normal(shape) for a in range(A)])
    e = np.einsum("ab,b...->a...", np.linalg.cholesky(C), z)
    e[0] = z[0]
    return e, C
