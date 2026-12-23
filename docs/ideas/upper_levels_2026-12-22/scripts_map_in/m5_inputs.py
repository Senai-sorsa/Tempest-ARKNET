"""Are the inputs of the SABER rows and of the MERRA-2 rows built alike? Same nearest grid column looked up in the D6 file for a few SABER rows; feature spread side by side. Usage: m5_inputs.py <mapdir>"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
from common import np, uf, load
B = uf.load(); d = load("saber", 2021, 2021); z = np.load(os.path.join(sys.argv[1], "m_2021.npz")); X, M = z["X"].astype(float), z["meta"]; t = M[:, 2].astype(int).astype("datetime64[D]")
q = {"X": X, "lat": M[:, 0], "lon": M[:, 1], "hour": M[:, 3], "month": t.astype("datetime64[M]").astype(int) % 12, "doy": (t - t.astype("datetime64[Y]")).astype(int)}
print("dtypes", {k: (v.dtype, v.shape) for k, v in d.items() if k in ("X", "lat", "lon", "hour", "doy", "month", "day")})
for k in ("lat", "lon", "hour", "doy", "month"): print(k, "saber", np.percentile(d[k], [0, 25, 50, 75, 100]).round(1), "merra", np.percentile(q[k], [0, 25, 50, 75, 100]).round(1))
u = d["day"].astype("datetime64[D]"); print("month/doy agree with day:", (u.astype("datetime64[M]").astype(int) % 12 == d["month"]).mean(), np.unique((u - u.astype("datetime64[Y]")).astype(int) - d["doy"], return_counts=True)); print("hours", np.unique(d["hour"], return_counts=True))
a, b = uf.features(B, {**d, "month": d["month"].astype(int), "hour": d["hour"].astype(float)}), uf.features(B, q); w = lambda la: np.cos(np.radians(la)) * 0 + 1
s = b.std(0) + 1e-6; dm, ds = (a.mean(0) - b.mean(0)) / s, a.std(0) / s; o = np.argsort(-abs(dm))[:8]; print("largest mean shift: col, shift in sd, sd ratio"); [print("  ", i, round(float(dm[i]), 2), round(float(ds[i]), 2)) for i in o]; print("largest sd ratio", [(int(i), round(float(ds[i]), 2)) for i in np.argsort(-ds)[:6]])
from importlib import util; sp = util.spec_from_file_location("d6", "scripts/global/build_d6_clim.py"); D6 = util.module_from_spec(sp); sp.loader.exec_module(D6)
day = u[0]; res, la, lo = D6.read_day(f"data/raw/merra2_d6/{str(day).replace('-', '')}.nc4"); res = res[:, [0, 1, 2, 3, 5]]
for i in np.flatnonzero(u == day)[:4]:
    g = int(np.argmin(abs(la - d["lat"][i]))) * lo.size + int(np.argmin(abs((lo - d["lon"][i] + 180) % 360 - 180))); print("row", i, "T34 cache", d["X"][i, 0, uf.K34].round(2), "file 00", res[0, 0, uf.K34, g].round(2), "file 12", res[1, 0, uf.K34, g].round(2), "hour", d["hour"][i], "max |diff| over all inputs", [round(float(np.nanmax(abs(d["X"][i] - res[k, :, :, g]))), 3) for k in (0, 1)])
