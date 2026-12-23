"""Join at 18 km: generator top (16, 17, 18 km) to the balloon-trained sampler (19 km up). Step sizes across it and the bend at 18 km, by belt.
Rule set before: healthy = drawn / seen .90-1.10 in every belt and variable for steps 17-19, 18-19, 18-20, 16-20 km and the bend 17-18-19 km.
Balloons of odd stations 2020-21 (DEV=1: 2022-23, look only); each draw starts from the balloon's own 16-18 km. Station bootstrap for the worst cells.
Usage: l3_join18.py   (cwd = repo root)"""
import sys, os, numpy as np, pandas as pd
sys.path[:0] = [os.getcwd(), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_short_waves")]
from tempest.output import strat_ext as se
from tempest.ingest import indices
import strat_links as SL
tab = indices.load("data/raw/indices"); tab.index = pd.to_datetime(tab.index.astype(str)); key = {(i.year, i.month): (r.qbo30, r.qbo50) for i, r in tab.iterrows()}
d = dict(np.load("data/train/strat_rows.npz")); H = d["heights"]; t = d["time"]; yr = t.astype("datetime64[Y]").astype(int) + 1970; rng = np.random.default_rng(0)
y0, y1 = (2022, 2023) if os.environ.get("DEV") else (2020, 2021); c = np.flatnonzero((yr >= y0) & (yr <= y1) & (d["st"] % 2 == 1)); la = abs(d["lat"][c].astype(float))
k = np.sort(np.concatenate([rng.choice(q, min(15000, len(q)), replace=False) for q in (c[(la >= a) & (la < b)] for a, b in ((0, 25), (25, 50), (50, 91)))]))
hj = [int(np.flatnonzero(H == h)[0]) for h in (16e3, 17e3, 18e3, 19e3, 20e3, 21e3, 22e3)]
Y = np.stack([d[v][k][:, hj].astype(float) for v in "uvT"], 1); Y[Y < -9000] = np.nan; Y /= 10
q = np.array([key.get((x.year, x.month), (np.nan,) * 2) for x in pd.DatetimeIndex(t[k])], float); ok = np.isfinite(Y).all((1, 2)) & np.isfinite(q).all(1); Y, k, q = Y[ok], k[ok], q[ok]
g = lambda n: d[n][k].astype(float); st = np.unique(d["st"][k], return_inverse=True)[1]; W = np.random.default_rng(1).multinomial(st.max() + 1, np.ones(st.max() + 1) / (st.max() + 1), 300).astype(float)
top = {v: Y[:, i, :3] for i, v in enumerate("uvT")}; a = (g("lat"), g("lon"), t[k].astype("datetime64[m]"), g("elev"), top, q); arms = {}
for nm, b in (("default", "models/global/strat_v2_fit2021"), ("s1.138", "models/global/strat_v2_fit2021_sd3")): arms[nm] = se.StratExt(b).sample(*a, seed=1)
arms["links"] = SL.sample(se.StratExt("models/global/strat_v2_fit2021"), SL.load(), *a, seed=1)
F = {"17-19": lambda x: x[:, 3] - x[:, 1], "18-19": lambda x: x[:, 3] - x[:, 2], "18-20": lambda x: x[:, 4] - x[:, 2], "16-20": lambda x: x[:, 4] - x[:, 0], "bend18": lambda x: x[:, 3] - 2 * x[:, 2] + x[:, 1], "bend19": lambda x: x[:, 4] - 2 * x[:, 3] + x[:, 2], "bend20": lambda x: x[:, 5] - 2 * x[:, 4] + x[:, 3]}
bl = np.digitize(abs(g("lat")), [25, 50]); print(f"{y0}-{y1}: n {np.bincount(bl)}; drawn / seen rms [95 % by station]", *F, sep=" | ")
for nm, o in arms.items():
    for i, v in enumerate("uvT"):
        M = np.concatenate([Y[:, i, :3], o[v][:, :4]], 1)
        for b in range(3):
            r = []
            for f in F.values():
                m = bl == b; s = lambda x: np.bincount(st[m], f(x)[m]**2, st.max() + 1); A, B = s(M), s(Y[:, i]); q_ = np.sqrt(W @ A / (W @ B)); r.append(f"{np.sqrt(A.sum() / B.sum()):.2f} [{np.quantile(q_, .025):.2f},{np.quantile(q_, .975):.2f}]")
            print(f"{nm:8s} {v} {('<25', '25-50', '>50')[b]:6s}", " | ".join(r))
