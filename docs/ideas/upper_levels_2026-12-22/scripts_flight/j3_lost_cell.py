"""The lost cell of map h1 (largest 1 km wind change 12-18 km below 23 deg) with the repaired deal: score against both Earth-GRAMs, spring months and all months, DEV 2022-23, seeds a, b, c. Ratios only. Look, no fit.
Usage: <folder of the j2 output files>"""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, rebuild_bench as RB, earthgram_global as EG
H = np.asarray(EG.heights(), float); R = "data/kit/rebuild/"; c, y, _, _ = RB.load(); tm = pd.to_datetime(c.time_utc); m = np.where(c.lat < 0, (tm.dt.month + 5) % 12 + 1, tm.dt.month)
k = [(i, int(np.argmin(abs(H - H[i] - 1000)))) for i in np.flatnonzero((H >= 12000) & (H <= 17000))]
f = lambda u, v: np.stack([np.hypot(u[..., j] - u[..., i], v[..., j] - v[..., i]) for i, j in k], -1).max(-1)
def crps(x, t): x = np.sort(x, 1); M = x.shape[1]; w = 2 * np.arange(1, M + 1) - M - 1; return abs(x - t[:, None]).mean(1) - (w * x).sum(1) / (M * (M - 1))
G = {g: dict(np.load(R + n + ".npz")) for g, n in (("2016", "dev_gram"), ("2026", "dev_gram26m"))}
for r in "abc":
    q = dict(np.load(R + f"lr4nf4k_msw3{r}_lqm70s50_sshigh_uv_a16blrocap.npz")); new = {w: dict(np.load(f"{sys.argv[1]}/rdeal_{w}_{r}n.npz")) for w in ("rc6t", "low_rc6t")}
    ro = new["rc6t"]["rows"]; assert (ro == new["low_rc6t"]["rows"]).all(); T = f(y["u"][ro].astype(float), y["v"][ro].astype(float)); st = c.station.to_numpy()[ro]
    S = {"recipe": crps(f(q["u"][ro].astype(float), q["v"][ro].astype(float)), T), **{w: crps(f(n["u"].astype(float), n["v"].astype(float)), T) for w, n in new.items()}}; E = {g: crps(f(n["u"][ro].astype(float), n["v"][ro].astype(float)), T) for g, n in G.items()}
    for nm, mm in (("Mar-May", (3, 4, 5)), ("all months", range(1, 13))):
        s = (abs(c.lat.to_numpy()[ro]) < 23) & np.isin(m[ro], list(mm))
        for g in E: s = s & np.isfinite(E[g])
        us = np.unique(st[s]); b = np.random.default_rng(0).integers(0, len(us), (2000, len(us)))
        for g in E:
            o = []
            for w in S: A, B = (np.array([z[s & (st == u)].sum() for u in us]) for z in (S[w], E[g])); d = 100 * (A[b].sum(1) / B[b].sum(1) - 1); o.append(f"{w} {100 * (A.sum() / B.sum() - 1):+.1f} [{np.quantile(d, .025):+.1f},{np.quantile(d, .975):+.1f}]")
            print(f"seed {r} {nm:10s} n {s.sum():3d} stations {len(us)}  score against Earth-GRAM {g} (negative = better), %: " + "  ".join(o), flush=True)
