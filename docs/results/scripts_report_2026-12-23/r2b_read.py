"""Reads the parts of r2_hour_of_day.py. Cycles: value minus 8-hour mean, site-month groups complete in all 8 hours; ranges by site bootstrap."""
import sys
import numpy as np, pandas as pd
d = pd.concat([pd.read_csv(f) for f in sys.argv[1:]]); d = d[d.groupby(["id", "mo"]).h.transform("size") == 8]
print("sites", d.id.nunique(), "site-months", len(d) // 8)
d["belt"] = np.where(d.lat.abs() < 23.5, "0-23.5", np.where(d.lat.abs() < 50, "23.5-50", "50-90"))
for c in ("ws", "T"):
    for q in "om": d[f"{c}c_{q}"] = d[f"{c}_{q}"] - d.groupby(["id", "mo"])[f"{c}_{q}"].transform("mean")
def ci(x, f):
    ids = x.id.unique(); g = {i: x[x.id == i] for i in ids}; r = np.random.default_rng(0)
    v = [f(pd.concat([g[i] for i in r.choice(ids, len(ids))])) for _ in range(150)]
    return f"{f(x):+.2f} [{np.percentile(v, 2.5):+.2f},{np.percentile(v, 97.5):+.2f}]"
slope = lambda c: lambda x: (x[f"{c}c_o"] * x[f"{c}c_m"]).sum() / (x[f"{c}c_o"] ** 2).sum()
for b in ("all", "0-23.5", "23.5-50", "50-90"):
    x = d if b == "all" else d[d.belt == b]
    print(f"\n{b}: sites {x.id.nunique()} | cycle size model/observed (1 = right): wind {ci(x, slope('ws'))}  T {ci(x, slope('T'))}")
    print(x.groupby("h")[["wsc_o", "wsc_m", "Tc_o", "Tc_m", "ws_o", "ws_m", "calm_o", "calm_m", "str_o", "str_m", "Tsd_o", "Tsd_m"]].mean().round(2).to_string())
nt = d[d.h.isin((0, 3, 21))]; dy = d[d.h.isin((9, 12, 15))]
for n, x in (("night", nt), ("day", dy)):
    print(n, "wind model minus observed", ci(x, lambda q: (q.ws_m - q.ws_o).mean()), "| calm share gap", ci(x, lambda q: (q.calm_m - q.calm_o).mean()), "| >8 m/s gap", ci(x, lambda q: (q.str_m - q.str_o).mean()))
# hours balloons fly (00/12 UTC) against the other hours
d["utc"] = (d.h - d.lon / 15) % 24; near = np.minimum((d.utc % 12), 12 - d.utc % 12) <= 1.6
for n, x in (("near 00/12 UTC", d[near]), ("other hours", d[~near])):
    print(n, "rms cycle error wind", ci(x, lambda q: np.sqrt(((q.wsc_m - q.wsc_o) ** 2).mean())), "T", ci(x, lambda q: np.sqrt(((q.Tc_m - q.Tc_o) ** 2).mean())))
