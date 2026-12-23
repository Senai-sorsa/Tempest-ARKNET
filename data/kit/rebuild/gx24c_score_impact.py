"""GX24c: score impact of the g0 height frame on DEV 2022-23 (rows years 2022-23 only).
Truth y (IGRA, g0 frame) -> y_w = wgs84_regrid(y) (real heights). Model ra78h_tz1k members m (g0 frame, as trained).
Columns: CRPS(m, y) [as benched]; CRPS(m, y_w) [current model vs real heights]; CRPS(regrid(m), y_w) [output-side fix].
Rule (set before the run): output-fix gain < 0.2 % in every u/v/T band -> a rebuild + retrain is not needed (the fix
can gain at most what moving the whole frame gains); >= 0.5 % in any band -> full rebuild + retrain.
"""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB
from tempest.profiles.to_heights import HEIGHTS, wgs84_regrid


def crps(X, y):  # X (n, M, H), y (n, H) -> (n, H); fair-free standard ensemble CRPS via sorted members
    Xs = np.sort(X, 1); M = X.shape[1]; w = (2 * np.arange(1, M + 1) - M - 1)[None, :, None]
    return np.mean(np.abs(X - y[:, None]), 1) - np.sum(w * Xs, 1) / M ** 2


c, y, _, _ = RB.load()
dev = c.year.isin([2022, 2023]).to_numpy()
lat, elev = c.lat.to_numpy()[dev], c.elev.to_numpy()[dev]
m = RB.load_model(sys.argv[1] if len(sys.argv) > 1 else "ra78h_tz1k", c)
gain_max = 0.0
for v in ("u", "v", "T"):
    Y, X = y[v][dev], m[v][dev]
    Yw = wgs84_regrid(Y, lat, elev)
    Xw = wgs84_regrid(X, lat[:, None], elev[:, None])
    for lo, hi in ((0, 1000), (1000, 5000), (5000, 12000), (12000, 18000)):
        k = (HEIGHTS > lo) & (HEIGHTS <= hi)
        a, b, cc = (float(np.nanmean(crps(A, B)[:, k])) for A, B in ((X, Y), (X, Yw), (Xw, Yw)))
        g = 100 * (cc - b) / b; gain_max = max(gain_max, -g)
        print(f"{v} {lo/1000:4.0f}-{hi/1000:2.0f} km  CRPS benched {a:.4f}  vs real heights {b:.4f} ({100*(b-a)/a:+.2f} %)  output fix {cc:.4f} ({g:+.2f} %)")
    d = np.nanmean(np.abs(Yw - Y), 0)
    print(f"{v} truth shift mean abs by height: 5 km {d[np.searchsorted(HEIGHTS, 5000)]:.3f}  10 km {d[np.searchsorted(HEIGHTS, 10000)]:.3f}  16 km {d[np.searchsorted(HEIGHTS, 16000)]:.3f}")
print(f"largest output-fix gain {gain_max:.2f} % ->", "rebuild NOT needed (< 0.2 %)" if gain_max < 0.2 else "REBUILD (>= 0.5 %)" if gain_max >= 0.5 else "grey zone 0.2-0.5 %")
