"""Second form of l1: the choice also looks at what l1 left badly served. Chosen on three groups, each the mean over its quantities (scaled by the pool's spread): values (u, v, T at 44 heights, weight 1), 1 km steps of u, v, T (weight 1),
flight extremes (largest 1 km shear, top wind, strongest T rise and fall; weight .3). Held back: speed, 2 km steps, largest 500 m shear 0-5 km, wind load index, landing 5 / 18 km, density. Pool = the 100 members of recipe seed a, b or c.
Arms: random n, l1 (values only), l2 (three groups), l2q (l2, then at each height the n values are moved to the pool's n mid-quantiles, order kept: profiles altered).
Rule, set before the first run (n = 20, three seeds): l2 is worth a row if it takes away >= 50 % of random's loss on values, >= 40 % on the mean of the held-back quantities, none of the held-back or extreme quantities worse than random on the balloons
with range above 0, and values and landing better on the balloons with ranges below 0. l2q replaces l2 only if also no quantity loses >= 5 points against l2."""
import sys, time; sys.path[:0] = [".", "scripts/global"]
import numpy as np, rebuild_bench as RB, earthgram_global as EG
t0 = time.time(); ns = [int(k) for k in sys.argv[1].split(",")]; H = np.asarray(EG.heights(), float); V = ("u", "v", "T"); rng = np.random.default_rng(0); pool = sys.argv[2]
c, y, _, _ = RB.load(); P = [dict(np.load(f"data/kit/rebuild/lr4nf4k_msw3{r}_lqm70s50_sshigh_uv_a16blrocap.npz")) for r in pool]; assert all(list(p["case"]) == c.case.tolist() for p in P)
sel = c.year.isin([2022, 2023]).to_numpy() & np.all([np.isfinite(y[v]).all(1) for v in V], 0) & np.all([np.isfinite(p[v]).all((1, 2)) for p in P for v in V], 0)
X = np.concatenate([np.stack([p[v][sel] for v in V], 2) for p in P], 1).astype(float); Y = np.stack([y[v][sel] for v in V], 1).astype(float)[:, None]; st = c.station.to_numpy()[sel]; us = np.unique(st); N = len(X)
kk = [int(np.argmin(abs(H - h))) for h in np.arange(1000, 18001, 1000)]; dz = np.gradient(H); w = 8 * np.exp(H / 14400)
def feats(z):   # (m, 3, 44) -> dict of (m, d)
    d = z[:, :, kk[1:]] - z[:, :, kk[:-1]]; e = z[:, :, kk[2:]] - z[:, :, kk[:-2]]; lo = [int(np.argmin(abs(H - h))) for h in range(500, 5001, 500)]; g = z[:, :2, lo[1:]] - z[:, :2, lo[:-1]]; s = np.hypot(d[:, 0], d[:, 1]); sp = np.hypot(z[:, 0], z[:, 1]); T = z[:, 2]; k5 = H <= 5000
    iT = np.cumsum(9.80665 / 287.05 * dz / (T + (273.15 if T.mean() < 100 else 0)), 1); ln = -iT - np.log(T + (273.15 if T.mean() < 100 else 0)); q = [int(np.argmin(abs(H - h))) for h in (2000, 5000, 10000, 15000)]
    return {"u v T at each height": z.reshape(len(z), -1), "wind speed": sp, "1 km wind steps": np.concatenate([d[:, 0], d[:, 1]], 1), "1 km T steps": d[:, 2], "largest 1 km shear": s.max(1)[:, None], "top wind": sp.max(1)[:, None], "strongest T rise, fall": np.stack([d[:, 2].max(1), d[:, 2].min(1)], 1),
            "2 km wind steps": np.concatenate([e[:, 0], e[:, 1]], 1), "2 km T steps": e[:, 2], "largest 500 m shear 0-5": np.hypot(g[:, 0], g[:, 1]).max(1)[:, None], "wind load index": (sp * H * np.exp(-H / 8000)).max(1)[:, None],
            "landing 5 km": (z[:, :2, k5] / w[k5] * dz[k5]).sum(2), "landing 18 km": (z[:, :2] / w * dz).sum(2), "density": ln[:, q]}
K = list(feats(X[0, :3])); pw = lambda a, b: abs(a[:, None] - b[None]).mean(2)
def choose(D, n, tries=3):   # D (P, P) mean scaled distance; minimise 2 mean D[S, P] - mean D[S, S]
    r = D.mean(1); best = None
    for _ in range(tries):
        S = rng.choice(len(D), n, False); g = D[:, S].sum(1)
        for it in range(200):
            # swapping i in S for j: change of 2 r.sum / n - DSS / n^2
            ch = 2 / n * (r[None] - r[S][:, None]) - (2 * (g[None] - D[S]) - 2 * g[S][:, None]) / n ** 2; ch[:, S] = 9; i, j = np.unravel_index(ch.argmin(), ch.shape)
            if ch[i, j] > -1e-9: break
            g += D[:, j] - D[:, S[i]]; S[i] = j
        f = 2 * r[S].mean() - D[np.ix_(S, S)].mean()
        if best is None or f < best[0]: best = (f, S.copy())
    return best[1]
crps = lambda e, t: abs(e - t).mean(0) - abs(e[:, None] - e[None]).mean((0, 1)) / 2
def loss(a, b): return (abs(a[:, None] - b[None]).mean((0, 1)) - abs(a[:, None] - a[None]).mean((0, 1)) / 2 - abs(b[:, None] - b[None]).mean((0, 1)) / 2)
def boot(a, b):   # ratio of sums a / b - 1 in %, stations drawn again
    A = np.array([a[st == s].sum() for s in us]); B = np.array([b[st == s].sum() for s in us]); w_ = np.random.default_rng(1).multinomial(len(us), np.ones(len(us)) / len(us), 1000); q = np.percentile((w_ @ A) / (w_ @ B) * 100 - 100, [2.5, 97.5]); return f"{A.sum() / B.sum() * 100 - 100:+6.1f} [{q[0]:+.1f},{q[1]:+.1f}]"
for n in ns:
    R = {a: {k: np.zeros((N, 2)) for k in K} for a in ("random", "l1", "l2", "l2q", "all 100")}; out = {a: np.zeros(N) for a in R}
    for i in range(N):
        x = X[i]; f = feats(x); t = feats(Y[i]); D = {}
        for g, ks in (("val", ["u v T at each height"]), ("step", ["1 km wind steps", "1 km T steps"]), ("ext", ["largest 1 km shear", "top wind", "strongest T rise, fall"])):
            z = np.concatenate([f[k] / (f[k].std(0) + 1e-9) for k in ks], 1); D[g] = pw(z, z)
        A = {"random": [{k: f[k][j] for k in K} for j in (rng.choice(100, n, False) for _ in range(4))], "all 100": [f]}
        S = choose(D["val"], n); A["l1"] = [{k: f[k][S] for k in K}]; S = choose(D["val"] + D["step"] + .3 * D["ext"], n); A["l2"] = [{k: f[k][S] for k in K}]
        q = np.quantile(x, (np.arange(n) + .5) / n, axis=0); A["l2q"] = [feats(np.take_along_axis(q, x[S].argsort(0, kind="stable").argsort(0, kind="stable"), 0))]
        for k in K:
            s = f[k].std(0) + 1e-9
            for a in A: R[a][k][i] = np.mean([(np.mean(loss(e[k], f[k]) / s), np.mean(crps(e[k], t[k]) / s)) for e in A[a]], 0)
    print(f"== n = {n}, {N} cases, {len(us)} stations, {time.time() - t0:.0f} s\n   share of random's loss against the pool taken away | CRPS on balloons against random n, % | all 100 against random n")
    for k in K: print(f"  {k:22s} " + " ".join(f"{a}: {100 - 100 * R[a][k][:, 0].sum() / R['random'][k][:, 0].sum():5.0f} % | {boot(R[a][k][:, 1], R['random'][k][:, 1])}   " for a in ("l1", "l2", "l2q")) + f"| {boot(R['all 100'][k][:, 1], R['random'][k][:, 1])}", flush=True)
