"""Reads the r12 tables: bias, rms of the mean, site-offset sd, 5-95 % coverage, with a station bootstrap. Usage: python r12_read.py a.csv b.csv"""
import sys, numpy as np, pandas as pd
d = pd.concat([pd.read_csv(f) for f in sys.argv[1:]]); rng = np.random.default_rng(0)
print(d.id.nunique(), "sites", len(d) // 4, "rows; 64 members, honest coverage about .87; rho in %")
def ci(g, f):
    s = [x for _, x in g.groupby("id")]; b = [f(pd.concat([s[i] for i in rng.integers(len(s), size=len(s))])) for _ in range(300)]; return "%.2f [%.2f, %.2f]" % (f(g), *np.quantile(b, (.025, .975)))
for v, g in d.groupby("var"):
    print(f"{v:4s} bias {ci(g, lambda x: x.err.mean())}  rms {np.sqrt((g.err**2).mean()):.2f}  sd of site means {g.groupby('id').err.mean().std():.2f}  member sd {g.sd.mean():.2f}  inside {ci(g, lambda x: x.inside.mean())}")
    h = pd.cut(g.el, [-500, 200, 800, 6000]); print("     by site height (<200, 200-800, >800 m): bias", g.groupby(h, observed=True).err.mean().round(2).tolist(), "inside", g.groupby(h, observed=True).inside.mean().round(2).tolist(), "sites", g.groupby(h, observed=True).id.nunique().tolist())
    m = g.groupby("id").err.mean(); print("     worst site means", m.reindex(m.abs().sort_values(ascending=False).index)[:4].round(2).to_dict())
