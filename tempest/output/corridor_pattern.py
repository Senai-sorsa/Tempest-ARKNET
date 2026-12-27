"""V3 s1.199 opt-in: a likeness per height pattern for corridors (tempest_arknet.corridor.CORRIDOR_PATTERN).

Corridor ties its anchors with one 985 km kernel on the net's random codes, so columns 200 km apart have almost the
same 1 km wind steps; balloon pairs up to 2021 say small patterns are much less alike (pattern 8: .29-.68 at
100-300 km, the kernel .94-.98). With this option every anchor (and every launch hour) keeps exactly its own values
at each net height; only their order among the members changes. The order comes from one joint draw per height
pattern over all anchors and launch hours: each item's fresh, independent members w_b (another seed), tied per
pattern k by R_k[a, b] = exp(-(d_ab / L_k) ** p_k) * exp(-(|dt_ab| / tau_k) ** q_k), z_a = sum_b root(R_k)[a, b] w_b
(symmetric root), then each item's own values dealt in that order. Half way between anchors the members are blended
per pattern (each pattern's spread kept), not as finished profiles: `halfway` gives the change to add to the
finished VP blend at the net heights.

Copies of docs/ideas/upper_levels_2026-12-22/scripts_flight/n4_track.py (joint draw, pattern blend) with the
distance law n1_law.npz (E, wt, belts, L, p) and, for launch hours, the time law m3_law.npz (tau, p) of s1.198,
both copied unchanged to data/kit/v3/s1199 (same pattern basis E).

s1.199 v3 opt-in: a law folder may hold opts.json {"share_uv": true}; then v takes u's member order at each anchor and
height (each re-dealt member keeps its own tool u-v pair). Without opts.json nothing changes (bit for bit).
"""
from __future__ import annotations

import functools
import json
import os

import numpy as np

FLAG = "corridor-pattern-s1199-joint-per-pattern"
V = ("u", "v", "T")


@functools.lru_cache(maxsize=2)
def load(path: str) -> dict:
    """path: folder with n1_law.npz and m3_law.npz. Raises FileNotFoundError when one is missing."""
    d = np.load(os.path.join(path, "n1_law.npz"))
    t = np.load(os.path.join(path, "m3_law.npz"))
    if not np.array_equal(d["E"], t["E"]):
        raise ValueError("n1_law.npz and m3_law.npz must share one pattern basis E")
    o = os.path.join(path, "opts.json")
    share = False
    if os.path.exists(o):
        with open(o, encoding="utf-8") as f:
            share = bool(json.load(f).get("share_uv", False))
    return dict(E=d["E"].astype(float), wt=d["wt"].astype(float), belts=d["belts"].astype(float),
                L=d["L"].astype(float), p=d["p"].astype(float), tau=t["tau"].astype(float), q=t["p"].astype(float),
                share_uv=share)


def belt(M: dict, lat: float) -> int:
    return int(np.clip(np.searchsorted(M["belts"], abs(float(lat)), "right") - 1, 0, len(M["E"]) - 1))


def amps(x, b: int, M: dict):
    """x (..., n, 3, 44) -> pattern amplitudes of the departures from the member mean, same shape."""
    x = np.asarray(x, float)
    return np.einsum("...mvh,vkh->...mvk", (x - x.mean(-3, keepdims=True)) * M["wt"], M["E"][b])


def likeness(D_km, dt_h, b: int, M: dict):
    """(A, A) distances and time gaps -> R (3, 44, A, A) per variable and pattern."""
    D = np.abs(np.asarray(D_km, float))[None, None]
    T = np.abs(np.asarray(dt_h, float))[None, None]
    L, p, tau, q = (M[k][b][:, :, None, None] for k in ("L", "p", "tau", "q"))
    return np.exp(-(D / L) ** p) * np.exp(-(T / tau) ** q)


def joint_order(X, W, D_km, dt_h, b: int, M: dict):
    """X (A, n, 3, 44): each item's own u, v, T (the values to keep); W: the same of fresh independent draws.
    -> idx (A, n, 3, 44): item a's re-dealt values are take_along_axis(X[a], idx[a], 0)."""
    X = np.asarray(X, float)
    R = likeness(D_km, dt_h, b, M)
    ev, U = np.linalg.eigh(R)
    root = np.einsum("vkai,vki,vkbi->vkab", U, np.sqrt(np.maximum(ev, 0.0)), U)
    Y = np.einsum("vkab,bmvk->amvk", root, amps(W, b, M))
    o = X.mean(1, keepdims=True) + np.einsum("amvk,vkh->amvh", Y, M["E"][b]) / M["wt"]
    rank = o.argsort(1, kind="stable").argsort(1, kind="stable")
    idx = np.take_along_axis(X.argsort(1, kind="stable"), rank, 1)
    if M.get("share_uv", False):
        idx[:, :, 1] = idx[:, :, 0]     # v follows u's member order: each slot gets one tool member's u and v
    return idx


def halfway(Xa, Xb, w1: float, b: int, M: dict):
    """Members of two anchors (n, 3, 44) at weight w1 of the second -> (n, 3, 44): the pattern blend minus the finished
    VP blend (what Corridor._column does) at the net heights."""
    from tempest.profiles.vp_kriging import vp_blend
    Xa, Xb = np.asarray(Xa, float), np.asarray(Xb, float)
    n = len(Xa)
    w = np.array([1.0 - w1, w1])
    fin = vp_blend(np.stack([Xa.reshape(n, -1), Xb.reshape(n, -1)]), w).reshape(Xa.shape)
    Q = vp_blend(np.stack([amps(Xa, b, M).reshape(n, -1), amps(Xb, b, M).reshape(n, -1)]), w).reshape(Xa.shape)
    pt = (w[0] * Xa.mean(0) + w[1] * Xb.mean(0)) + np.einsum("mvk,vkh->mvh", Q, M["E"][b]) / M["wt"]
    return pt - fin


def to_heights(corr, z44, zs, taper_m: float = 2000.0):
    """corr (n, 3, 44) on heights z44 (m MSL, rising) -> (n, 3, len(zs)): linear in height, held below the lowest net
    height, brought linearly to 0 over taper_m above the highest (no step at the top of the net)."""
    zs = np.asarray(zs, float)
    z44 = np.asarray(z44, float)
    zz = np.append(z44, z44[-1] + taper_m)
    c = np.concatenate([np.asarray(corr, float), np.zeros(np.shape(corr)[:2] + (1,))], 2)
    zc = np.clip(zs, zz[0], zz[-1])
    i = np.clip(np.searchsorted(zz, zc, "right") - 1, 0, len(zz) - 2)
    f = (zc - zz[i]) / (zz[i + 1] - zz[i])
    return c[:, :, i] * (1 - f) + c[:, :, i + 1] * f
