"""How many random members is the l2 choice of n worth, and are its ranges honest? Same choice as l2 (three groups). For each quantity: loss against the pool of the chosen n, and of random 30, 40, 50, 60, 70, 80 members (one draw each, all cases);
the worth is read off by interpolation. Ranges: how often the balloon lies outside the lowest-highest of the n members, chosen / random / honest 2 / (n + 1), over all heights. Description only, no gate."""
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
GR = (("val", ["u v T at each height"], 1), ("step", ["1 km wind steps", "1 km T steps"], 1), ("ext", ["largest 1 km shear", "top wind", "strongest T rise, fall"], .3)); M = [30, 40, 50, 60, 70, 80]
for n in ns:
    Z = {k: np.zeros((N, 1 + 1 + len(M))) for k in K}; O = {k: np.zeros((N, 2)) for k in K}
    for i in range(N):
        f = feats(X[i]); t = feats(Y[i]); D = 0
        for _, ks, wt in GR: z = np.concatenate([f[k] / (f[k].std(0) + 1e-9) for k in ks], 1); D = D + wt * pw(z, z)
        A = [choose(D, n)] + [rng.choice(100, m, False) for m in [n] + M]
        for k in K:
            sd = f[k].std(0) + 1e-9; Z[k][i] = [np.mean(loss(f[k][j], f[k]) / sd) for j in A]; O[k][i] = [np.mean((t[k] < f[k][j].min(0)) | (t[k] > f[k][j].max(0))) for j in A[:2]]
    print(f"== n = {n}, seed {pool}, {time.time() - t0:.0f} s; honest outside share {2 / (n + 1):.3f}")
    for k in K:
        z = Z[k].mean(0); print(f"  {k:24s} worth {np.interp(-z[0], -z[1:], [n] + M):4.0f} random members | outside: chosen {O[k][:, 0].mean():.3f} random {O[k][:, 1].mean():.3f}", flush=True)
