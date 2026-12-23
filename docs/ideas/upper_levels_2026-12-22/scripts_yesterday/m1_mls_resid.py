"""All screened MLS profiles of each satellite day: T minus F1a on the MERRA-2 column of the nearest 00/12 UTC map. Usage: m1_mls_resid.py <outdir> <y0> <y1>. No fitting."""
import glob, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
from build_cache import D6, J, E, interp, DAY
import xarray as xr
OUT, y0, y1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); assert 2012 <= y0 <= y1 <= 2023; t0 = time.time(); B = uf.load()
for y in range(y0, y1 + 1):
    R = []
    for m in sorted(glob.glob(f"data/raw/sat_d8/mls/{y}_*.npz")):
        date = np.datetime64(f"{y}-01-01") + (int(m[-7:-4]) - 1) * DAY; p = "data/raw/merra2_d6/" + str(date).replace("-", "") + ".nc4"
        if not os.path.exists(p): continue
        with np.load(m) as z:
            if "T" not in z.files: continue
            d = {k: z[k] for k in z.files}
        s0 = date.astype("M8[s]")
        with xr.open_dataset(p) as ds: hh = np.array([(t - s0).astype(float) / 3600 for t in ds["time"].values.astype("M8[s]")])
        res, la, lo = D6.read_day(p); t = (E.TAI93 + d["time_tai93"].astype("m8[s]") - s0).astype("m8[s]").astype(float) / 3600; i = np.flatnonzero(E.screen(d) & (t >= 0) & (t < 24))
        k = np.abs(t[i][:, None] - hh[None]).argmin(1); a, b = d["lat"][i].astype(float), d["lon"][i].astype(float)
        g = np.array([J.nearest(la, lo, x, w) for x, w in zip(a, b)]); X = res[k[:, None], np.array([0, 1, 2, 3, 5])[None], :, g[:, None]].astype("f4")
        T = np.where((d["T_prec"][i] > 0) & (d["T"][i] > 120) & (d["T"][i] < 360), d["T"][i], np.nan).astype(float); Y = np.stack([interp(q.astype(float), w)[1:22] for q, w in zip(d["gph_m"][i], T)])
        ok = np.isfinite(X[:, :, uf.IN_K]).all((1, 2)) & (np.isfinite(Y).sum(1) > 15); X, Y, a, b, tt = X[ok], Y[ok], a[ok], b[ok], t[i][ok]; doy = float((date - np.datetime64(f"{y}-01-01")).astype(int)); n = len(a)
        _, mu, sd = uf.predict(B, dict(X=X, lat=a, lon=b, month=np.full(n, int(str(date)[5:7]) - 1), doy=np.full(n, doy), hour=hh[k[ok]], lst=(tt + b / 15) % 24))
        R.append((Y - mu[:, 0], a, b, tt, np.full(n, int(date.astype(int))), np.full(n, doy)))
    np.savez(os.path.join(OUT, f"mls_{y}.npz"), **{k: np.concatenate([r[j] for r in R]).astype("f4") for j, k in enumerate(("r", "lat", "lon", "t", "day", "doy"))}); print(y, sum(len(r[1]) for r in R), "profiles", len(R), "days", round(time.time() - t0), "s", flush=True)
