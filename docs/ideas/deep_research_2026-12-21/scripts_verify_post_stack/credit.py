"""Wind mean swaps (recipe 3-seed swap; dr.10 6-net base mix): how much of the raw-CRPS gain is reduced sampling noise of the member mean?
Members X = D + mean, D = deviations of seed 100 (fixed). A) scored: raw CRPS as the gate. B) clean: minus the analytic credit
100 (Var n_old - Var n_new) / (2 Var member), noise from split halves (same member index in every net, so shared random numbers count).
C) extrap, no Gaussian formula: means from disjoint groups of 20, 25, 33, 50, 100 members, relative gain fitted linearly in 1/M', value at 1/M' = 0.
Controls with equal net count: 3 mixed-base nets vs 3 nets of the 8k base; +3 nets of the SAME base (lr4nf, fewer steps); 16k alone.
b5 = 2019-21 (inside the nets' training years). CPU, prints only. Usage: credit.py dev|b5"""
import sys, itertools, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import rebuild_exp as RE, earthgram_global as EG
B = "data/kit/rebuild/"; dev = sys.argv[1] == "dev"; pre = "" if dev else "b5_"
c = pd.read_csv(B + sys.argv[1] + "_cases.csv"); k = c.year.isin([2022, 2023] if dev else [2019, 2020, 2021]).to_numpy(); st = c.station.to_numpy()[k]
us, gi = np.unique(st, return_inverse=True); R = np.random.default_rng(3).integers(0, len(us), (2000, len(us)))
def get(n, v):
    with np.load(B + pre + n + ".npz") as z:
        assert list(z["case"]) == c.case.astype(str).tolist(), n
        return z[v][k].astype(np.float32)
A8 = [f"gxs_lr4nf4k_s{s}" for s in (100, 200, 300)]; A16 = [f"gxs_lr4nf4kb16_s{s}" for s in (100, 200, 300)]; L = [f"gxs_lr4nf_s{s}" for s in (100, 200, 300)]
ARM = {"1->3 swap 8k": (A8[:1], A8), "dr10 6 vs 3": (A8, A8 + A16), "16k only 3v3": (A8, A16), "same base 6v3": (A8, A8 + L), "lr4nf only 3v3": (A8, L)}
for a, b in itertools.product(range(3), range(2)):   # 6 mixed trios: each fine-tune seed once, one or two nets from the 16k base
    ARM[f"mix trio {a}{b}"] = (A8, [(A8, A16)[(i == a) ^ b][i] for i in range(3)])
def boot(d, b):     # paired relative change of the case means, station blocks, %
    ok = np.isfinite(d) & np.isfinite(b); s = lambda q: np.bincount(gi[ok], q[ok], len(us)); D, Q = s(d), s(b); z = 100 * D[R].sum(1) / Q[R].sum(1)
    return 100 * D.sum() / Q.sum(), *np.percentile(z, [2.5, 97.5])
MS = (20, 25, 33, 50, 100)
for v in "uv":
    with np.load(B + sys.argv[1] + "_truth.npz") as z: y = z[v][k].astype(np.float32)
    mean, half, D = {}, {}, None
    for n in A8 + A16 + L:
        x = get(n, v)
        if D is None: D = x - x.mean(1, keepdims=True); var = x.var(1, ddof=1)
        mean[n] = {m: np.stack([x[:, i * m:(i + 1) * m].mean(1) for i in range(100 // m)]) for m in MS}; half[n] = (mean[n][50][0] - mean[n][50][1]) / 2; x = None
    memo = {}
    def sc(nets, m):
        if (tuple(nets), m) not in memo:
            memo[tuple(nets), m] = np.mean([EG.crps(D + q[:, None], y) for q in np.mean([mean[n][m] for n in nets], 0)], 0)
        return memo[tuple(nets), m]
    hv = lambda nets: np.mean([half[n] for n in nets], 0) ** 2      # noise variance of the 100-member mean
    for nm, (old, new) in ARM.items():
        ms = MS if "trio" not in nm else (100,)
        for bn, j in RE.BAND.items():
            f = np.isfinite(y[:, j]); r = [boot(np.nanmean((sc(new, m) - sc(old, m))[:, j], 1), np.nanmean(sc(old, m)[:, j], 1)) for m in ms]
            cr = 100 * ((hv(old) - hv(new))[:, j][f].mean()) / (2 * var[:, j][f].mean()); g, lo, hi = r[-1]
            t = f"{pre}{v} {bn:9s} {nm:15s} scored {g:+.2f} [{lo:+.2f},{hi:+.2f}] credit {cr:.2f} clean {g+cr:+.2f} [{lo+cr:+.2f},{hi+cr:+.2f}]"
            if len(ms) > 1: p = np.polyfit(1 / np.array(ms), [q[0] for q in r], 1); t += f" | extrap {p[1]:+.2f}, by M' " + " ".join(f"{q[0]:+.2f}" for q in r)
            print(t, flush=True)
