"""How much of the airport 10 m wind error is a fixed offset of the place? Reads the CSVs of r2 (served) and r4 (base raw, recipe raw). Look only.
Usage: python r10_place_error.py <folder with r2_*.csv and r4_*.csv>"""
import sys, glob
import numpy as np, pandas as pd
S = sys.argv[1]; load = lambda p: pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{S}/{p}_[0-9].csv"))])
a = load("r2"); b = load("r4")
d = a.merge(b, on=["id", "mo", "h"]); rng = np.random.default_rng(0); print("rows", len(d), "sites", d.id.nunique())
for n, m, o in (("served speed", "ws_m", "ws_o"), ("recipe speed", "ws_b", "ws_o"), ("served T", "T_m", "T_o"), ("recipe T", "t2_b", "T_o")):
    e = d.assign(e=d[m] - d[o]); p = e.groupby("id").e.mean(); ids = p.index.to_numpy()
    bs = [np.std(p.loc[rng.choice(ids, len(ids))], ddof=1) for _ in range(500)]
    print(f"{n:13s} mean {p.mean():+.2f}  sd of site offsets {p.std():.2f} [{np.percentile(bs,2.5):.2f}, {np.percentile(bs,97.5):.2f}]  rms all {np.sqrt((e.e**2).mean()):.2f}  share of squared error that is site offset {(p**2).mean()/(e.e**2).mean():.2f}  worst {p.min():+.1f} {p.max():+.1f}")
g = d.groupby("id")[["ws_o", "ws_m", "ws_b"]].mean(); print("site-mean speed, sd between sites: observed %.2f served %.2f recipe %.2f; correlation served %.2f recipe %.2f" % (*g.std(), g.corr().iloc[0, 1], g.corr().iloc[0, 2]))
s = d.groupby("h")[["str_o", "str_m", "calm_o", "calm_m"]].mean().round(3); print("share over 8 m/s and under 1 m/s by solar hour, observed and served"); print(s.to_string())
