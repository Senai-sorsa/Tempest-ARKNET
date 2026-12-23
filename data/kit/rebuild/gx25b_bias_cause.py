"""GX25b: cause of the GX25 flags (DEV 2022-23 rows only). For each band: bias of model mean, bias of the station
climatology bank (1991-2020 balloons), slope of truth on model mean (slope > 1 = shrunk mean, not a fixed offset),
and bias after removing the shrinkage part. Afternoon v 0-1 km split by station.
Rule (before run): call a flag a FIXED ERROR (data/frame/sign/time) only if it remains after the slope fit
(|intercept-type bias| >= 10 % CRPS with CI excluding 0) AND the climate bank does not show the same bias."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB
from tempest.profiles.to_heights import HEIGHTS
c, y, _, cl = RB.load()
m = RB.load_model(sys.argv[1] if len(sys.argv) > 1 else "ra78h_tz1k", c)
dev = c.year.isin([2022, 2023]).to_numpy(); c = c[dev].reset_index(drop=True)
t = pd.to_datetime(c.time_utc); solar = ((t.dt.hour + t.dt.minute / 60 + c.lon / 15) % 24).to_numpy()
for v in ("u", "v", "T"):
    Y, X, C = y[v][dev], np.nanmean(m[v][dev], 1), np.nanmean(cl[v][dev], 1)
    for lo, hi in ((0, 1000), (1000, 5000), (5000, 12000), (12000, 18000)):
        k = (HEIGHTS > lo) & (HEIGHTS <= hi)
        a, b, cc = (np.nanmean(Z[:, k], 1) for Z in (Y, X, C))
        ok = np.isfinite(a) & np.isfinite(b)
        xm = b[ok] - b[ok].mean(); sl = float(np.sum(xm * (a[ok] - a[ok].mean())) / np.sum(xm ** 2))
        resid = a[ok] - (b[ok] + (sl - 1) * xm)
        print(f"{v} {lo/1000:2.0f}-{hi/1000:2.0f} bias model {np.nanmean(a-b):+.3f} clim {np.nanmean(a-cc):+.3f}  slope {sl:.3f}  "
              f"truth mean {np.nanmean(a):+.2f} model mean {np.nanmean(b):+.2f} clim mean {np.nanmean(cc):+.2f}")
k = HEIGHTS <= 1000; e = np.nanmean(y["v"][dev][:, k] - np.nanmean(m["v"][dev], 1)[:, k], 1)
d = pd.DataFrame(dict(st=c.station, lat=c.lat, lon=c.lon, e=e, aft=(solar >= 12) & (solar < 18), hr=t.dt.hour))
print(d[d.aft].groupby("st").agg(n=("e", "size"), bias=("e", "mean"), lat=("lat", "first"), lon=("lon", "first"), hr=("hr", "median")).sort_values("bias").to_string())
