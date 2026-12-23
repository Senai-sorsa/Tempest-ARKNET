"""A2 (after b_labs chose c = 0 and lidar coverage was only 0.3-0.5): is the lidar of 2019-23 the same instrument quality as before?
Descriptive. (1) lidar - net by site and year in cache2 (2019-23, median, robust sd, share outside +-20 K); (2) SABER - lidar of the referee by period."""
import sys
sys.path.insert(0, "../scripts_upper_34_80")
from common import *
from common import ZX, ZO, np
from e1_correct import prep
d = prep("lidar", 2019, 2023); e = d["y"] - d["mu"]; raw = d["T"][:, 1:22]
print("levels", (ZO[::3] / 1e3).astype(int))
for la in np.unique(np.round(d["lat"], 1)):
    for y in range(2019, 2024):
        q = (np.round(d["lat"], 1) == la) & (d["year"] == y)
        if q.sum() < 5: continue
        x = e[q][:, ::3]; r = raw[q][:, ::3]
        print(la, y, q.sum(), "| median", " ".join("%5.1f" % v for v in np.nanmedian(x, 0)), "| robust sd", " ".join("%5.1f" % v for v in (np.nanpercentile(x, 84, 0) - np.nanpercentile(x, 16, 0)) / 2), "| share |e|>20", " ".join("%.2f" % v for v in np.nanmean(np.where(np.isfinite(x), abs(x) > 20, np.nan), 0)), "| finite", " ".join("%.2f" % v for v in np.isfinite(x).mean(0)))
z = np.load("docs/ideas/upper_levels_2026-12-22/scripts_other_fields/a_referee.npz")
for s in np.unique(z["r_site"]):
    for a, b in ((2002, 2006), (2007, 2011), (2012, 2016), (2017, 2018), (2019, 2021)):
        q = (z["r_site"] == s) & (z["r_inst"] == "saber") & (z["r_year"] >= a) & (z["r_year"] <= b); x = z["r_d"][q][:, 1:22:3]
        if q.sum() > 7: print(f"SABER-lidar {s[:9]:9s} {a}-{b} {q.sum():4d} mean", " ".join("%5.1f" % v for v in np.nanmean(x, 0)), "| median", " ".join("%5.1f" % v for v in np.nanmedian(x, 0)), "| robust sd", " ".join("%5.1f" % v for v in (np.nanpercentile(x, 84, 0) - np.nanpercentile(x, 16, 0)) / 2))
