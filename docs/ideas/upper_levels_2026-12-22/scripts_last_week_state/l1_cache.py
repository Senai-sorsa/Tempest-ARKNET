"""Cache for all later tests; no judging. Usage: l1_cache.py <cache dir with strat_le2014> <folder with e5_YYYY.npz> y0 y1   (y1 <= 2023)
Per year g_{y}.npz: on every ERA5 day (1, 6, 11, .. of the month, 00 UTC), grid 6 deg x 10 deg, 18-76 km step 2 (geopotential):
  E = ERA5 T u v on heights (hydrostatic from the ERA5 100 hPa height), C = chain mean from the SAME day's ERA5 16-18 km (net copy <= 2014, then F1a).
Per year s_{y}.npz: up to 300 MLS and 300 SABER profiles per satellite day (first 9 h UTC): truth T at the 30 heights, and the chain mean and sd there, run with
the profile's own place and hour from ERA5 16-18 km at 00 UTC; both nets (A = shipped strat_v2_fit2021, B = copy <= 2014).
What stands in for what: ERA5 16-18 km = the served 0-18 km top (so the base is as good as a perfect top); launch at sea level; the mean column goes through F1a instead of
many draws (spread is fitted later, the same way for every arm). F1a itself was trained on MERRA-2 up to 2019 or later: this favours the base."""
import os, sys, time, warnings, numpy as np, eccodes as ec
warnings.simplefilter("ignore")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); os.chdir(ROOT); sys.path.insert(0, ".")
from tempest.output.strat_ext import EXT_M, StratExt, features
from tempest.output import upper_f1a as F
W, E5 = sys.argv[1:3]; y0, y1 = int(sys.argv[3]), int(sys.argv[4]); assert 1991 <= y0 <= y1 <= 2023
Z = F.Z; Rd, G = 287.05, 9.80665; COND = np.array([16e3, 17e3, 18e3]); NET = {"A": StratExt("models/global/strat_v2_fit2021"), "B": StratExt(W + "/strat_le2014")}; B = F.load()
q = np.load("data/kit/v3/indices/qbo_f107_to2023.npz"); QM = {int(m): (a, b) for m, a, b in zip(q["ym"], q["u30"], q["u50"])}
T0 = np.datetime64("1993-01-01T00:00:00", "s"); gp = lambda z: F.R_GEOPOT * z / (F.R_GEOPOT + z)

def vint(H, Y, z):
    """H (n, L) rising, Y (n, k, L) -> (n, k, len(z)), ends held"""
    out = np.empty((len(H), Y.shape[1], len(z)), "f4"); L = H.shape[1]; r = np.arange(len(H))
    for j, t in enumerate(z):
        i = np.clip((H < t).sum(1), 1, L - 1); a, b = H[r, i - 1], H[r, i]; w = np.clip((t - a) / (b - a), 0, 1)[:, None]; out[:, :, j] = Y[r, :, i - 1] * (1 - w) + Y[r, :, i] * w
    return out

def chain(net, lat, lon, when, top, lnp18):
    """top (n, 3 [T u v], 3) -> mean (n, 3, 30), sd (n, 3, 30): strat_ext mean column, then F1a on it"""
    n = len(lat); ym = when.astype("M8[M]").astype(int) + 1970 * 12; Q = np.array([QM[int(m)] for m in ym]); mo = ym % 12; lo = (lon + 180) % 360 - 180
    mu, sd = net.predict(features(lat, lon, when, np.zeros(n), {"T": top[:, 0], "u": top[:, 1], "v": top[:, 2]}, Q)); e = len(EXT_M); hz = np.r_[18e3, EXT_M]
    X = np.zeros((n, 5, 30), "f4"); S = np.zeros((n, 3, 30), "f4"); zi = Z[F.IN_K]
    for k, c in enumerate((2, 0, 1)):                                                        # strat_ext order is u v T, F1a order is T u v
        full = np.c_[top[:, k, -1:], top[:, k, -1:] + mu[:, c * e:(c + 1) * e]]; s = np.c_[np.zeros(n), sd[:, c * e:(c + 1) * e]]; ix = [int(np.flatnonzero(hz == t)[0]) for t in zi]; X[:, k, F.IN_K] = full[:, ix]; S[:, k, F.IN_K] = s[:, ix]
    Tm = X[:, 0, F.IN_K]; X[:, 4, F.K34] = lnp18 - (G / Rd * 1000. * (1 / Tm[:, 1:] + 1 / Tm[:, :-1])).sum(1); assert 6 < np.median(X[:, 4, F.K34]) < 7   # ln Pa
    hr = (when - when.astype("M8[D]")).astype("m8[s]").astype(int) / 3600; doy = (when.astype("M8[D]") - when.astype("M8[Y]").astype("M8[D]")).astype(int)
    ia = np.abs(B["o3_lat"][None] - lat[:, None]).argmin(1); io = np.abs((B["o3_lon"][None] - lo[:, None] + 180) % 360 - 180).argmin(1); hi = ((hr >= 6) & (hr < 18)).astype(int)
    X[:, 3, F.IN_K] = B["o3"][mo, hi, :, ia * B["o3_lon"].size + io]
    _, m, s = F.predict(B, {"X": X, "lat": lat.astype("f4"), "lon": lo.astype("f4"), "month": mo.astype(int), "doy": doy.astype("f4"), "hour": hr}); X[:, :3, F.OUT_K] = m; S[:, :, F.OUT_K] = s
    return X[:, :3], S

def z100(y):
    o = {}
    with open(f"data/raw/era5_ml_z/{y}.grib", "rb") as f:
        while (m := ec.codes_grib_new_from_file(f)) is not None:
            if ec.codes_get(m, "level") == 100 and ec.codes_get(m, "hour") == 0: o[ec.codes_get(m, "date")] = ec.codes_get_values(m).reshape(91, 180)[3:88:3, ::5] / G
            ec.codes_release(m)
    return o

def truth(d, kind, rng):
    k = f"{d.astype('M8[Y]')}_{(d - d.astype('M8[Y]').astype('M8[D]')).astype(int)+1:03d}"; p = f"data/raw/sat_d8/{kind}/{k}.npz"
    if not os.path.exists(p): return None
    with np.load(p) as z:
        la, lo = z["lat"].astype(float), z["lon"].astype(float)
        if kind == "mls": t = T0 + np.nan_to_num(z["time_tai93"]).astype("m8[s]"); ok = (z["gph_status"] % 2 == 0) & (z["gph_quality"] > .7) & (z["status"] % 2 == 0) & (z["quality"] > .2) & (z["convergence"] < 1.03)
        else: t = d.astype("M8[s]") + np.nan_to_num(z["sec"]).astype("m8[s]"); ok = z["yyyyddd"] == int(k[:4]) * 1000 + int(k[5:])
        i = np.flatnonzero(ok & np.isfinite(la) & (abs(la) <= 82.5) & (t >= d) & (t < d + np.timedelta64(9, "h"))); i = np.sort(rng.choice(i, min(300, len(i)), replace=False)); T = z["T"][i].astype(float); T[(T < 120) | (T > 360)] = np.nan
        if kind == "mls": T[z["T_prec"][i] <= 0] = np.nan; H = np.where(z["gph_m"][i] > -900, z["gph_m"][i], np.nan).astype(float); gap = 7e3
        else: H = np.broadcast_to(gp(z["z_km"].astype(float) * 1e3), T.shape); gap = 5e3
    Y = np.full((len(i), 30), np.nan, "f4")
    for r in range(len(i)):
        g = np.isfinite(H[r]) & np.isfinite(T[r])
        if g.sum() < 10: continue
        h, x = H[r][g], T[r][g]; o = np.argsort(h); h, x = h[o], x[o]; j = np.clip(np.searchsorted(h, Z), 1, len(h) - 1); Y[r] = np.where(h[j] - h[j - 1] <= gap, np.interp(Z, h, x, np.nan, np.nan), np.nan)
    return la[i], lo[i] % 360, t[i], Y

for y in range(y0, y1 + 1):
    if os.path.exists(f"{W}/g_{y}.npz"): continue
    t1 = time.time(); e = np.load(f"{E5}/e5_{y}.npz"); dt, lat, lon = e["date"], e["lat"].astype(float), e["lon"].astype(float); X = e["X"]; zz = z100(y); nz = X.shape[2]; lp = np.log(101325.) - np.array([15.6,17.1,18.2,20.2,24.1,27.5,32.5,35,38.8,43.3,48.6,53.5,57.1,61.2,65.9,68.4,71.2,74.1]) / 7   # ln Pa of each level
    LA, LO = (g.ravel() for g in np.meshgrid(lat, lon, indexing="ij")); n = len(LA); E, C, sat = [], [], []
    for k, dd in enumerate(dt):
        d = np.datetime64(f"{dd//10000}-{dd//100%100:02d}-{dd%100:02d}"); x = X[k].astype("f8"); x[0] += 250; x = x.reshape(3, nz, n).transpose(2, 0, 1); T = x[:, 0]
        # height of each level: from the 100 hPa surface, which lies between levels 0 (110 hPa) and 1 (88 hPa)
        w = (np.log(1e4) - lp[0]) / (lp[1] - lp[0]); T100 = T[:, 0] * (1 - w) + T[:, 1] * w; h1 = zz[int(dd)].ravel() + Rd / G * .5 * (T100 + T[:, 1]) * (np.log(1e4) - lp[1]); st = Rd / G * .5 * (T[:, 1:] + T[:, :-1]) * -np.diff(lp); H = h1[:, None] + np.c_[-st[:, 0], np.zeros(n), np.cumsum(st[:, 1:], 1)]
        top = vint(H, x, COND); lp18 = vint(H, np.broadcast_to(lp, H.shape)[:, None], [18e3])[:, 0, 0]; E.append(vint(H, x, Z).astype("f2")); m, _ = chain(NET["B"], LA, LO, np.full(n, d, "M8[s]"), top, lp18); C.append(m.astype("f2"))
        f = np.c_[top.reshape(n, 9), lp18].reshape(len(lat), len(lon), 10); f = np.concatenate([f, f[:, :1]], 1)
        for kd, kn in enumerate(("mls", "saber")):
            r = truth(d, kn, np.random.default_rng([kd, int(dd)]))
            if r is None or len(r[0]) < 30: continue
            la, lo, t, Y = r; a = np.clip((84 - la) / 6, 0, 27.999); b = lo / 10; i, j = a.astype(int), b.astype(int) % 36; a, b = (a - i)[:, None], (b - b.astype(int))[:, None]; c = (f[i, j] * (1 - b) + f[i, j + 1] * b) * (1 - a) + (f[i + 1, j] * (1 - b) + f[i + 1, j + 1] * b) * a
            o = [chain(NET[s], la, lo, t, c[:, :9].reshape(-1, 3, 3), c[:, 9]) for s in "AB"]; sat.append((np.full(len(la), kd, "i1"), np.full(len(la), k, "i2"), la.astype("f4"), lo.astype("f4"), t, Y, c[:, :9].astype("f4"), *[v.astype("f4") for p in o for v in (p[0], p[1][:, 0])]))
    np.savez(f"{W}/g_{y}.npz", date=dt, lat=lat, lon=lon, Z=Z, E=np.array(E).reshape(len(dt), len(lat), len(lon), 3, 30), C=np.array(C).reshape(len(dt), len(lat), len(lon), 3, 30))
    if sat: np.savez(f"{W}/s_{y}.npz", **{k: np.concatenate([s[i] for s in sat]) for i, k in enumerate(("kind", "di", "lat", "lon", "t", "Y", "top", "mA", "sA", "mB", "sB"))})
    err = (np.array(E) - np.array(C)).astype("f4")[:, :, 0]; print(y, len(dt), "days", sum(len(s[0]) for s in sat), "profiles; ERA5 T minus chain T at 18 26 34 42 50 km, rms", " ".join(f"{np.sqrt((err[..., j]**2).mean()):.1f}" for j in (0, 4, 8, 12, 16)), f"{time.time()-t1:.0f}s", flush=True)
