"""Site library: each member keeps its own weather above a join height and takes the lowest part from a REAL past balloon of the same site (same season and hour) that looked like it aloft.
Arms, chosen on the 2019-21 bench cases (past = years before 2019), then the best one scored once on DEV 2022-23 (past = years up to 2021):
 G(j,k): for each member, distance to all past balloons in u, v, T at j..4 km (divided by the member spread); one of the k nearest is drawn; below j the member becomes  x(z) + w(z) (past(z) - past(j) + x(j) - x(z)), w = 1 below j/2 and falling to 0 at j.
 P(q): plain pool, a share q of the members replaced by whole past balloons below j (tests whether the match aloft matters).
 GF: G with half the members left as they are.
Pass rule, set before the DEV run: 1 km T change 0-1 km AND T 0-1 km each at least 5 % better than the recipe with bootstrap CI below 0; no u, v, T band and no 1 km T change or 1 km shear band worse with CI above 0."""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, earthgram_global as EG
H = np.asarray(EG.heights(), float); K = "data/kit/rebuild/"; V = ("u", "v", "T"); B = [(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)]; bn = ["0-1", "1-5", "5-12", "12-18"]
k1 = np.array([int(np.argmin(abs(H - h - 1000))) for h in H]); okk = abs(H[k1] - H - 1000) < 110
def crps(x, t): x = np.sort(x, 1); N = x.shape[1]; r = (2 * np.arange(1, N + 1) - N - 1)[None, :, None]; return abs(x - t[:, None]).mean(1) - (x * r).sum(1) / (N * (N - 1))
def load(cf, tf, mf, yrs):
    c = pd.read_csv(K + cf); k = c.year.isin(yrs).to_numpy(); z = np.load(K + tf); Y = np.stack([z[v][k] for v in V], 1).astype(float); z = np.load(K + mf + ".npz"); return c[k].reset_index(drop=True), Y, np.stack([z[v][k].astype(np.float32) for v in V], 1)
def library(c, cut, L=20):
    out = [None] * len(c); tc = pd.to_datetime(c.time_utc).to_numpy()
    for s, ix in c.groupby("station").indices.items():
        z = np.load(f"data/igra_heights/{s}.npz"); t = z["time"]; y = t.astype("M8[Y]").astype(int) + 1970; k = (y <= cut) & (y > cut - L); t = t[k]; x = np.stack([z[v][k][:, :44].astype(np.float32) for v in V], 1); x[x < -9000] = np.nan; x /= 10
        g = np.isfinite(x[:, :, :18]).all((1, 2)); x, t = x[g], t[g]; doy = (t.astype("M8[D]") - t.astype("M8[Y]")).astype(int); hr = (t - t.astype("M8[D]")).astype("m8[h]").astype(int)
        for i in ix:
            d0 = pd.Timestamp(tc[i]); dd = (doy - d0.dayofyear + 1 + 182.6) % 365.25 - 182.6; dh = (hr - d0.hour + 12) % 24 - 12; j = (abs(dd) <= 30) & (abs(dh) <= 1.5)
            if j.sum() >= 60: out[i] = x[j][:, :, :18]
    return out
def apply(M, lib, j, k, share, seed=0, match=True):
    x = M.copy(); r = np.random.default_rng(seed); J = int(np.argmin(abs(H - j))); T4 = int(np.argmin(abs(H - 4000))); w = np.clip((j - H[:J + 1]) / (j / 2), 0, 1).astype(np.float32); hi = np.arange(J, T4 + 1)[::1]; hi = hi[hi < 18]
    for i, p in enumerate(lib):
        if p is None: continue
        N = M.shape[2]; who = r.permutation(N)[:int(share * N)]
        if match:
            sd = M[i][:, :, hi].std(1, keepdims=True); a = (M[i][:, who][:, :, hi] / sd).transpose(1, 0, 2).reshape(len(who), -1); b = (p[:, :, hi] / sd.transpose(1, 0, 2)).reshape(len(p), -1)
            D = (a * a).sum(1)[:, None] + (b * b).sum(1)[None] - 2 * a @ b.T; o = np.argpartition(D, k, 1)[:, :k]; q = o[np.arange(len(who)), r.integers(0, k, len(who))]; m = M[i][:, who]; lo = p[q].transpose(1, 0, 2)
            new = lo[:, :, :J + 1] - lo[:, :, J:J + 1] + m[:, :, J:J + 1]; new[:2] = lo[:2, :, :J + 1] + (m[:2, :, J:J + 1] - lo[:2, :, J:J + 1]) * (H[:J + 1] / H[J]); x[i][:, who, :J + 1] = m[:, :, :J + 1] + w * (new - m[:, :, :J + 1])
        else: q = r.integers(0, len(p), len(who)); m = M[i][:, who]; x[i][:, who, :J + 1] = m[:, :, :J + 1] + w * (p[q].transpose(1, 0, 2)[:, :, :J + 1] - m[:, :, :J + 1])
    return x
def sc(x, Y):
    g = lambda a: np.where(okk, a[..., k1] - a, np.nan); s = [crps(x[:, v], Y[:, v]) for v in range(3)] + [crps(g(x[:, 2]), g(Y[:, 2]))]
    s.append(crps(np.hypot(g(x[:, 0]), g(x[:, 1])), np.hypot(g(Y[:, 0]), g(Y[:, 1])))); return np.stack(s, 1)
def rep(name, x, Y, base, st, full):
    s = sc(x, Y); us = np.unique(st); bt = np.random.default_rng(0).integers(0, len(us), (1000, len(us))); o = []
    for v, n in enumerate(["u", "v", "T", "dT", "shear"]):
        for lo, hi, b_ in [(l, h, q) for (l, h), q in zip(B, bn)][: 4 if full else 2]:
            c = (H >= lo) & (H <= hi); p, q = s[:, v][:, c], base[:, v][:, c]; f = np.isfinite(p * q); A = np.array([np.where(f, p, 0)[st == k].sum() for k in us]); Q = np.array([np.where(f, q, 0)[st == k].sum() for k in us]); h = 100 * (A[bt].sum(1) / Q[bt].sum(1) - 1)
            o.append(f"{n} {b_} {100 * (A.sum() / Q.sum() - 1):+.1f}" + (f" [{np.quantile(h, .025):+.1f},{np.quantile(h, .975):+.1f}]" if full else ""))
    print(f"{name}: " + ("\n    " if full else "") + " | ".join(o)); sys.stdout.flush(); return s
b, Yb, Mb = load("b5_cases.csv", "b5_truth.npz", "b5_lr4nf4k_msw3a", [2019, 2020, 2021]); Lb = library(b, 2018); base = sc(Mb, Yb); st = b.station.to_numpy(); print("2019-21, choice only; cases with a library", np.mean([p is not None for p in Lb]).round(3)); best = {}
for j in (1000, 1500, 2500):
    for k in (5, 20):
        for sh in (.5, 1.): s = rep(f"G join {j} m, nearest {k}, share {sh}", apply(Mb, Lb, j, k, sh), Yb, base, st, False); c = H <= 1000; best[j, k, sh] = np.nanmean([np.nanmean(s[:, v][:, c]) / np.nanmean(base[:, v][:, c]) for v in range(5)])
for sh in (.25, .5): rep(f"P pool join 1500 m, share {sh}", apply(Mb, Lb, 1500, 0, sh, match=False), Yb, base, st, False)
J = min(best, key=best.get); print("chosen on 2019-21:", J, round(best[J], 4))
d, Yd, Md = load("dev_cases.csv", "dev_truth.npz", "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap", [2022, 2023]); Ld = library(d, 2021); based = sc(Md, Yd); std = d.station.to_numpy()
rep(f"DEV 2022-23, G {J}", apply(Md, Ld, *J), Yd, based, std, True); rep("DEV, pool .25 at 1500 m (reference only)", apply(Md, Ld, 1500, 0, .25, match=False), Yd, based, std, True)
