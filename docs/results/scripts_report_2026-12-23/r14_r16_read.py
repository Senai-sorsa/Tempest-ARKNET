"""Reads the r14 (daily T cycle) and r16 (pad height against model ground) tables. Usage: python r14_r16_read.py <folder of the csv files>"""
import sys, numpy as np, pandas as pd
S = sys.argv[1]; rng = np.random.default_rng(0)
d = pd.concat([pd.read_csv(f"{S}/r14_{k}.csv") for k in range(3)]); d = d[d.groupby(["id", "month"]).utc.transform("size") == 8]
R = []
for (i, m), g in d.groupby(["id", "month"]):
    g = g.sort_values("utc"); w = np.exp(-2j * np.pi * g.lst.to_numpy() / 24); a, b = 2 * (g.obs * w).mean(), 2 * (g.served * w).mean()
    R.append((i, m, g.lat.iloc[0], np.ptp(g.obs), np.ptp(g.served), abs(a), abs(b), (b / a).real, (np.angle(a / b) * 24 / (2 * np.pi)), g.served.mean() - g.obs.mean()))
R = pd.DataFrame(R, columns="id m lat ro rs ao as_ proj lag bias".split()); print("T cycle:", R.id.nunique(), "airports", len(R), "site-months; level bias not used (model ground)")
for n, g in (("all", R), ("large cycles, observed range over 6 K", R[R.ro > 6]), ("small, under 3 K", R[R.ro < 3])):
    s = g.ao.pow(2).sum(); f = lambda x: (x.proj * x.ao**2).sum() / x.ao.pow(2).sum(); b = [f(g.sample(frac=1, replace=True, random_state=int(k))) for k in rng.integers(1e9, size=300)]
    print(f"  {n}: {len(g)}; range observed {g.ro.mean():.2f} served {g.rs.mean():.2f} K; share of the cycle present {f(g):.2f} [{np.quantile(b, .025):.2f}, {np.quantile(b, .975):.2f}]; median peak shift {g.lag.median():+.1f} h (+ = served later)")
dz = np.concatenate([np.loadtxt(f"{S}/r16_{k}.csv.dz") for k in range(3)]); print("pad minus model ground,", len(dz), "balloon sites: share over 100/200/400 m", [round(float((abs(dz) > x).mean()), 3) for x in (100, 200, 400)], "min/max", dz.min(), dz.max())
r = pd.concat([pd.read_csv(f"{S}/r16_{k}.csv") for k in range(3)]).dropna(); print(r.id.nunique(), "sites over 200 m,", len(r), "values")
r["a"] = r.pad - r.obs; r["b"] = r.ground - r.obs
for (z, c), g in r.groupby(["z", "var"]):
    ids = [x for _, x in g.groupby("id")]; h = lambda x: 100 * ((x.b**2).sum() / (x.a**2).sum() - 1); B = [h(pd.concat([ids[j] for j in rng.integers(len(ids), size=len(ids))])) for _ in range(300)]
    print(f"  {z/1000:4.0f} km {c}: step between the two readings rms {np.sqrt(((g.pad-g.ground)**2).mean()):.2f} m/s; squared error if read above sea level {h(g):+.1f} % [{np.quantile(B, .025):+.1f}, {np.quantile(B, .975):+.1f}]")
