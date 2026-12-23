"""Which recipe step takes the tropical wind shear at 12-15 km away? Mean squared 0.5 / 1 / 2 km wind step members / balloons, |lat| < 23 and 23-35 deg, per recipe step file on the same DEV cases; and the balloons' own value 2019-21 against 2022-23 (is it the years?). Look only."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, rebuild_bench as RB, earthgram_global as EG
H = np.asarray(EG.heights(), float); R = "data/kit/rebuild/"; c, y, _, _ = RB.load(); dev = c.year.isin([2022, 2023]).to_numpy(); b = pd.read_csv(R + "b5_cases.csv"); yb = np.load(R + "b5_truth.npz"); Z = [(9000, 12000), (12000, 15000), (15000, 18001)]
def d2(u, v, D, a, e): return np.mean([(u[..., int(np.argmin(abs(H - H[i] - D)))] - u[..., i]) ** 2 + (v[..., int(np.argmin(abs(H - H[i] - D)))] - v[..., i]) ** 2 for i in np.flatnonzero((H >= a) & (H + D <= e))], 0)
for l0, l1 in ((0, 23), (23, 35)):
    print(f"== {l0}-{l1} deg; columns: heights 9-12, 12-15, 15-18 km, each with steps 500 / 1000 / 2000 m"); A = {}
    for n, cc, t, s in (("2019-21", b, yb, np.ones(len(b), bool)), ("2022-23", c, y, dev)):
        s = s & (abs(cc.lat.to_numpy()) >= l0) & (abs(cc.lat.to_numpy()) < l1); A[n] = (s, np.stack([d2(t["u"][s].astype(float), t["v"][s].astype(float), D, *z) for z in Z for D in (500, 1000, 2000)], -1)); print(f"  balloons {n} mean squared step", np.nanmean(A[n][1], 0).round(2), "cases", s.sum())
    for f, n in [("b5_lr4nf4k_msw3a", "2019-21")] + [("lr4nf4k_msw3a" + x, "2022-23") for x in ("", "_lqm70s50", "_lqm70s50_sshigh_uv", "_lqm70s50_sshigh_uv_a16bl", "_lqm70s50_sshigh_uv_a16blro", "_lqm70s50_sshigh_uv_a16blrocap", "_lqm70s50_sshigh_uv_a16blrocapsnap")] + [("dev_model", "2022-23")]:
        if not os.path.exists(R + f + ".npz"): print("  missing", f); continue
        s, T = A[n]; x = np.load(R + f + ".npz"); u, v = (x[q][s].astype(np.float32) for q in "uv"); M = np.stack([d2(u, v, D, *z).mean(1) for z in Z for D in (500, 1000, 2000)], -1); ok = np.isfinite(T) & np.isfinite(M); print(f"  {f:52s}", " ".join(f"{q:5.2f}" for q in np.where(ok, M, 0).sum(0) / np.where(ok, T, 0).sum(0)), "| sd of u at 13 km %.2f, at 16 km %.2f" % tuple(np.nanmean(u.std(1), 0)[[int(np.argmin(abs(H - h))) for h in (13000, 16000)]]), flush=True)
