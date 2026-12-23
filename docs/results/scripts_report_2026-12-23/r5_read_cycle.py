"""Reads r2 (served, airports), r3 (ERA5), r4 (raw nets): size of the daily cycle against airports (regression slope of centred values), 95 % range by site bootstrap.
Usage: python r5_read_cycle.py <dir>"""
import sys, glob
import numpy as np, pandas as pd
D = sys.argv[1]; g = lambda s: pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{D}/{s}"))])
d = g("r2_[0-4].csv"); d = d[d.groupby(["id", "mo"]).h.transform("size") == 8]
d = d.merge(pd.read_csv(f"{D}/r3.csv").drop(columns=["lat", "lon"]), on=["id", "mo", "h"]).merge(g("r4_[0-3].csv"), on=["id", "mo", "h"])
c = lambda k: d[k] - d.groupby(["id", "mo"])[k].transform("mean")
rng = np.random.default_rng(0)
def slope(x, y, ids):
    q = pd.DataFrame(dict(i=ids, xy=x * y, xx=x * x)).groupby("i").sum(); f = lambda q: q.xy.sum() / q.xx.sum()
    b = [f(q.iloc[rng.integers(len(q), size=len(q))]) for _ in range(1000)]; return "%.2f [%.2f,%.2f]" % (f(q), *np.percentile(b, [2.5, 97.5]))
land = d.lsm_pt >= .5
for nm, k in (("all", d.h >= 0), ("nearest ERA5 point land", land), ("nearest ERA5 point sea", ~land), ("tropics", d.lat.abs() < 23.5), ("land tropics", land & (d.lat.abs() < 23.5)), ("23-50", d.lat.abs().between(23.5, 50))):
    print(f"\n{nm}: sites {d.id[k].nunique()} site-months {k.sum() // 8}")
    for t, o, cols in (("wind", "ws_o", ("ws_e", "ws_a", "ws_m", "ws_b")), ("T", "T_o", ("T_e", "t2_a", "T_m", "t2_b"))):
        print("  %-5s vs airports: " % t + " | ".join(f"{n} {slope(c(o)[k], c(m)[k], d.id[k])}" for n, m in zip(("ERA5", "base raw", "served", "recipe raw"), cols)))
        print("  %-5s vs ERA5:     " % t + " | ".join(f"{n} {slope(c(cols[0])[k], c(m)[k], d.id[k])}" for n, m in zip(("base raw", "served", "recipe raw"), cols[1:])))
k = land
print("\nland sites, mean by solar hour"); print(d[k].groupby("h")[["ws_o", "ws_e", "ws_a", "ws_m", "ws_b", "T_o", "T_e", "t2_a", "T_m", "t2_b", "T10_b", "calm_o", "calm_e", "calm_a", "calm_m", "calm_b"]].mean().round(2).to_string())
