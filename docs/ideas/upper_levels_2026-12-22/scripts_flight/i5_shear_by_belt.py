"""Where is the wind shear of the recipe too weak or too strong? Mean squared wind step over 0.5, 1, 2 and 4 km, members / balloons (1 = right), by belt and height. The balloons' value is a mean over cases, the members' a mean over cases and members.
Honest members have the same expected squared step as the balloons, whatever the spread of the mean. DEV 2022-23 (recipe seeds a, b, c) and, for the years 2019-21, the members before the late steps. Station bootstrap on seed a and on 2019-21. Look only."""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, rebuild_bench as RB, earthgram_global as EG
H = np.asarray(EG.heights(), float); R = "data/kit/rebuild/"; c, y, _, _ = RB.load(); dev = c.year.isin([2022, 2023]).to_numpy(); b = pd.read_csv(R + "b5_cases.csv"); yb = np.load(R + "b5_truth.npz")
Z = [(1500, 5000), (5000, 9000), (9000, 12000), (12000, 15000), (15000, 18001)]; L = [(0, 12), (12, 23), (23, 35), (35, 50), (50, 90)]
def d2(u, v, D):
    o = []
    for a, e in Z: k = [(i, int(np.argmin(abs(H - H[i] - D)))) for i in np.flatnonzero((H >= a) & (H + D <= e))]; o.append(np.mean([(u[..., j] - u[..., i]) ** 2 + (v[..., j] - v[..., i]) ** 2 for i, j in k], 0) if k else np.full(u.shape[:-1], np.nan))
    return np.stack(o, -1)
def run(n, cc, t, f, sel):
    x = np.load(R + f + ".npz"); u, v = (x[q][sel].astype(np.float32) for q in "uv"); tu, tv = (t[q][sel].astype(float) for q in "uv"); st = cc.station.to_numpy()[sel]; la = abs(cc.lat.to_numpy()[sel]); print("==", n)
    for D in (500, 1000, 2000):
        print(f" step {D} m; heights km 1.5-5, 5-9, 9-12, 12-15, 15-18"); T, M = d2(tu, tv, D), d2(u, v, D).mean(1)
        for l0, l1 in L:
            s = (la >= l0) & (la < l1); us = np.unique(st[s]); g = np.random.default_rng(0).integers(0, len(us), (1000, len(us))); r = []
            for q in range(len(Z)):
                ok = s & np.isfinite(T[:, q]) & np.isfinite(M[:, q]); A, B = (np.array([w[ok & (st == a), q].sum() for a in us]) for w in (M, T)); h = A[g].sum(1) / np.maximum(B[g].sum(1), 1e-9); r.append(f"{A.sum() / B.sum():.2f} [{np.quantile(h, .025):.2f},{np.quantile(h, .975):.2f}]" if B.sum() > 0 else "-")
            print(f"  {l0:2d}-{l1:2d} deg, {len(us):2d} st, {s.sum():3d} cases  " + "  ".join(r), flush=True)
run("2019-21 members, before the late steps", b, yb, "b5_lr4nf4k_msw3a", np.ones(len(b), bool))
for s in "abc": run(f"DEV recipe seed {s}", c, y, f"lr4nf4k_msw3{s}_lqm70s50_sshigh_uv_a16blrocap", dev)
