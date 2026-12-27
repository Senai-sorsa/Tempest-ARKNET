"""V3 s1.209 site blend at the lowest levels (opt-in). Each member's 10 m to 1 km u, v, T moves part of the way toward the
site's own past at the same member rank: x + w (past quantile at the member's rank - x), so member order is kept; then
wind speed at 10-300 m the same way with its own weight, direction kept. Past = same site, launch hour +-1.5 h, +-30 days,
the 7 years up to `last` (never later), at least 40 records per height, else that value is unchanged.
Two kinds of past (the past must match the truth wanted): `balloon_past` (the site's own balloons, data/igra_heights)
for a climb, `airport_past` (the nearest airport's reports, 10 m only) for surface use.
Weights: WEIGHTS json, fitted on 2019-21 with a balloon past up to 2018 (docs/ideas/upper_levels_2026-12-22/scripts_flight/z2_site_blend.log).
w = 0 everywhere is no change, bit for bit; rows without a past are unchanged."""
import json
import os

import numpy as np
import pandas as pd

WEIGHTS = "data/kit/v3/s1209/weights.json"
WEIGHTS_V1 = "data/kit/v3/s1209/weights_v1.json"   # s1.209 v1 (0x20, kept): u v T at 750 m x .5, 1000 m 0
NZ = 9                       # 10, 50, 100, 150, 200, 300, 500, 750, 1000 m
V = ("u", "v", "T", "speed")
KT = 0.514444


def load(path=WEIGHTS):
    with open(path, encoding="utf8") as f:
        w = json.load(f)
    return {v: np.asarray(w[v], float) for v in V}


def _window(dy, hr, t, n_min=40):
    """records within +-30 days and +-1.5 h of time t (wrapping the year and the day)"""
    dd, dh = np.abs(dy - t.day_of_year), np.abs(hr - (t.hour + t.minute / 60))
    m = (np.minimum(dd, 365 - dd) <= 30) & (np.minimum(dh, 24 - dh) <= 1.5)
    return m if m.sum() >= n_min else None


def _quant(a, M, n_min=40):
    """(M, k) quantiles at the member levels where a height has >= n_min finite records, else nan"""
    lev = (np.arange(M) + .5) / M; q = np.full((M, a.shape[1]), np.nan); ok = np.isfinite(a).sum(0) >= n_min
    if ok.any():
        q[:, ok] = np.nanquantile(a[:, ok], lev, axis=0)
    return q


def balloon_past(stations, times, last, H, M, root="data/igra_heights"):
    """{v: (n, M, NZ)} quantiles of the site's own balloons, years last-6 .. last"""
    H = np.asarray(H, float)[:NZ]; times = pd.DatetimeIndex(pd.to_datetime(times)); st = np.asarray(stations)
    P = {v: np.full((len(st), M, NZ), np.nan) for v in V}
    for s in pd.unique(st):
        f = os.path.join(root, f"{s}.npz")
        if not os.path.exists(f):
            continue
        with np.load(f, allow_pickle=True) as q:
            w = pd.DatetimeIndex(q["time"]); k = np.asarray((w.year <= last) & (w.year > last - 7))
            if not k.any():
                continue
            assert np.allclose(q["heights"][:NZ], H), "balloon file heights differ from the model heights"
            w = w[k]; o = {v: np.where(q[v][k][:, :NZ] < -9000, np.nan, q[v][k][:, :NZ] / 10.) for v in "uvT"}
        o["speed"] = np.hypot(o["u"], o["v"]); dy, hr = w.day_of_year.to_numpy(), (w.hour + w.minute / 60).to_numpy()
        for i in np.flatnonzero(st == s):
            m = _window(dy, hr, times[i])
            if m is None:
                continue
            for v in V:
                P[v][i] = _quant(o[v][m], M)
    return P


def read_airport(site, last, root="data/raw/asos_dev_2016_21"):
    """(time, u, v, T) of one airport's reports, years last-6 .. last; None if no file"""
    fs = [os.path.join(root, site, f"{y}.csv") for y in range(last - 6, last + 1)]
    fs = [f for f in fs if os.path.exists(f)]
    if not fs:
        return None
    o = pd.concat([pd.read_csv(f, na_values=["M", "VRB", "T"], usecols=["valid", "sknt", "drct", "tmpf"], low_memory=False) for f in fs])
    for k in ("sknt", "drct", "tmpf"):
        o[k] = pd.to_numeric(o[k], errors="coerce")
    w = pd.DatetimeIndex(pd.to_datetime(o.valid)); k = np.asarray(w.year <= last)
    s, d = o.sknt.to_numpy(float) * KT, np.radians(np.where(o.sknt.to_numpy(float) == 0, 0, o.drct.to_numpy(float)))
    return w[k], (-s * np.sin(d))[k], (-s * np.cos(d))[k], ((o.tmpf.to_numpy(float) - 32) / 1.8 + 273.15)[k]


def airport_past(sites, times, last, M, root="data/raw/asos_dev_2016_21"):
    """{v: (n, M, NZ)} with only the 10 m level filled, from the airport named per case (nan / '' = none)"""
    times = pd.DatetimeIndex(pd.to_datetime(times)); sites = np.asarray(pd.Series(sites).fillna("").astype(str))
    P = {v: np.full((len(sites), M, NZ), np.nan) for v in V}
    for s in pd.unique(sites):
        r = read_airport(s, last, root) if s else None
        if r is None:
            continue
        w, u, v_, T = r; o = {"u": u, "v": v_, "T": T, "speed": np.hypot(u, v_)}
        dy, hr = w.day_of_year.to_numpy(), (w.hour + w.minute / 60).to_numpy()
        for i in np.flatnonzero(sites == s):
            m = _window(dy, hr, times[i])
            if m is None:
                continue
            for v in V:
                P[v][i, :, :1] = _quant(o[v][m][:, None], M)
    return P


def _blend(x, p, w):
    """x (n, M, k), p (n, M, k), w (k,): rank-kept move toward p"""
    r = np.argsort(np.argsort(x, 1, kind="stable"), 1, kind="stable"); q = np.take_along_axis(p, r, 1)
    return np.where(np.isfinite(q) & np.isfinite(x), x + w * (q - x), x)


def apply(X, P, W):
    """X (n, M, 3, L) with u, v, T on axis 2 and heights on the last axis; only the first NZ levels can move."""
    X = np.asarray(X, float); out = X.copy(); lo = slice(0, NZ)
    if all(not np.any(W[v]) for v in V):
        return out
    u, v, T = (_blend(X[:, :, k, lo], P[n], W[n]) for k, n in enumerate("uvT"))
    s0 = np.hypot(u, v); ks = np.asarray(W["speed"]) > 0
    if ks.any():
        s1 = s0.copy(); s1[..., ks] = np.maximum(_blend(s0[..., ks], P["speed"][..., ks], W["speed"][ks]), 0)
        g = np.where(s0 > 1e-6, s1 / np.maximum(s0, 1e-6), 1.); u, v = u * g, v * g
    out[:, :, 0, lo], out[:, :, 1, lo], out[:, :, 2, lo] = u, v, T
    return out
