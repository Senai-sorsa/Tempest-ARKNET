"""Few flights, many flights' worth: choose n of the recipe's members so that the few stand in for all of them. The expected CRPS loss of a subset S against the pool P on one quantity is the squared
distance of their distribution functions, = 2 E|S-P| - E|S-S| - E|P-P| (halved), so the sum over many quantities is minimised directly by swapping members (real profiles, equal weight, nothing altered).
Chosen on: u, v, T at 44 heights, each scaled by the pool's spread. Held back from the choice: speed, 1 km wind and T steps, largest shear, top wind, landing after a descent from 5 and 18 km, density at 2-15 km (surface pressure left out: T part only).
Arms: random n; best n of 100 (same seed); best n of 300 (seeds a+b+c). Rule, set before the first run (dev 2022-23, n = 20): worth a row if the choice takes away at least half of the loss that random 20 members have
against all 100 on u, v, T and at least 30 % on the held-back quantities together, no held-back quantity worse than random with station range above 0, and the balloons agree (CRPS better than random, range below 0)."""
import sys, time; sys.path[:0] = [".", "scripts/global"]
import numpy as np, rebuild_bench as RB, earthgram_global as EG
t0 = time.time(); ns = [int(k) for k in sys.argv[1].split(",")]; H = np.asarray(EG.heights(), float); V = ("u", "v", "T"); rng = np.random.default_rng(0)
c, y, _, _ = RB.load(); P = [dict(np.load(f"data/kit/rebuild/lr4nf4k_msw3{r}_lqm70s50_sshigh_uv_a16blrocap.npz")) for r in "abc"]; assert all(list(p["case"]) == c.case.tolist() for p in P)
sel = c.year.isin([2022, 2023]).to_numpy() & np.all([np.isfinite(y[v]).all(1) for v in V], 0) & np.all([np.isfinite(p[v]).all((1, 2)) for p in P for v in V], 0)
X = np.concatenate([np.stack([p[v][sel] for v in V], 2) for p in P], 1).astype(float); Y = np.stack([y[v][sel] for v in V], 1).astype(float)[:, None]; st = c.station.to_numpy()[sel]; us = np.unique(st); N = len(X)
kk = [int(np.argmin(abs(H - h))) for h in np.arange(1000, 18001, 1000)]; dz = np.gradient(H); w = 8 * np.exp(H / 14400)
def feats(z):   # (m, 3, 44) -> dict of (m, d)
    d = z[:, :, kk[1:]] - z[:, :, kk[:-1]]; s = np.hypot(d[:, 0], d[:, 1]); sp = np.hypot(z[:, 0], z[:, 1]); T = z[:, 2]; k5 = H <= 5000
    iT = np.cumsum(9.80665 / 287.05 * dz / (T + (273.15 if T.mean() < 100 else 0)), 1); ln = -iT - np.log(T + (273.15 if T.mean() < 100 else 0)); q = [int(np.argmin(abs(H - h))) for h in (2000, 5000, 10000, 15000)]
    return {"u v T at each height": z.reshape(len(z), -1), "wind speed": sp, "1 km wind steps": np.concatenate([d[:, 0], d[:, 1]], 1), "1 km T steps": d[:, 2], "largest 1 km shear": s.max(1)[:, None], "top wind": sp.max(1)[:, None],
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
    R = {a: {k: np.zeros((N, 2)) for k in K} for a in ("random", "best of 100", "best of 300", "all 100")}; out = {a: np.zeros(N) for a in R}
    for i in range(N):
        x = X[i]; sd = x.std(0); z = (x / sd).reshape(300, -1); S = {"random": [rng.choice(100, n, False) for _ in range(4)], "best of 100": [choose(pw(z[:100], z[:100]), n)], "all 100": [np.arange(100)]}
        S["best of 300"] = [choose(pw(z, z), n)]; f = feats(x); t = feats(Y[i])
        for k in K:
            s = f[k][:100].std(0) + 1e-9
            for a in S:
                ref = f[k] if a == "best of 300" else f[k][:100]
                R[a][k][i] = np.mean([(np.mean(loss(f[k][j], ref) / s), np.mean(crps(f[k][j], t[k]) / s)) for j in S[a]], 0)
    print(f"== n = {n}, {N} cases, {len(us)} stations, {time.time() - t0:.0f} s\n   share of random's loss against the pool taken away | CRPS on balloons against random n, % | all 100 against random n")
    for k in K: print(f"  {k:22s} " + " ".join(f"{a}: {100 - 100 * R[a][k][:, 0].sum() / R['random'][k][:, 0].sum():5.0f} % | {boot(R[a][k][:, 1], R['random'][k][:, 1])}   " for a in ("best of 100", "best of 300")) + f"| {boot(R['all 100'][k][:, 1], R['random'][k][:, 1])}", flush=True)
