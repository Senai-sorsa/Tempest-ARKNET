"""2021 rows of strat_rows.npz away from the 44 comparison stations (the validation rows the shipped copula was fitted on), streamed height by height. Usage: cache_2021.py <cache dir>"""
import os, sys, zipfile, numpy as np
sys.path[:0] = [".", "scripts/global"]
import strat_ext as SE
from tempest.output.strat_ext import EXT_M, VARS
F = "data/train/strat_rows.npz"; z = np.load(F); d = {k: z[k] for k in ("time", "st", "station", "lat", "lon", "elev")}; Hh = z["heights"]
yr = d["time"].astype("datetime64[Y]").astype(int) + 1970; need = np.flatnonzero((yr == 2021) & ~SE.test_station_mask(d)[d["st"]])
cols = [int(np.flatnonzero(Hh == h)[0]) for h in list(SE.COND) + list(EXT_M)]; X = {}
for v in VARS:
    with zipfile.ZipFile(F).open(v + ".npy") as f:
        np.lib.format.read_magic(f); sh, fo, dt = np.lib.format.read_array_header_1_0(f); assert fo and dt.itemsize == 2
        res = np.empty((len(need), len(cols)), "f4")
        for j in range(sh[1]):
            b = np.frombuffer(f.read(2 * sh[0]), dt)[need].astype("f4")
            if j in cols: res[:, cols.index(j)] = np.where(b == SE.MISSING, np.nan, b / 10)
    X[v] = res
ok = np.all([np.isfinite(X[v][:, :3]).all(1) for v in VARS], 0); need = need[ok]; print("rows 2021", len(need), "stations", len(set(d["st"][need])))
np.savez(os.path.join(sys.argv[1], "rows_2021.npz"), st=d["st"][need], **{k: d[k][need] for k in ("time", "lat", "lon", "elev")}, **{v: X[v][ok] for v in VARS})
