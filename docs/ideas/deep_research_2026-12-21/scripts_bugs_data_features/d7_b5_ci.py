"""Station-bootstrap CI for the d6 signature, 3 seeds. b5 set only (2019-21)."""
import numpy as np, pandas as pd
R = "data/kit/rebuild/"; c = pd.read_csv(R + "b5_cases.csv")
assert pd.to_datetime(c.time_utc).dt.year.between(2019, 2021).all()
H = np.r_[10, 50, 100, 150, 200, 300, 500, 750, 1000, 1250, 1500, 2000, np.arange(2500, 18001, 500)]
t = np.load(R + "b5_truth.npz"); la = np.abs(c.lat.to_numpy()); st = c.station.to_numpy()
Z = {"trop": la < 23.5, "mid": (la >= 23.5) & (la < 60), "polar": la >= 60}
W = [("v", "trop", 17500, 18000), ("u", "trop", 17500, 18000), ("v", "trop", 13000, 14000), ("u", "mid", 13500, 14500), ("v", "mid", 13500, 14500),
     ("v", "mid", 17500, 18000), ("T", "polar", 15500, 17500), ("T", "trop", 17000, 18000), ("T", "mid", 17000, 18000), ("T", "trop", 100, 1000)]
g = np.random.default_rng(0)
for s in (100, 200, 300):
    z = np.load(R + f"b5_gxs_lr4nf4k_s{s}.npz"); arr = {v: z[v] for v in "uvT"}
    for v, n, a, b in W:
        k = np.where((H >= a) & (H <= b))[0]; m = Z[n]
        x = arr[v][m][..., k]; q = t[v][m][:, k].astype(float)
        e = q - x.mean(1); V = x.var(1, ddof=1) * (1 + 1 / x.shape[1]); V = np.where(np.isfinite(e), V, np.nan)
        S = np.unique(st[m]); f = lambda i: (np.nanmean(-e[i]), np.sqrt(np.nanmean(V[i]) / np.nanmean((e[i] - np.nanmean(e[i], 0)) ** 2)))
        ix = [np.where(st[m] == u)[0] for u in S]
        B = np.array([f(np.concatenate([ix[j] for j in g.integers(len(S), size=len(S))])) for _ in range(400)])
        p, lo, hi = f(np.arange(m.sum())), *np.percentile(B, [2.5, 97.5], 0)
        print(f"s{s} {v} {n:5s} {a:5d}-{b:5d} bias {p[0]:+.2f} [{lo[0]:+.2f},{hi[0]:+.2f}]  spr/err {p[1]:.2f} [{lo[1]:.2f},{hi[1]:.2f}] stations {len(S)}", flush=True)
