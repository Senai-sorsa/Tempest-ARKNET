"""Shared pieces: residual r = truth - (forecast + mu), sd, by year; served copula; linear functionals of a profile."""
import numpy as np
from fclib import load, crps, boot, HEIGHTS, VAR
H = np.asarray(HEIGHTS, float); D = 176
T = np.load("models/global/modeF_v2_full/tables.npz"); CS = T["C"].astype(float); REP = T["rep_sd"].astype(float)
LB = np.array([1, 1, 1, 2, 2, 2, 3, 3, 3, 3])          # lead bin of day 1..10 (0 = analysis, not in the sample)
BN = {1: "d1-3", 2: "d4-6", 3: "d7-10"}


def resid(year, months=range(1, 13)):
    d = load(year, months)
    e, m = d.pop("err"), d.pop("mu"); e += m; np.negative(e, out=e); d["r"] = e
    d.pop("obs"); d["ok"] = np.isfinite(d["r"]).all(-1) & np.isfinite(d["sd"]).all(-1)
    return d


def mirror(lat):
    """(point, 176) sign: -1 on v south of the equator (reflection north <-> south)."""
    s = np.ones((len(lat), D), np.float32); s[np.asarray(lat) < 0, VAR["v"]] = -1
    return s


def layer(v, lo, hi):
    """Weights of the thickness-weighted mean of v over lo..hi m."""
    w = np.zeros(D); k = (H >= lo) & (H <= hi); g = np.gradient(H) * k
    w[VAR[v]] = g / g.sum()
    return w


def corr(z):
    return np.corrcoef(z.astype(np.float32), rowvar=False).astype(float)
