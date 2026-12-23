"""F1a against MERRA-2 T by year (same random columns as m1): is it worse on some of its own training years? Usage: m4_years.py <mapdir>   (a measurement, no rule)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
from common import np, uf, ZO
B = uf.load(); print({k: B[k].tolist() for k in B if B[k].size < 4 and k not in ("fm",)})
print("year  n  | rms T K 40 50 60 70 76 | mean error same | 99.9 % |err| 60 km | U rms 40 60 | V rms 40 60 | in T34 mean")
for y in range(1991, 2024):
    with np.load(os.path.join(sys.argv[1], f"m_{y}.npz")) as z: X, M = z["X"].astype(float), z["meta"]
    t = M[:, 2].astype(int).astype("datetime64[D]"); d = {"X": X, "lat": M[:, 0], "lon": M[:, 1], "hour": M[:, 3], "month": t.astype("datetime64[M]").astype(int) % 12, "doy": (t - t.astype("datetime64[Y]")).astype(int)}
    _, m, s = uf.predict(B, d); E = X[:, :3, uf.OUT_K] - m; j = [int(np.argmin(abs(ZO / 1e3 - h))) for h in (40, 50, 60, 70, 76)]; r = np.sqrt(np.nanmean(E ** 2, 0))
    print(y, len(X), "|", r[0, j].round(1), "|", np.nanmean(E[:, 0], 0)[j].round(1), "|", round(float(np.nanpercentile(abs(E[:, 0, j[2]]), 99.9)), 1), "|", r[1, j[:3:2]].round(1), "|", r[2, j[:3:2]].round(1), "|", X[:, 0, uf.K34].mean().round(1), flush=True)
