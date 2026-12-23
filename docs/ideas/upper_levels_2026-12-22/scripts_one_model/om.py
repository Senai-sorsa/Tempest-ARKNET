"""Shared pieces for the one_model scripts: load columns, climatology fitted on 2005-2021, slow-state terms, 20 classes, day bootstrap.
Fit years 2005-2021 (MERRA-2 upper temperature steps in 2004-08 when a satellite was added); DEV 2022-23 is only looked at."""
import os, sys
import numpy as np, pandas as pd
from numpy.polynomial import legendre
sys.stdout.reconfigure(encoding="utf-8"); sys.path.insert(0, ".")
from tempest.ingest import indices
C = os.environ["OM_CACHE"]; Z = np.r_[np.arange(9, 19), np.arange(20, 75, 2)]; NZ = len(Z)
LOW, TOP3, MID, UP = np.arange(10), np.arange(7, 10), np.arange(10, 18), np.arange(18, NZ)   # 9-18, 16-18, 20-34, 36-74 km
SEAS = ("winter", "spring", "summer", "autumn"); BAND = ("S pole", "S mid", "tropics", "N mid", "N pole")
def load(y0, y1):
    assert y1 <= 2023; d = {}
    for y in range(y0, y1 + 1):
        with np.load(f"{C}/col_{y}.npz") as f:
            for k in f.files:
                if k not in ("Z", "zml"): d.setdefault(k, []).append(f[k])
            zml = f["zml"]
    d = {k: np.concatenate(v) for k, v in d.items()}; dt = pd.DatetimeIndex(d["day"].astype("datetime64[D]")); assert dt.year.min() >= y0 and dt.year.max() <= y1
    d["doy"] = dt.dayofyear.to_numpy(); mo = dt.month.to_numpy(); d["mo"] = mo; band = np.digitize(d["lat"], [-50, -20, 20, 50]); d["band"] = band
    s = (mo % 12) // 3; d["season"] = np.where(d["lat"] < 0, (s + 2) % 4, s); d["cls"] = band * 4 + d["season"]      # season of the own hemisphere, 0 = winter
    t = indices.at(indices.load(), dt); v = np.load("data/kit/v3/indices/qbo_f107_to2023.npz", allow_pickle=True)
    # polar vortex: zonal mean wind near 60 deg at 32 km on the same day, both hemispheres
    i32 = int(np.flatnonzero(Z == 32)[0]); um = pd.DataFrame({h: d["zm"][:, 1, i32, np.argmin(np.abs(zml - 60 * g))] for h, g in (("n", 1), ("s", -1))}, index=d["zmday"])
    d["slow"] = np.c_[t[:, 1] / 10, t[:, 2] / 10, t[:, 0], f107(v, dt), um.reindex(d["day"]).to_numpy() / 20]; return d
def f107(v, dt): return (pd.Series(v["f107"].astype(float), index=v["ym"]).reindex(dt.year * 12 + dt.month - 1).to_numpy() - 100) / 50      # ym = year * 12 + month - 1
def leg(lat, n): return legendre.legvander(np.sin(np.radians(lat)), n)
def seas(doy, n): a = 2 * np.pi * doy / 365.25; return np.stack([np.ones(len(a))] + [f(k * a) for k in range(1, n + 1) for f in (np.cos, np.sin)], 1)
def cross(a, b): return (a[:, :, None] * b[:, None]).reshape(len(a), -1)
def f_clim(d):
    P, S = leg(d["lat"], 10), seas(d["doy"], 2); lo, c = np.radians(d["lon"]), np.cos(np.radians(d["lat"])); lt = 2 * np.pi * (d["hour"] / 24 + d["lon"] / 360)
    return np.concatenate([cross(P, S)] + [cross(P[:, :5] * (c ** k * f(k * lo))[:, None], seas(d["doy"], 1)) for k in (1, 2) for f in (np.cos, np.sin)] + [P[:, :6] * (c ** k * f(k * lt))[:, None] for k in (1, 2) for f in (np.cos, np.sin)], 1)
def f_slow(d, cols): return np.concatenate([cross(leg(d["lat"], 6) * d["slow"][:, [k]], seas(d["doy"], 2)) for k in cols], 1)
class Ridge:
    def __init__(s, F, Y, lam):
        s.m, s.sd = F.mean(0), F.std(0) + 1e-6; s.b = Y.mean(0); G = (F - s.m) / s.sd; A = G.T @ G; A[np.diag_indices(len(A))] += lam * len(F); s.w = np.linalg.solve(A, G.T @ (Y - s.b))
    def __call__(s, F): return s.b + ((F - s.m) / s.sd) @ s.w
def flat(X): return X.reshape(len(X), -1).astype(float)           # order T(38) U(38) V(38)
def ix(h, v=(0, 1, 2)): return np.concatenate([np.asarray(h) + NZ * k for k in v])
def dayboot(day, nb=2000):
    """functions of per-day sums: ratio(a, b) -> point, lo, hi of sum(a)/sum(b)"""
    u, g = np.unique(day, return_inverse=True); W = np.random.default_rng(0).multinomial(len(u), np.full(len(u), 1 / len(u)), nb).astype(float)
    def ratio(a, b):
        A, B = np.bincount(g, a, len(u)), np.bincount(g, b, len(u)); r = (W @ A) / (W @ B); return A.sum() / B.sum(), *np.percentile(r, [2.5, 97.5])
    return ratio
