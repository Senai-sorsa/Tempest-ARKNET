"""Shared loader and scores for the 18-34 km checks. Cache from cache.py. env S34 = cache folder."""
import os, sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
sys.stdout.reconfigure(encoding="utf-8")
from scipy.stats import norm
from tempest.output.strat_ext import EXT_M, VARS, StratExt, features
MISS = -32768
Z = np.load(os.path.join(os.environ["S34"], "s34_rows.npz")); H = Z["heights"]; E = len(EXT_M)
IC = [int(np.flatnonzero(H == h)[0]) for h in (16000, 17000, 18000)]; IE = [int(np.flatnonzero(H == h)[0]) for h in EXT_M]
M = {k: Z[k] for k in ("grp", "st", "lat", "lon", "elev", "time", "qbo")}; M["lat"] = M["lat"].astype(float); M["lon"] = M["lon"].astype(float)
_t = pd.DatetimeIndex(M["time"]); M["yr"], M["mo"], M["doy"] = _t.year.to_numpy(), _t.month.to_numpy(), _t.dayofyear.to_numpy()
EXT = StratExt("models/global/strat_v2_fit2021")
_C = {}
def raw(v):
    if v not in _C: _C[v] = Z[v]
    return _C[v]
def get(v, i, cols, f=10.0):
    a = raw(v)[i][:, cols]; return np.where(a == MISS, np.nan, a / f).astype("f4")
def xy(i):
    """X (n, 21), Y (n, 42) change from the 18 km value, top (n, 9)"""
    top = {v: get(v, i, IC) for v in VARS}
    X = features(M["lat"][i], M["lon"][i], M["time"][i], M["elev"][i], top, M["qbo"][i])
    return X, np.concatenate([get(v, i, IE) - top[v][:, -1:] for v in VARS], 1)
def crps_g(y, mu, sd):
    z = (y - mu) / sd; return sd * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi))
def solar_el(i):
    """solar elevation, degrees"""
    d = np.radians(23.44) * np.sin(2 * np.pi * (M["doy"][i] - 81) / 365.25); la = np.radians(M["lat"][i]); hr = pd.DatetimeIndex(M["time"][i]).hour.to_numpy()
    h = np.radians(15 * (hr + M["lon"][i] / 15 - 12)); return np.degrees(np.arcsin(np.sin(la) * np.sin(d) + np.cos(la) * np.cos(d) * np.cos(h)))
BAND = {"19-22": (19000, 22000), "23-26": (23000, 26000), "27-30": (27000, 30000), "32-34": (32000, 34000)}
def cols(v, b): a = VARS.index(v) * E; z0, z1 = BAND[b]; return a + np.flatnonzero((EXT_M >= z0) & (EXT_M <= z1))
SSW = pd.to_datetime(["1998-12-15", "1999-02-26", "2001-02-11", "2001-12-30", "2003-01-18", "2004-01-05", "2006-01-21", "2007-02-24", "2008-02-22", "2009-01-24", "2010-02-09", "2013-01-07", "2018-02-12", "2019-01-02", "2021-01-05"])
def dssw(i):
    """days since the nearest major northern warming (dates from memory of the public list); large if none"""
    t = pd.DatetimeIndex(M["time"][i]).values.astype("datetime64[D]").astype(int); s = SSW.values.astype("datetime64[D]").astype(int); d = t[:, None] - s[None]; return d[np.arange(len(t)), np.abs(d).argmin(1)]
def boot(num, g, den=None, nb=400, seed=0):
    """block bootstrap of 100*(sum num / sum den) if den is given, else mean; blocks g"""
    ok = np.isfinite(num) & (True if den is None else np.isfinite(den)); num, g = num[ok], g[ok]; den = np.ones(len(num)) if den is None else den[ok]
    u, k = np.unique(g, return_inverse=True); a, b = np.bincount(k, num), np.bincount(k, den); R = np.random.default_rng(seed); w = R.multinomial(len(u), np.full(len(u), 1 / len(u)), nb)
    s = 1 if (den == 1).all() else 100; q = np.percentile((w @ a) / (w @ b), [2.5, 97.5]) * s; return a.sum() / b.sum() * s, q[0], q[1]
