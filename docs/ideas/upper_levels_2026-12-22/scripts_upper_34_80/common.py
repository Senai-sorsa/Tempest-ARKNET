"""Shared helpers for the 34-80 km study (CPU, numpy). Years: fit <= 2021, DEV 2022-23 look only; any later year asserts."""
import os
import sys
from math import pi, sqrt

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts", "global"))
from tempest.output import upper_f1a as uf  # noqa: E402

ZO = uf.Z[uf.OUT_K]                       # 36..76 km geopotential
ZX = np.arange(34000.0, 90001.0, 2000.0)  # storage grid of the truths (geopotential)
RD, G0 = 287.05287, 9.80665
CD = os.path.join(HERE, "cache2")   # cache/ (first try) dropped columns whose MERRA-2 top is below 76 km: not used
BANDS = [(36, 46), (48, 56), (58, 66), (68, 76)]


def bi(lo, hi):
    return (ZO >= lo * 1000) & (ZO <= hi * 1000)


def load(kind, y0, y1):
    """kind saber | mls | lidar -> dict of arrays, years y0..y1 joined."""
    out = []
    for y in range(y0, y1 + 1):
        p = os.path.join(CD.replace("cache2", "cache3") if kind == "lidar" else CD, f"{kind}_{y}.npz")   # cache2 lidar lost every Hohenpeissenberg night (no position in its files); before 2026-12-23 scores had one site
        if os.path.exists(p):
            with np.load(p, allow_pickle=False) as z:
                out.append({k: z[k] for k in z.files})
    d = {k: np.concatenate([o[k] for o in out]) for k in out[0]}
    assert d["year"].min() >= y0 and d["year"].max() <= min(y1, 2023)
    d["y"] = d["T"][:, 1:22].astype(float)       # truth T at ZO
    d["lr"] = d["lnrho"][:, 1:22].astype(float)  # truth ln rho at ZO
    return d


def predict(d):
    B = uf.load()
    q = dict(d, month=d["month"].astype(int), hour=d["hour"].astype(float))
    return uf.predict(B, q)


def lnrho(T34, lnp34, T):
    """T (n, 21) at ZO + 34 km knot -> ln rho (kg/m3) at ZO, hydrostatic on geopotential height."""
    Tk = np.concatenate([T34[:, None], T], 1)
    h = np.concatenate([[34000.0], ZO])
    iT = 0.5 * (1 / Tk[:, 1:] + 1 / Tk[:, :-1]) * np.diff(h)
    lp = lnp34[:, None] - G0 / RD * np.cumsum(iT, 1)
    return lp - np.log(RD * T)


def crps_g(y, m, s):
    from scipy.special import ndtr
    z = (y - m) / s
    return s * (z * (2 * ndtr(z) - 1) + 2 * np.exp(-0.5 * z * z) / sqrt(2 * pi) - 1 / sqrt(pi))


def _cl(x, day):
    u, i = np.unique(day, return_inverse=True)
    return len(u), i


def boot_day(x, day, n=1000, seed=0):
    """x per profile (nan ok), clustered by day -> mean, lo, hi."""
    ok = np.isfinite(x)
    x, day = x[ok], day[ok]
    m, i = _cl(x, day)
    s, c = np.bincount(i, x), np.bincount(i)
    k = np.random.default_rng(seed).integers(0, m, (n, m))
    b = s[k].sum(1) / c[k].sum(1)
    return x.mean(), np.percentile(b, 2.5), np.percentile(b, 97.5)


def boot_ratio(a, b, day, n=1000, seed=0):
    """% change of mean(a) against mean(b), day clusters -> value, lo, hi."""
    ok = np.isfinite(a) & np.isfinite(b)
    a, b, day = a[ok], b[ok], day[ok]
    m, i = _cl(a, day)
    A, C = np.bincount(i, a), np.bincount(i, b)
    k = np.random.default_rng(seed).integers(0, m, (n, m))
    q = 100 * (A[k].sum(1) / C[k].sum(1) - 1)
    return 100 * (A.sum() / C.sum() - 1), np.percentile(q, 2.5), np.percentile(q, 97.5)
