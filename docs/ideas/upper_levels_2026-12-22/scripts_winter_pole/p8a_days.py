"""Rows for p8: MERRA-2 minus net at the two lidar sites (44, 48 N) on every day on disk, 3-hourly, October-March 2019-2023. No fitting. MERRA-2 often ends below 76 km: a column counts if it reaches 70 km. Usage: p8a_days.py WP"""
import sys, os, glob, numpy as np
WP = os.path.abspath(sys.argv[1]); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import predict, uf
import f1a_mls_judge as J
import xarray as xr
SITE = {"haute.provence": (43.93, 5.71), "hohenpeissenberg": (47.80, 11.02)}; o = {}
for p in sorted(glob.glob("data/raw/merra2_d6l/*.nc4")):
    s, d = os.path.basename(p)[:-4].rsplit("_", 1); y, m = int(d[:4]), int(d[4:6]); assert y <= 2023
    if s not in SITE or m in (4, 5, 6, 7, 8, 9): continue
    with xr.open_dataset(p) as ds: t = ds["time"].values.astype("datetime64[s]")
    res, la, lo = J.D6.read_day(p); D = np.datetime64(f"{d[:4]}-{d[4:6]}-{d[6:]}"); c = J.nearest(la, lo, *SITE[s])
    for k in range(len(t)):
        X = res[k][[0, 1, 2, 3, 5]][:, :, c]
        if not (np.isfinite(X[:, uf.IN_K]).all() and np.isfinite(X[:3][:, uf.OUT_K][:, :18]).all()): continue
        h = int((t[k] - D.astype("datetime64[s]")).astype("timedelta64[h]").astype(int))
        for a, v in dict(X=X.astype("f4"), lat=SITE[s][0], lon=SITE[s][1], month=m - 1, doy=int((D - np.datetime64(f"{y}-01-01")).astype(int)), hour=h, year=y, day=int(D.astype(int))).items(): o.setdefault(a, []).append(v)
d = {k: np.array(v) for k, v in o.items()}; mu = np.concatenate([predict({k: v[i:i + 1500] for k, v in d.items() if k != "day"})[1] for i in range(0, len(d["day"]), 1500)])
np.savez(f"{WP}/days_44_48N.npz", e=(d["X"][:, :3][:, :, uf.OUT_K] - mu).astype("f4"), **{k: d[k] for k in ("lat", "hour", "year", "day", "doy")}); print("rows", len(mu), "site-days", len(set(zip(d["lat"], d["day"]))))
