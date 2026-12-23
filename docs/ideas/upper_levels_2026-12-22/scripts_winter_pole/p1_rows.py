"""Rows for the winter-pole study: every year 2005-2023, |lat| >= 45, that hemisphere's winter half (cos season > 0), SABER and MLS profiles within 3 h of a
MERRA-2 00/12 UTC column (loaders of scripts_upper_34_80/build_cache.py). Also per date: the satellites' own T field at 36-76 km as zonal mean + waves 1-2 per 5 deg latitude (all hours).
Fit years <= 2021, DEV 2022-23 look only. Output to argv 1 (scratch). Usage: p1_rows.py OUT y0 y1"""
import sys, os, glob
OUT, Y0, Y1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); assert Y1 <= 2023
OUT = os.path.abspath(OUT)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
import build_cache as bc
from build_cache import *
LB = np.arange(-82.5, 83, 5.0); N = 22
def season(doy, la): return np.cos(2 * np.pi * (doy - 10) / 365.25) * np.sign(la)
def waves(la, lo, T):
    """(n, 21) -> (34 lat, 21, 5) zonal mean + waves 1-2, 5 deg bins with neighbours at half weight; nan when a bin has a big gap in longitude"""
    o = np.full((len(LB), 21, 5), np.nan, np.float32); x = np.deg2rad(lo); A = np.stack([np.ones_like(x), np.cos(x), np.sin(x), np.cos(2 * x), np.sin(2 * x)], 1)
    for j, c in enumerate(LB):
        w = np.clip(1.5 - np.abs(la - c) / 5, 0, 1); i = w > 0
        if i.sum() < 12: continue
        s = np.sort(x[i]); gap = np.max(np.append(np.diff(s), s[0] + 2 * np.pi - s[-1]))
        if gap > np.deg2rad(75): continue
        for k in range(21):
            y = T[i, k]; ok = np.isfinite(y)
            if ok.sum() < .7 * i.sum(): continue
            a, b = A[i][ok], w[i][ok]; o[j, k] = np.linalg.solve(a.T @ (a * b[:, None]) + np.diag([0, .3, .3, .3, .3]), a.T @ (b * y[ok]))
    return o
for y in range(Y0, Y1 + 1):
    po = f"{OUT}/wp_{y}.npz"
    if os.path.exists(po): continue
    R = np.random.default_rng(y); o = {}; F = {}
    for f in sorted(glob.glob(f"data/raw/sat_d8/saber/{y}_*.npz")):
        doy = int(f[-7:-4]); date = np.datetime64(f"{y}-01-01") + (doy - 1) * DAY; t0 = date.astype("datetime64[s]"); p2 = "data/raw/merra2_d6/" + str(date).replace("-", "") + ".nc4"
        if not os.path.exists(p2): continue
        with xr.open_dataset(p2) as ds: hh = [(t - t0).astype(float) / 3600 for t in ds["time"].values.astype("datetime64[s]")]
        res, lat, lon = D6.read_day(p2)
        for kind in (0, 1):   # 0 MLS, 1 SABER
            p = f if kind else f.replace("saber", "mls")
            if not os.path.exists(p): continue
            with np.load(p, allow_pickle=False) as z:
                if "T" not in z.files: continue
                d = {k: z[k] for k in z.files}
            if kind:
                t = d["sec"] / 3600; ok = np.flatnonzero((d["yyyyddd"] == y * 1000 + doy) & (t < 24) & np.isfinite(d["lat"])); h = RE * d["z_km"] * 1e3 / (RE + d["z_km"] * 1e3)
                T = np.array([interp(h, np.where((d["T"][i] > 100) & (d["T"][i] < 380), d["T"][i], np.nan).astype(float)) for i in ok])[:, 1:22]
            else:
                t = (E.TAI93 + np.nan_to_num(d["time_tai93"]).astype("timedelta64[s]") - t0).astype("timedelta64[s]").astype(float) / 3600; ok = np.flatnonzero(E.screen(d) & (t >= 0) & (t < 24))
                T = np.array([interp(d["gph_m"][i].astype(float), np.where((d["T_prec"][i] > 0) & (d["T"][i] > 120) & (d["T"][i] < 360), d["T"][i], np.nan).astype(float)) for i in ok])
                T = T[:, 1:22] if len(ok) else T
            if len(ok) < 50: continue
            la, lo, hr = d["lat"][ok].astype(float), (d["lon"][ok].astype(float) + 180) % 360 - 180, t[ok]
            F[(int(date.astype(int)), kind)] = waves(la, lo, T)
            dt = np.abs(hr[:, None] - np.array(hh)[None]); k = dt.argmin(1); good = np.flatnonzero((dt.min(1) <= 3) & (abs(la) >= 45) & (season(doy - 1, la) > 0) & (np.isfinite(T).sum(1) > 15))
            for i in R.permutation(good)[:90]:
                col = res[k[i]][[0, 1, 2, 3, 5]][:, :, J.nearest(lat, lon, la[i], lo[i])]
                if not np.isfinite(col[:, uf.IN_K]).all(): continue
                for a, b in dict(X=col.astype("f4"), lat=la[i], lon=lo[i], month=int(str(date)[5:7]) - 1, doy=float(doy - 1), hour=int(hh[k[i]]), year=y, T=T[i].astype("f4"), kind=kind, day=int(date.astype(int))).items(): o.setdefault(a, []).append(b)
    ks = sorted(F); np.savez(po, **{a: np.array(b) for a, b in o.items()}, fkey=np.array(ks), field=np.stack([F[k] for k in ks]), flat=LB); print(y, len(o["day"]), "dates", len({k[0] for k in ks}), flush=True)
