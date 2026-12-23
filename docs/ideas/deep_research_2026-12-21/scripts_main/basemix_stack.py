"""Variant of seesaw_reorder.py: wind means averaged over the 8k- and 16k-step bases (6 nets), alone and on top of blend + re-order;
adds the speed tail (threshold = per-height q90 of 2019-21 truth) and p18/p1 by latitude zone and season.
CPU, prints only. Zone T band map (vertical_generator.md idea B) used only to RE-ORDER members per level (marginals unchanged),
fitted on b5 2019-21 of the un-mapped 3-seed pool with the scored stations left out (4 folds), scored on DEV 2022-23 of the full stack,
with and without the 50/50 base blend above 11 km. Usage: python basemix_stack.py a|b|c"""
import sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import rebuild_exp as RE
B = "data/kit/rebuild/"; H = np.asarray(RE.H, float); r_ = sys.argv[1]
def load(cases, truth, bench, last):
    c = pd.read_csv(B + cases); k = (c.year <= last).to_numpy(); t, m = np.load(B + truth), np.load(B + bench)
    assert list(t["case"]) == c.case.astype(str).tolist() == list(m["case"])
    return c[k].reset_index(drop=True), {v: t[v][k].astype(float) for v in RE.V}, {v: m[v][k].astype(float) for v in RE.V}
cf, yf, xf = load("b5_cases.csv", "b5_truth.npz", f"b5_lr4nf4k_msw3{r_}.npz", 2021)
cd, Y, X = load("dev_cases.csv", "dev_truth.npz", f"lr4nf4k_msw3{r_}_lqm70s50_sshigh_uv.npz", 2023)
base = {v: np.sort(np.load(B + "i5e_base.npz")[v][(pd.read_csv(B + "dev_cases.csv").year <= 2023).to_numpy()].astype(float), 1) for v in RE.V}
G = np.stack([j / j.sum() for j in RE.BAND.values()], 1).astype(float)
std = lambda x: ((x - x.mean(1, keepdims=True)) / x.std(1, ddof=1, keepdims=True))
root = lambda S, p: (lambda v, Q: (Q * np.clip(v, 1e-8, None) ** p) @ Q.T)(*np.linalg.eigh(S))
zone = lambda c: np.digitize(c["lat"].abs(), [30, 50])
us = np.unique(np.r_[cf.station, cd.station]); fo = dict(zip(us, np.random.default_rng(0).permutation(len(us)) % 4))
ff, fd = cf.station.map(fo).to_numpy(), cd.station.map(fo).to_numpy()
ef = std(xf["T"]); rf = (yf["T"] - xf["T"].mean(1)) / xf["T"].std(1, ddof=1); ok = np.isfinite(rf).all(1)
def reorder(x):
    e = std(x); d = np.zeros_like(x)
    for z in range(3):
        for f in range(4):
            tr, te = (zone(cf) == z) & (ff != f), (zone(cd) == z) & (fd == f)
            if not te.any(): continue
            g = (ef[tr] @ G).reshape(-1, 4); S0 = np.cov(g.T); s = np.sqrt(np.diag(S0)); S1 = np.corrcoef((rf[tr & ok] @ G).T) * s * s[:, None]
            h, hi = root(S0, .5), root(S0, -.5); A = hi @ root(h @ S1 @ h, .5) @ hi
            d[te] = (e[te] @ G) @ (A - np.eye(4)) @ np.linalg.solve(S0, g.T @ ef[tr].reshape(-1, len(H)) / len(g))
    return np.take_along_axis(np.sort(x, 1), (e + d).argsort(1).argsort(1), 1)
W = np.clip((H - 11000) / 3000, 0, 1)
blend = {v: X[v] + .5 * W * (np.take_along_axis(base[v], X[v].argsort(1).argsort(1), 1) - X[v]) for v in RE.V}
kd = (pd.read_csv(B + "dev_cases.csv").year <= 2023).to_numpy(); import os
kc = pd.read_csv(B + "dev_cases.csv").case.astype(str).tolist()
def mu(n, v):
    q = np.load(B + n + ".npz"); assert list(q["case"]) == kc, n
    return q[v][kd].astype(float).mean(1)
sh = {v: np.mean([mu(f"gxs_lr4nf4kb16_s{q}", v) - mu(f"gxs_lr4nf4k_s{q}", v) for q in (100, 200, 300)], 0) / 2 for v in "uv"}
mix = lambda x: {**x, **{v: x[v] + sh[v][:, None] for v in "uv"}}
br = {**blend, "T": reorder(blend["T"])}
arms = {"wind base mix": mix(X), "blend+reorder": br, "all three": mix(br)}
thr = np.nanquantile(np.hypot(yf["u"], yf["v"]), .9, axis=0)
crps = lambda t, o: np.abs(t - o[:, None]).mean(1) - (np.sort(t, 1) * (2 * np.arange(1, t.shape[1] + 1) - t.shape[1] - 1)).sum(1) / t.shape[1] ** 2
def lay(t, z1):
    j = (H >= 1000) & (H <= z1); return np.exp(-9.80665 / 287.05 * np.trapezoid(1 / t[..., j], H[j], axis=-1))
F = {"p18/p1": lambda t: lay(t, 18000), "p12/p1": lambda t: lay(t, 12000), "rho18/p1": lambda t: lay(t, 18000) / t[..., -1], "rho12/p1": lambda t: lay(t, 12000) / t[..., H == 12000][..., 0]}
def score(x):
    o = {}; x32 = {v: x[v].astype(np.float32) for v in RE.V}
    for s in range(0, len(cd), 128):
        for k, q in RE.scores(x32, Y, np.arange(s, min(len(cd), s + 128))).items(): o.setdefault(k, []).append(q)
    o = {k: np.concatenate(q) for k, q in o.items()}
    for k, f in F.items(): o[k] = crps(f(x["T"]), f(Y["T"]))
    sp, so = np.maximum(np.hypot(x["u"], x["v"]), thr), np.maximum(np.hypot(Y["u"], Y["v"]), thr); q = np.stack([crps(sp[..., i], so[:, i]) for i in range(len(H))], 1)
    for k, j in RE.BAND.items(): o[f"tw spd {k}"] = np.nanmean(q[:, j > 0], 1)
    zz, ss = zone(cd), pd.to_datetime(cd["time_utc"], utc=True).dt.month.to_numpy() % 12 // 3
    for i, k in enumerate(["0-30", "30-50", ">50"]): o["p18/p1 lat " + k] = np.where(zz == i, o["p18/p1"], np.nan)
    for i, k in enumerate(["DJF", "MAM", "JJA", "SON"]): o["p18/p1 " + k] = np.where(ss == i, o["p18/p1"], np.nan)
    return o
b0 = score(X); res = {k: score(a) for k, a in arms.items()}
st, gi = np.unique(cd.station, return_inverse=True); R = np.random.default_rng(0).integers(0, len(st), (2000, len(st)))
def ch(a, b):
    m = np.isfinite(a) & np.isfinite(b); A, C = (np.bincount(gi[m], q[m], len(st)) for q in (a, b)); z = 100 * (A[R].sum(1) / C[R].sum(1) - 1)
    return "%+.2f [%+.2f,%+.2f]" % (100 * (A.sum() / C.sum() - 1), *np.percentile(z, [2.5, 97.5]))
print(r_, "n", len(cd), "fit", len(cf), " " * 6, *(f"{k:>22s}" for k in arms))
for k, b in b0.items(): print(f"{k:20s}", *(f"{ch(res[k2][k], b):>22s}" for k2 in arms), flush=True)
lo, hi_ = (H >= 5000) & (H <= 10000), (H >= 12500) & (H <= 17000)
for nm, x in {"stack": X, **arms}.items():
    t = x["T"]; d = t - t.mean(1, keepdims=True); o = Y["T"] - t.mean(1); q = np.isfinite(o[:, lo | hi_]).all(1); pf = F["p18/p1"]
    po, pm = pf(Y["T"]), pf(t); w = np.isfinite(po)
    print(f"{nm:14s} see-saw corr members {np.corrcoef(d[..., lo].mean(2).ravel(), d[..., hi_].mean(2).ravel())[0,1]:+.2f} obs {np.corrcoef(o[q][:, lo].mean(1), o[q][:, hi_].mean(1))[0,1]:+.2f}; p18 rmse/spread {np.sqrt(((pm.mean(1)-po)[w]**2).mean()/pm.var(1,ddof=1)[w].mean()):.2f}")
