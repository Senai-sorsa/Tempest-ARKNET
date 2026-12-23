"""All balloon rows 2016-2021 at the valid times of the HRES archive (one time every ~6 days), same layout as scripts_strat_18_34/cache.py.
Usage: fc50_rows.py <out folder>. grp 0 = other stations, 2 = comparison stations. 2022+ is dropped unread."""
import glob, os, sys, zipfile, numpy as np
sys.path[:0] = [".", "scripts/global"]
import strat_ext as SE
F = "data/train/strat_rows.npz"; z = np.load(F); d = {k: z[k] for k in ("time", "st", "station", "lat", "lon", "elev")}
va = np.unique(np.concatenate([np.load(f)["valid"].astype("datetime64[h]") for f in glob.glob("data/raw/wb2_hres_global/20*.npz") if int(f[-10:-6]) <= 2021])); va = va[va < np.datetime64("2022-01-01")]
t = d["time"].astype("datetime64[h]"); k = np.searchsorted(va, t).clip(0, len(va) - 1); near = np.minimum(np.abs(t - va[k]), np.abs(t - va[(k - 1).clip(0)])) <= np.timedelta64(1, "h")
need = np.flatnonzero(near & (t < np.datetime64("2022-01-01"))); grp = np.where(SE.test_station_mask(d)[d["st"][need]], 2, 0).astype("i1"); print(len(va), "valid times;", len(need), "rows", flush=True); X = {}
for v in ("u", "v", "T", "lnp"):
    with zipfile.ZipFile(F).open(v + ".npy") as f:
        np.lib.format.read_magic(f); sh, fo, dt = np.lib.format.read_array_header_1_0(f); assert fo and dt.itemsize == 2
        X[v] = np.empty((len(need), sh[1]), "i2")
        for j in range(sh[1]): X[v][:, j] = np.frombuffer(f.read(2 * sh[0]), dt)[need]
ok = np.all([(X[v][:, [0, 2, 4]] != SE.MISSING).all(1) for v in "uvT"], 0); need = need[ok]; print("kept", ok.sum(), np.bincount(grp[ok]))
os.makedirs(sys.argv[1], exist_ok=True)
np.savez(os.path.join(sys.argv[1], "s34_rows.npz"), heights=z["heights"], station=d["station"], grp=grp[ok], qbo=SE.qbo_at(SE.qbo_table(), d["time"][need]), **{k: d[k][need] for k in ("time", "st", "lat", "lon", "elev")}, **{v: X[v][ok] for v in X})
