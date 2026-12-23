"""Pair archived HRES forecasts (real errors, valid 2016-2021) with balloons that reach above 18 km. Usage: fc50_extract.py <s34_rows.npz> <out.npz>
Per case: HRES interpolated in height to 16, 17, 18 km above ground (what the 18 km join sees), HRES at 50 hPa at the place, and per
forecast record the whole 50 hPa field (u v T z at all points) for large-scale patterns. 2022+ is dropped unread."""
import glob, sys, numpy as np, time
T0 = time.time(); Z = np.load(sys.argv[1]); t = Z["time"].astype("datetime64[h]"); yr = Z["time"].astype("datetime64[Y]").astype(int) + 1970
P = np.load("data/raw/era5_global/points.npz"); print({k: P[k].shape for k in P.files}, flush=True)
plat, plon = P["lat"].astype(float), P["lon"].astype(float); lat, lon, elev = (Z[k].astype(float) for k in ("lat", "lon", "elev"))
st = Z["st"]; us, fi = np.unique(st, return_index=True); pt = {}
for s, i in zip(us, fi):
    d = np.hypot(plat - lat[i], ((plon - lon[i] + 180) % 360 - 180) * np.cos(np.radians(lat[i]))); j = int(d.argmin())
    if d[j] < 0.3: pt[s] = j
pi = np.array([pt.get(s, -1) for s in st]); print("stations matched", len(pt), "of", len(us), flush=True)
use = np.flatnonzero((pi >= 0) & (yr >= 2016) & (yr <= 2021)); tu = t[use]; o = np.argsort(tu, kind="stable"); use, tu = use[o], tu[o]; H1 = np.timedelta64(1, "h")
out = {k: [] for k in ("row", "lead", "top", "h50", "rec")}; F, FT, FL = [], [], []; nr = 0
for f in sorted(glob.glob("data/raw/wb2_hres_global/20*.npz")):
    if int(f[-10:-6]) > 2021: continue
    z = np.load(f); va, le = z["valid"].astype("datetime64[h]"), z["lead_h"]; lv = list(z["level"][:8]); assert lv[:4] == [50, 100, 150, 200]
    c = {x.split()[0]: (float(x.split()[1]), float(x.split()[2])) for x in z["code"]}
    keep = np.flatnonzero(np.isin(le, [24, 48, 72, 120, 168, 240]) & (va < np.datetime64("2022-01-01")))
    A = {v: z[v][:, :6][keep] * np.float32(c[v][0]) + np.float32(c[v][1]) for v in ("u", "v", "t", "z")}
    for q, r in enumerate(keep):
        a, b = np.searchsorted(tu, va[r] - H1, side="left"), np.searchsorted(tu, va[r] + H1, side="right")
        F.append(np.stack([A["u"][q, 0], A["t"][q, 0], A["z"][q, 0] / 98.0665]).astype("f4")); FT.append(va[r]); FL.append(le[r])
        if b > a:
            i = use[a:b]; j = pi[i]; zz = A["z"][q][:, j] / 9.80665 - elev[i]; w = np.stack([A[v][q][:, j] for v in "uvt"]); top = np.empty((len(i), 3, 3), "f4")
            for n in range(len(i)):
                for k in range(3): top[n, k] = np.interp([16000, 17000, 18000], zz[::-1, n], w[k, ::-1, n])
            out["row"].append(i); out["lead"].append(np.full(len(i), le[r])); out["top"].append(top); out["rec"].append(np.full(len(i), nr))
            out["h50"].append(np.column_stack([w[:, 0].T, zz[0]]).astype("f4"))
        nr += 1
    if f[-6:-4] == "12": print(f[-10:-4], len(keep), sum(map(len, out["row"])), f"{time.time() - T0:.0f}s", flush=True)
np.savez(sys.argv[2], **{k: np.concatenate(v) for k, v in out.items()}, F=np.stack(F), FT=np.array(FT), FL=np.array(FL), plat=plat, plon=plon)
