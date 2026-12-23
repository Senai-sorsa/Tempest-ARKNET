"""V3 s1.198 opt-in: a memory per height pattern for launch windows (tempest_arknet.corridor.WINDOW_MEMORY).

The corridor chains its launch hours with one 57 h clock on the net's random codes, so small wind features (1 km
steps) hardly change between two launch hours. With this option each later launch hour keeps exactly its own values
at each net height; only their order among the members changes. The order comes from the previous launch hour
through a memory measured on balloon pairs up to 2021, by latitude belt and height pattern, plus a fresh part from a
draw with another seed: lags up to 9 h (and any lag without a matrix) by the smooth law r = exp(-(lag / tau) ** p)
(m3_law.npz), from 12 h by the pattern-to-pattern matrix (m5_matrix.npz) where it has the lag.

Copy of docs/ideas/upper_levels_2026-12-22/scripts_flight/m7_tool_window.py (the per-case step), on the net's 44
heights (the memory files' heights). Files: m1_memory.npz (E, sd, wt, belts), m3_law.npz (tau, p), m5_matrix.npz
(K, A{belt}_{lag}, B{belt}_{lag}), copied unchanged to data/kit/v3/s1198.
"""
from __future__ import annotations

import functools
import os

import numpy as np

FLAG = "window-memory-s1198-per-pattern"
MATRIX_FROM_H = 12.0     # plan row: lags to 9 h by the law, from 12 h by the matrix
V = ("u", "v", "T")


@functools.lru_cache(maxsize=2)
def load(path: str) -> dict:
    """path: folder with m1_memory.npz, m3_law.npz, m5_matrix.npz. Raises FileNotFoundError when one is missing."""
    m1 = np.load(os.path.join(path, "m1_memory.npz"))
    law = np.load(os.path.join(path, "m3_law.npz"))
    mm = dict(np.load(os.path.join(path, "m5_matrix.npz")))
    return dict(E=m1["E"].astype(float), sd=m1["sd"].astype(float), wt=m1["wt"].astype(float), belts=m1["belts"].astype(float),
                tau=law["tau"].astype(float), p=law["p"].astype(float), K=int(mm.pop("K")), MM=mm)


def belt(M: dict, lat: float) -> int:
    return int(np.clip(np.searchsorted(M["belts"], abs(float(lat)), "right") - 1, 0, len(M["E"]) - 1))


def order(z0, z1, fr, lat, lag_h, M):
    """z0: (n, 3, 44) u, v, T of the previous launch hour (as served); z1: the same of this hour (the values to keep);
    fr: the same of a fresh draw (another seed) at this hour. -> (idx (n, 3, 44), how): this hour's re-dealt values are
    take_along_axis(z1, idx, 0), each height's own set of values; how = "law" or "matrix"."""
    z0, z1, fr = (np.asarray(a, float) for a in (z0, z1, fr))
    n = len(z1)
    b = belt(M, lat)
    E, wt, lag = M["E"][b], M["wt"], abs(float(lag_h))
    p = np.einsum("mvh,vkh->mvk", (z0 - z0.mean(0)) * wt, E)
    q = np.einsum("mvh,vkh->mvk", (fr - fr.mean(0)) * wt, E)
    r = np.exp(-(lag / M["tau"][b]) ** M["p"][b])
    y = r * p + np.sqrt(np.clip(1 - r ** 2, 0, None)) * q
    how = "law"
    key = int(round(lag))
    if lag >= MATRIX_FROM_H and abs(lag - key) < 1e-6 and f"A{b}_{key}" in M["MM"]:
        K = M["K"]
        sc = M["sd"][b][:, :K]
        F = lambda a: (a[:, :, :K] / sc).reshape(n, -1)
        y[:, :, :K] = (F(p) @ M["MM"][f"A{b}_{key}"].T + F(q) @ M["MM"][f"B{b}_{key}"].T).reshape(n, 3, K) * sc
        how = "matrix"
    o = z1.mean(0) + np.einsum("mvk,vkh->mvh", y, E) / wt
    rank = o.argsort(0, kind="stable").argsort(0, kind="stable")
    idx = np.take_along_axis(z1.argsort(0, kind="stable"), rank, 0)
    return idx, how


def redeal(atm: dict, idx) -> dict:
    """atm: the corridor's per-anchor dict (u, v, T, RH (n, 44); t2m, sp, rh2m (n,)) -> a new dict with u, v, T
    re-dealt by idx, RH with T's order, the surface values with the lowest height's T order. p, rho are left for
    the caller to recompute from the new T."""
    out = dict(atm)
    for i, k in enumerate(V):
        out[k] = np.take_along_axis(np.asarray(atm[k], float), idx[:, i], 0)
    out["RH"] = np.take_along_axis(np.asarray(atm["RH"], float), idx[:, 2], 0)
    s = idx[:, 2, 0]
    for k in ("t2m", "sp", "rh2m"):
        out[k] = np.asarray(atm[k], float)[s]
    return out
