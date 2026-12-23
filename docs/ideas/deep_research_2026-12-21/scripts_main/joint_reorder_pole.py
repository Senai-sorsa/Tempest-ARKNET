"""joint_reorder.py with v replaced by the poleward wind before fitting (dr.09 mixed both hemispheres). Variant of seesaw_reorder.py: T-only map vs one joint 12-band u/v/T map (both re-order only), plus joint scores.
CPU, prints only. Zone T band map (vertical_generator.md idea B) used only to RE-ORDER members per level (marginals unchanged),
fitted on b5 2019-21 of the un-mapped 3-seed pool with the scored stations left out (4 folds), scored on DEV 2022-23 of the full stack,
with and without the 50/50 base blend above 11 km. Usage: python joint_reorder_pole.py a|b|c"""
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
for d_, c_ in ((yf, cf), (xf, cf), (Y, cd), (X, cd), (base, cd)):   # v poleward in both hemispheres: the v-T link flips sign with latitude
    g = np.where(c_["lat"] < 0, -1., 1.); d_["v"] = np.sort(d_["v"] * g[:, None, None], 1) if d_ is base else d_["v"] * g.reshape(-1, *[1] * (d_["v"].ndim - 1))
G = np.stack([j / j.sum() for j in RE.BAND.values()], 1).astype(float)
std = lambda x: ((x - x.mean(1, keepdims=True)) / x.std(1, ddof=1, keepdims=True))
root = lambda S, p: (lambda v, Q: (Q * np.clip(v, 1e-8, None) ** p) @ Q.T)(*np.linalg.eigh(S))
zone = lambda c: np.digitize(c["lat"].abs(), [30, 50])
us = np.unique(np.r_[cf.station, cd.station]); fo = dict(zip(us, np.random.default_rng(0).permutation(len(us)) % 4))
ff, fd = cf.station.map(fo).to_numpy(), cd.station.map(fo).to_numpy()
def reorder(x, vs):
    ef = np.concatenate([std(xf[v]) for v in vs], -1); e = np.concatenate([std(x[v]) for v in vs], -1); d = np.zeros_like(e)
    rf = np.concatenate([(yf[v] - xf[v].mean(1)) / xf[v].std(1, ddof=1) for v in vs], -1); ok = np.isfinite(rf).all(1)
    g_ = np.kron(np.eye(len(vs)), G); n = g_.shape[1]
    for z in range(3):
        for f in range(4):
            tr, te = (zone(cf) == z) & (ff != f), (zone(cd) == z) & (fd == f)
            if not te.any(): continue
            g = (ef[tr] @ g_).reshape(-1, n); S0 = np.cov(g.T); s = np.sqrt(np.diag(S0)); C1 = np.corrcoef((rf[tr & ok] @ g_).T)
            S1 = C1 * s * s[:, None]; h, hi = root(S0, .5), root(S0, -.5); A = hi @ root(h @ S1 @ h, .5) @ hi
            d[te] = (e[te] @ g_) @ (A - np.eye(n)) @ np.linalg.solve(S0, g.T @ ef[tr].reshape(-1, ef.shape[-1]) / len(g))
    e = np.split(e + d, len(vs), -1); return {**x, **{v: np.take_along_axis(np.sort(x[v], 1), q.argsort(1).argsort(1), 1) for v, q in zip(vs, e)}}
W = np.clip((H - 11000) / 3000, 0, 1)
blend = {v: X[v] + .5 * W * (np.take_along_axis(base[v], X[v].argsort(1).argsort(1), 1) - X[v]) for v in RE.V}
arms = {"T map": reorder(blend, "T"), "uv map": reorder(blend, "uv"), "uvT map": reorder(blend, "uvT")}; X = blend   # all against the blend
assert np.allclose(np.sort(arms["uvT map"]["T"], 1), np.sort(X["T"], 1))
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
    sd = np.concatenate([np.nanstd(Y[v], 0) for v in RE.V]); t = np.concatenate([x[v] for v in RE.V], -1) / sd; q = np.concatenate([Y[v] for v in RE.V], -1) / sd
    good = np.isfinite(q).all(1); q0 = np.where(np.isfinite(q), q, 0.)
    nm = lambda a: np.sqrt((a * a).sum(-1)); M = t.shape[1]
    e = np.array([nm(t[i] - q0[i]).mean() - .5 * nm(t[i][:, None] - t[i][None]).sum() / M ** 2 for i in range(len(t))]); o["energy uvT"] = np.where(good, e, np.nan)
    lay_ = lambda t, lo, up: t[..., (H >= lo) & (H <= up)].mean(-1)
    for nm_, (l1, u1), (l2, u2) in (("v1-3 T0-1", (1000, 3000), (0, 1000)), ("v1-3 T1-3", (1000, 3000), (1000, 3000)), ("v5-9 T5-9", (5000, 9000), (5000, 9000)), ("v5-9 T12-18", (5000, 9000), (12500, 17000))):
        p = np.stack([lay_(x["v"], l1, u1), lay_(x["T"], l2, u2)], -1); q2 = np.stack([lay_(Y["v"], l1, u1), lay_(Y["T"], l2, u2)], -1); sc = np.nanstd(q2, 0); p, q2 = p / sc, q2 / sc
        o["energy " + nm_] = nm(p - q2[:, None]).mean(1) - .5 * np.array([nm(a_[:, None] - a_[None]).mean() for a_ in p])
        dv, dT = p[..., 0] - p[..., 0].mean(1, keepdims=True), p[..., 1] - p[..., 1].mean(1, keepdims=True); ev, eT = q2[:, 0] - p[..., 0].mean(1), q2[:, 1] - p[..., 1].mean(1); g2 = np.isfinite(ev + eT)
        print("  corr", nm_, "members %+.2f obs %+.2f" % (np.corrcoef(dv.ravel(), dT.ravel())[0, 1], np.corrcoef(ev[g2], eT[g2])[0, 1]), flush=True)
    Gz = {k: j / j.sum() for k, j in RE.BAND.items()}
    for v in RE.V:
        for k, w in Gz.items(): o[f"band-mean {v} {k}"] = crps(x[v] @ w, Y[v] @ w)
        w = (H >= 0) / len(H); o[f"column-mean {v}"] = crps(x[v] @ w, Y[v] @ w)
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
