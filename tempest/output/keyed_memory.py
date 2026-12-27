"""mr.48 (C5) opt-in: memory in time and space without a chain. Nothing calls it unless asked.

Noise of member m is a fixed kernel over keyed nodes: for each height pattern k, z(t, place) = sum over nodes j of K((t - t_j) / s_k) c_j(place),
divided by its size, where the nodes are 6 h apart, drawn day by day from the stream [seed, STREAM, k, day], and c_j(place) is a sum of J waves on
the sphere whose lengths give the likeness exp(-distance / L_k). A value therefore depends on (seed, member, time, place) only: any order of calls,
and any set of times and places, gives the same members, and nothing has to be kept between calls.

corridor form: z per variable and pattern, tied inside the column by the belt's own pattern-to-pattern matrix, gives the order in which the column's
own values are dealt to the members at each height (values unchanged, so every single-height score is unchanged).
latent form: the same noise with one time and one length scale feeds the generator (GlobalAtmosphere.sample(noise=...)).
Table (scripts/global/v3_mr48_memory.py fit): E (belt, 3, 44, 44) patterns, wt (44,), belts, C (belt, 132, 132), s_h and L_km (belt, 3, 44), latent (2,)."""
from __future__ import annotations

import functools

import numpy as np

STREAM, WAVES, NODE_H, REACH = 1248, 48, 6.0, 4.0     # REACH: the kernel is cut at this many scales
KM = 6371.0
V = ("u", "v", "T")


def hours(when) -> float:
    return float(np.datetime64(when, "s").astype(np.int64)) / 3600.0


@functools.lru_cache(maxsize=256)
def _waves(k: int):
    """(WAVES, 3) wave vectors x L for the likeness exp(-d / L): lengths at the quantile midpoints of the 3-D Cauchy law, directions spread evenly"""
    r = np.geomspace(1e-3, 1e5, 20000); cdf = 2 / np.pi * (np.arctan(r) - r / (1 + r * r)); q = np.interp((np.arange(WAVES) + .5) / WAVES, cdf, r)
    rng = np.random.default_rng([STREAM, 7, k]); i = rng.permutation(WAVES); c = 1 - (i + .5) / WAVES; ph = i * np.pi * (3 - 5 ** .5)   # one half of the sphere: +w and -w are one wave
    d = np.stack([np.sqrt(1 - c * c) * np.cos(ph), np.sqrt(1 - c * c) * np.sin(ph), c], 1)
    Q, _ = np.linalg.qr(rng.standard_normal((3, 3))); return q[:, None] * (d @ Q)


def place(lat, lon):
    la, lo = np.radians(float(lat)), np.radians(float(lon)); return np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])


def _nodes(t, s):
    """node numbers and kernel weights (squares sum to 1) around t (hours)"""
    j = np.arange(int(np.floor((t - REACH * s) / NODE_H)), int(np.ceil((t + REACH * s) / NODE_H)) + 1); w = np.exp(-np.abs(t - j * NODE_H) / s)
    return j, w / np.sqrt((w * w).sum())


def likeness_time(lag, s, t0=0.0):
    """correlation of z at t0 and t0 + lag hours"""
    (i, a), (j, b) = _nodes(t0, s), _nodes(t0 + lag, s); _, p, q = np.intersect1d(i, j, return_indices=True); return float((a[p] * b[q]).sum())


def likeness_space(p0, p1, L, k):
    """correlation of z at two places, as the finite set of waves gives it"""
    return float(np.cos(_waves(k) @ (p1 - p0) * (KM / L)).mean())


def noise(seed, t, xyz, s, L, k, members, width):
    """-> (members, width) standard normal numbers for stream k. s, L: scalars, or (width,) for one scale per column. Members come in blocks of 100,
    each block with its own stream, so member i is the same for every number of members."""
    s, L = (np.broadcast_to(np.asarray(a, float), (width,)) for a in (s, L)); out = np.zeros((members, width)); per = int(24 / NODE_H); W = _waves(k)
    jw = [_nodes(t, a) for a in s]; lo, hi = min(j[0] for j, _ in jw), max(j[-1] for j, _ in jw)
    arg = W @ xyz * KM; ang = arg[:, None] / L; f = np.concatenate([np.cos(ang), np.sin(ang)]) / np.sqrt(WAVES)                        # (2 J, width)
    w = np.zeros((width, hi - lo + 1))
    for c, (j, a) in enumerate(jw):
        w[c, j - lo] = a
    for day in range(lo // per, hi // per + 1):
        a, b = max(lo, day * per), min(hi, day * per + per - 1); g = w[:, a - lo:b - lo + 1]
        for blk in range(-(-members // 100)):
            c = np.random.default_rng([int(seed), STREAM, int(k), day + 10 ** 6, blk]).standard_normal((per, 100, width, 2 * WAVES), np.float32)[a - day * per:b - day * per + 1]
            m = min(100, members - 100 * blk); out[100 * blk:100 * blk + m] += np.einsum("jmcq,qc,cj->mc", c, f.astype(np.float32), g.astype(np.float32), optimize=True)[:m]   # whole block, then cut: same to the bit
    return out


def load(path) -> dict:
    with np.load(path) as z:
        return {k: z[k].astype(float) if z[k].dtype.kind == "f" else z[k] for k in z.files}


def belt(M, lat) -> int:
    return int(np.clip(np.searchsorted(M["belts"], abs(float(lat)), "right") - 1, 0, len(M["E"]) - 1))


def patterns(M, seed, when, lat, lon, members):
    """-> (members, 3, 44) pattern amplitudes of unit size, tied inside the column"""
    b, t, p = belt(M, lat), hours(when), place(lat, lon); full = -(-members // 100) * 100; z = np.empty((full, 3, 44))
    for k in range(44):
        z[:, :, k] = noise(seed, t, p, M["s_h"][b][:, k], M["L_km"][b][:, k], k, full, 3)
    z = z.reshape(-1, 100, 132)
    return np.concatenate([q @ M["C"][b] for q in z]).reshape(full, 3, 44)[:members]


def deal(M, x, seed, when, lat, lon):
    """x (n, 3, 44): the column's own u, v, T -> index (n, 3, 44): the dealt values are take_along_axis(x, index, 0)"""
    x = np.asarray(x, float); b = belt(M, lat); E, wt = M["E"][b], M["wt"]; d = x - x.mean(0)
    sd = np.einsum("mvh,vkh->mvk", d * wt, E).std(0); o = np.einsum("mvk,vkh->mvh", patterns(M, seed, when, lat, lon, len(x)) * sd, E) / wt
    rank = o.argsort(0, kind="stable").argsort(0, kind="stable"); return np.take_along_axis(x.argsort(0, kind="stable"), rank, 0)


def latent(M, ga, seed, when, lat, lon, n, scales=None):
    """generator noise (eps, chi) for GlobalAtmosphere.sample(n=n, noise=...); scales (hours, km) default M["latent"]"""
    from scipy.stats import chi2, norm
    s, L = M["latent"] if scales is None else scales; N = ga.noise_rows(n); dc = ga.chi_dims if ga.nu else 1
    z = noise(seed, hours(when), place(lat, lon), s, L, 99, N, ga.noise_dim + (dc if ga.nu else 0))
    chi = np.clip(chi2.ppf(np.clip(norm.cdf(z[:, ga.noise_dim:]), 1e-9, 1 - 1e-9), ga.nu), 1e-6, None) if ga.nu else np.ones((N, 1))
    return z[:, :ga.noise_dim].astype(np.float32), chi.astype(np.float32)
