"""a1_columns.py for the lidar DEV places only, both sites (cache3). Usage: fix_any.py <outdir> x <y0> <y1>"""
import os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "scripts_any_date"))
src = open(os.path.join(H, "..", "scripts_any_date", "a1_columns.py"), encoding="utf-8").read()
a = "    P = places(); t0"; assert src.count(a) == 1
src = src.replace(a, "    P = lid(); t0").replace("def places():", '''def lid():
    l = load("lidar", 2022, 2023); k = np.arange(len(l["lat"])); assert np.isfinite(l["lat"] + l["lon"]).all(); s = np.clip(np.floor(l["doy"].astype(float) / 365.25 * 36).astype(int), 0, 35)
    return np.c_[np.ones(k.size), k, l["lat"], l["lon"], s, (l["hour"] >= 6) & (l["hour"] < 18)]
def places():''')
__file__ = os.path.join(H, "..", "scripts_any_date", "a1_columns.py"); exec(compile(src, "a1_lidar", "exec"))
