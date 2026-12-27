"""V3 s1.200 (with dr.31): opt-in launch-day update of climate-set members on one earlier balloon of the same station.

Two forms, both on u, v, T at the 44 net heights (0-18 km above the ground):
  "s1200" (served form of s1.200): member = today's member mean + A x (the balloon's departure, per height pattern)
           + a fresh part dealt per pattern (matrix B) whose size per pattern group follows how rough the balloon's own
           departure was (gamma regression per belt, "storm"). Pattern basis, laws and matrices: m1_memory.npz, m3_law.npz,
           m5_matrix.npz (upper_levels_2026-12-22/scripts_flight, fit <= 2021); storm_coef.npz from
           scripts/global/v3_s1200_fit_storm.py (tool members, pairs <= 2021). Served for balloons 12 +- 3 h and
           24 +- 3 h old only (48 h: nothing left to win; 3-9 h not tested).
  "dr31"  (draft observe_profile of dr.31, copied from deep_research_2026-12-21/scripts_observe_profile/observe_profile.patch):
           x' = m + s (z K + r e), one shrink factor per layer; coefficients observe_profile.npz (fit 2019-21).
"Normal" at the balloon's hour = the mean of the tool's members drawn there (s1200) or the case's own members (dr31).
Own station only: the balloon must be within OWN_KM of the site. Not applied -> members unchanged and a flag says why.
"""
from __future__ import annotations

import functools
import os

import numpy as np
import pandas as pd

FLAG = "launch-day-balloon-update"
OWN_KM = 20.0
LAGS = (12, 24)            # s1200: matrices used; a balloon is served when within LAG_TOL_H of one of them
LAG_TOL_H = 3.0
DR31_MAX_H = 72.0
V = ("u", "v", "T")
# pattern groups for the storm sizes: wind 1-3, 4-10, 11+; T 1-3, 4+ (o2_storm_memory.py)
GR = np.zeros((3, 44), int)
GR[:2, 3:10] = 1
GR[:2, 10:] = 2
GR[2, :3] = 3
GR[2, 3:] = 4
GM = np.stack([GR == g for g in range(5)])


@functools.lru_cache(maxsize=2)
def load(path: str) -> dict:
    """path: folder with m1_memory.npz, m3_law.npz, m5_matrix.npz, storm_coef.npz, observe_profile.npz."""
    M = dict(np.load(os.path.join(path, "m1_memory.npz")))
    L = dict(np.load(os.path.join(path, "m3_law.npz")))
    if not np.array_equal(M["E"], L["E"]):
        raise ValueError("m1_memory.npz and m3_law.npz must share one pattern basis E")
    MM = dict(np.load(os.path.join(path, "m5_matrix.npz")))
    S = dict(np.load(os.path.join(path, "storm_coef.npz")))
    bad = [k for k in S if k.startswith("co_") and not np.isfinite(S[k]).all()]
    if bad:
        raise ValueError(f"storm_coef.npz has non-finite coefficients in {bad}; refit with scripts/global/v3_s1200_fit_storm.py")
    C = dict(np.load(os.path.join(path, "observe_profile.npz")))
    return dict(E=M["E"].astype(float), wt=M["wt"].astype(float), sd=M["sd"].astype(float), belts=M["belts"].astype(float),
                tau=L["tau"].astype(float), p=L["p"].astype(float), K=int(MM["K"]), MM=MM,
                storm={int(l): S[f"co_{l}"].astype(float) for l in LAGS}, dr31=C)


def km(a, b, c, d):
    a, b, c, d = map(np.radians, (a, b, c, d))
    return float(6371.0 * np.arccos(np.clip(np.sin(a) * np.sin(c) + np.cos(a) * np.cos(c) * np.cos(b - d), -1, 1)))


def belt(M: dict, lat: float) -> int:
    return int(np.clip(np.searchsorted(M["belts"], abs(float(lat)), "right") - 1, 0, len(M["E"]) - 1))


def balloon_levels(s: dict, H) -> np.ndarray:
    """Sounding dict {heights_m above its ground, u, v, T [K], time_utc, lat, lon} -> (3, 44) on H, linear in height,
    NaN outside its range and across gaps over 2500 m (from dr.31's _sounding_levels)."""
    need = {"heights_m", "u", "v", "T", "time_utc", "lat", "lon"}
    if not need <= set(s):
        raise ValueError(f"balloon: missing {sorted(need - set(s))}")
    h = np.asarray(s["heights_m"], float)
    if h.ndim != 1 or not np.isfinite(h).all() or (np.diff(h) <= 0).any():
        raise ValueError("balloon: heights_m (m above the ground of the balloon site) must be finite and increasing")
    H = np.asarray(H, float)
    out = []
    for v, lo, hi in zip(V, (-150, -150, 150), (150, 150, 340)):
        x = np.asarray(s[v], float)
        if x.shape != h.shape or ((x < lo) | (x > hi)).any():
            raise ValueError(f"balloon: {v} needs one value per height, {lo} to {hi} (m/s, K), NaN = missing")
        k = np.isfinite(x)
        y = np.full(len(H), np.nan)
        if k.sum() > 1:
            a = h[k]
            j = np.clip(np.searchsorted(a, H), 1, len(a) - 1)
            y = np.interp(H, a, x[k], left=np.nan, right=np.nan)
            y[(a[j] - a[j - 1] > 2500.0) & ~np.isin(H, a)] = np.nan
        out.append(y)
    return np.stack(out)


def utc_naive(t) -> pd.Timestamp:
    t = pd.Timestamp(t)
    return t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t


def check(s: dict, lat: float, lon: float, t, form: str):
    """-> (age h, reason or None). reason set = not applied."""
    age = (utc_naive(t) - utc_naive(s["time_utc"])).total_seconds() / 3600.0
    d = km(lat, lon, float(s["lat"]), float(s["lon"]))
    if not (np.isfinite(age) and np.isfinite(d)):
        raise ValueError("balloon: time_utc, lat and lon must be valid")
    if age < 0:
        raise ValueError(f"balloon: {s['time_utc']} is later than the launch")
    if d > OWN_KM:
        return age, f"not-own-station-{d:.0f}km"
    if form == "s1200" and min(abs(age - l) for l in LAGS) > LAG_TOL_H:
        return age, f"age-{age:.0f}h-not-served"
    if form == "dr31" and age > DR31_MAX_H:
        return age, f"age-{age:.0f}h-too-old"
    return age, None


def _amps(z, b, M):
    return np.einsum("...vh,vkh->...vk", z * M["wt"], M["E"][b])


def _back(z, b, M):
    return np.einsum("...vk,vkh->...vh", z, M["E"][b]) / M["wt"]


def _size(z, s):
    return np.array([np.mean(z[m] ** 2 / s[m]) for m in GM])


def pieces(x, m0, y, lag: int, b: int, M: dict):
    """x (n, 3, 44) today's members, m0 (3, 44) normal at the balloon's hour, y (3, 44) balloon (NaN filled with m0).
    -> m1, mu (1, 3, 44 amplitudes), fr (n, 3, 44 amplitudes), q, p: the o1 / o2 parts (pattern form before the storm size)."""
    x = np.asarray(x, float)
    m1 = x.mean(0)
    y = np.where(np.isfinite(y), y, m0)
    p, q = _amps(y[None] - m0, b, M), _amps(x - m1, b, M)
    r = np.exp(-(lag / M["tau"][b]) ** M["p"][b])
    mu, fr = r * p, np.sqrt(1 - r ** 2) * q
    K = M["K"]
    sc = M["sd"][b][:, :K]
    F = lambda z: (z[:, :, :K] / sc).reshape(len(z), -1)  # noqa: E731
    mu[:, :, :K] = (F(p) @ M["MM"][f"A{b}_{lag}"].T).reshape(1, 3, K) * sc
    fr[:, :, :K] = (F(q) @ M["MM"][f"B{b}_{lag}"].T).reshape(len(x), 3, K) * sc
    return m1, mu, fr, q, p


def storm_feature(p, q):
    """log size of the balloon's departure per pattern group, relative to the members' own (o2: fz)."""
    return np.log(np.clip(_size(p[0], (q ** 2).mean(0)), 0.1, 10.0))


def update_s1200(x, m0, y, age_h: float, lat: float, M: dict, arm: str = "storm", carry=None, fresh=None):
    """-> (n, 3, 44) updated u, v, T. arm "storm" (served), "pattern" or "uniform" (o1 arms, for the judge).
    carry / fresh: opt-in (3, 44) factors on the carried balloon departure and on the storm arm's fresh part, per height
    (s1.200 v3 near-ground variant, scripts/global/v3_s1200_fit_carry.py); None (default) = unchanged, bit for bit."""
    lag = min(LAGS, key=lambda l: abs(age_h - l))
    b = belt(M, lat)
    m1, mu, fr, q, p = pieces(x, m0, y, lag, b, M)
    c = _back(mu, b, M)[0]
    g = m1 + (c if carry is None else c * np.asarray(carry, float))
    if arm == "pattern":
        return g + _back(fr, b, M)
    if arm == "uniform":
        fh, e = _back(fr, b, M), np.asarray(x, float) - m1
        return g + uniform_shrink(fh, e) * e
    co = M["storm"][lag][b]
    sc = np.exp(0.5 * (co[:, 0] + co[:, 1:] @ storm_feature(p, q)))
    f = _back(fr * sc[GR], b, M)
    return g + (f if fresh is None else f * np.asarray(fresh, float))


CARRY_EDGES_M = (1000.0, 5000.0)   # s1.200 v3: carry / fresh factors fitted for 0-1 and 1-5 km, 1 above


def carry_factors(C: dict, lag: int, b: int, H=None):
    """carry_coef.npz dict (ca_<lag>, fs_<lag>: (belts, 3, 2)) -> (carry, fresh) (3, 44) factors on H (1 above 5 km)."""
    from tempest_weather import _core
    H = np.asarray(_core.HEIGHTS if H is None else H, float)
    lay = np.digitize(H, CARRY_EDGES_M, right=True)
    out = []
    for k in ("ca", "fs"):
        f = np.ones((3, len(H)))
        for L in range(2):
            f[:, lay == L] = np.asarray(C[f"{k}_{lag}"], float)[b, :, L][:, None]
        out.append(f)
    return tuple(out)


LAYER_EDGES_M = (1000.0, 5000.0, 12000.0)


def uniform_shrink(fh, e, H=None):
    """o1 "uniform": one factor per variable and layer (0-1, 1-5, 5-12, 12-18 km) matching the pattern part's energy."""
    from tempest_weather import _core
    lay = np.digitize(np.asarray(_core.HEIGHTS if H is None else H, float), LAYER_EDGES_M)
    sh = np.zeros((3, 44))
    for v in range(3):
        for c in range(4):
            k = lay == c
            sh[v, k] = np.sqrt((fh[:, v, k] ** 2).sum() / max((e[:, v, k] ** 2).sum(), 1e-12))
    return sh


# ---- dr.31 draft (observe_profile.patch, copied; one own-station sounding, normal = the case's own members) ----
PROFILE_EDGES = (0.0, 1000.0, 5000.0, 12000.0, 18001.0)


def _krige(ok, d_site, d_pair, age, D, tau, c0):
    i = np.arange(ok.shape[1])
    C = c0 * np.exp(-d_pair / D - np.abs(age[:, :, None] - age[:, None]) / tau) * (ok[:, :, None] & ok[:, None])
    C[:, i, i] = 1.0
    s = c0 * np.exp(-d_site / D - age / tau) * ok
    w = np.linalg.solve(C, s[..., None])[..., 0]
    return w, 1 - (w * s).sum(1)


def _profile_gain(z, d_site, d_pair, age, coef, heights):
    H = np.asarray(heights, float)
    nh = len(H)
    Z, Vv = np.zeros((len(z), 3 * nh)), np.ones((len(z), 3 * nh))
    for k in range(12):
        v, b = divmod(k, 4)
        ix = v * nh + np.flatnonzero((H >= PROFILE_EDGES[b]) & (H < PROFILE_EDGES[b + 1]))
        zk = z[:, :, ix]
        ok = np.isfinite(zk).mean(2) > 0.5
        w, var = _krige(ok, d_site, d_pair, age, *coef["corr"][k])
        Z[:, ix], Vv[:, ix] = np.einsum("ns,nsh->nh", w, np.nan_to_num(zk)), var[:, None]
    return Z @ coef["K"], np.sqrt(np.clip(1 - coef["g"] * (1 - Vv), 0.05, 1.0))


def update_dr31(x, y, age_h: float, d_km: float, coef: dict, H):
    """x (n, 3, 44), y (3, 44) -> (n, 3, 44): dr.31's x' = m + s p + f (x - m), normal = the case's own members."""
    if not np.array_equal(np.asarray(H, float), coef["heights_m"]):
        raise ValueError("dr31: the coefficients belong to other heights")
    n = len(x)
    xf = np.asarray(x, float).reshape(n, -1)
    m, sd = np.nanmean(xf, 0), np.nanstd(xf, 0, ddof=1) + 1e-3
    z = np.clip((np.asarray(y, float).reshape(-1) - m) / sd, -6, 6)
    p, f = _profile_gain(z[None, None], np.array([[d_km]]), np.zeros((1, 1, 1)), np.array([[age_h]]), coef, H)
    return (m + sd * p[0] + f[0] * (xf - m)).reshape(np.shape(x))


def apply(atm: dict, balloon: dict, lat: float, lon: float, t, form: str, M: dict, normal_at=None, H=None):
    """atm {u, v, T, RH, t2m, sp, rh2m} (n, 44) -> (atm with u, v, T updated (RH as before), flag).
    normal_at(time) -> (n', 3, 44) members at the balloon's hour (s1200 only). p, rho, a are left to the caller."""
    from tempest_weather import _core
    H = np.asarray(_core.HEIGHTS if H is None else H, float)
    if form not in ("s1200", "dr31"):
        raise ValueError('balloon_form must be "s1200" or "dr31"')
    age, why = check(balloon, lat, lon, t, form)
    if why is not None:
        return atm, f"{FLAG}-{form}-not-applied-{why}"
    y = balloon_levels(balloon, H)
    x = np.stack([np.asarray(atm[v], float) for v in V], 1)
    if not np.isfinite(y).any():
        return atm, f"{FLAG}-{form}-not-applied-no-levels"
    if form == "s1200":
        m0 = np.asarray(normal_at(utc_naive(balloon["time_utc"])), float).mean(0)
        new = update_s1200(x, m0, y, age, lat, M)
    else:
        new = update_dr31(x, y, age, km(lat, lon, float(balloon["lat"]), float(balloon["lon"])), M["dr31"], H)
    new[:, 2] = np.maximum(new[:, 2], 150.0)
    out = dict(atm)
    for k, v in enumerate(V):
        out[v] = new[:, k]
    out["t2m"] = np.asarray(atm["t2m"], float) + (new[:, 2, 0] - x[:, 2, 0])     # 2 m T moves with the 10 m T
    return out, f"{FLAG}-{form}-{age:.0f}h"
