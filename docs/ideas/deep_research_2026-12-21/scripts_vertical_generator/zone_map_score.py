"""Vertical-generator check (CPU, 2019-21 B5 bench, prints only): the per-|lat|-zone T band map of matheron_splice.py (B), fitted on other years AND
other stations (4 station folds), scored on the standard bench cells and on hydrostatic pressure / density. shrink = fraction of the map applied.
Usage: python zone_map_score.py <arm>"""
import sys
import numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import rebuild_exp as RE
B = "data/kit/rebuild/"; H = np.asarray(RE.H, float); rng = np.random.default_rng(0)
c = pd.read_csv(B + "b5_cases.csv"); assert c.year.between(2019, 2021).all()
zt, zm = np.load(B + "b5_truth.npz"), np.load(B + f"b5_{sys.argv[1]}.npz"); assert list(zt["case"]) == c.case.tolist() == list(zm["case"])
yr, zone = c.year.to_numpy(), np.digitize(c["lat"].abs(), [30, 50]); us, gi = np.unique(c.station, return_inverse=True); fold = rng.permutation(len(us))[gi] % 4
x, y = zm["T"].astype(float), zt["T"].astype(float); mu, sd = x.mean(1, keepdims=True), x.std(1, ddof=1, keepdims=True); e, r = (x - mu) / sd, (y - mu[:, 0]) / sd[:, 0]
ok = np.isfinite(r).all(1); G = np.stack([j / j.sum() for j in RE.BAND.values()], 1).astype(float)
root = lambda S, p: (lambda v, Q: (Q * np.clip(v, 1e-8, None) ** p) @ Q.T)(*np.linalg.eigh(S))
d_ = np.zeros_like(x); nfit = []
for z in range(3):
    for q in np.unique(yr):
        for f in range(4):
            te = (zone == z) & (yr == q) & (fold == f); tr = (zone == z) & (yr != q) & (fold != f)
            if not te.any(): continue
            nfit.append((tr & ok).sum()); g = (e[tr] @ G).reshape(-1, 4); S0 = np.cov(g.T); d = np.sqrt(np.diag(S0)); S1 = np.corrcoef((r[tr & ok] @ G).T) * d * d[:, None]
            h, hi = root(S0, .5), root(S0, -.5); A = hi @ root(h @ S1 @ h, .5) @ hi; d_[te] = (e[te] @ G) @ (A - np.eye(4)) @ np.linalg.solve(S0, g.T @ e[tr].reshape(-1, len(H)) / len(g))
print(sys.argv[1], "smallest fit sample", min(nfit), "cases")
arms = {f"shrink {k}": mu + sd * (lambda n: n / n.std(1, ddof=1, keepdims=True))(e + k * d_) for k in (.5, 1.0)}
# no post-map renorm needed for the null: base is x itself
V = RE.V; uv = {v: zm[v] for v in V if v != "T"}; Y = {v: zt[v] for v in V}
crps = lambda t, o: np.abs(t - o[:, None]).mean(1) - (np.sort(t, 1) * (2 * np.arange(1, t.shape[1] + 1) - t.shape[1] - 1)).sum(1) / (t.shape[1] * (t.shape[1] - 1))
lay = lambda t, z0, z1: np.exp(-9.80665 / 287.05 * np.trapezoid(1 / t[..., (H >= z0) & (H <= z1)], H[(H >= z0) & (H <= z1)], axis=-1))
F = {"p18/p1": lambda t: lay(t, 1000, 18000), "p16/p1": lambda t: lay(t, 1000, 16000), "p14/p1": lambda t: lay(t, 1000, 14000), "rho18/p1": lambda t: lay(t, 1000, 18000) / t[..., -1], "rho14/p1": lambda t: lay(t, 1000, 14000) / t[..., H == 14000][..., 0]}
def score(t):
    o, X = {}, {**uv, "T": t.astype(np.float32)}
    for s in range(0, len(t), 128):
        for k, q in RE.scores(X, Y, np.arange(s, min(len(t), s + 128))).items():
            if "T" in k: o.setdefault(k, []).append(q)
    o = {k: np.concatenate(q) for k, q in o.items()}
    for k, f in F.items(): o[k] = crps(f(t), f(y))
    return o
base, res = score(x), {k: score(a) for k, a in arms.items()}
W = np.stack([np.bincount(rng.integers(0, len(us), len(us)), minlength=len(us)) for _ in range(1000)])[:, gi].astype(float)
ch = lambda a, b, q: (lambda t: "%+.2f [%+.2f,%+.2f]" % (t(np.ones(len(a))), *np.percentile(t(W), [2.5, 97.5])))(lambda w: 100 * ((w[..., q] @ a[q]) / (w[..., q] @ b[q]) - 1))
for m, b in base.items(): print(f"{m:18s}", *(f"{ch(res[k][m], b, np.isfinite(b) & np.isfinite(res[k][m])):>26s}" for k in arms))
for z, nm in enumerate(("<30", "30-50", ">50")):
    a, o = F["p18/p1"](x), F["p18/p1"](y); q = np.isfinite(o) & (zone == z); rs = lambda a: np.sqrt(((a.mean(1) - o)[q] ** 2).mean() / a.var(1, ddof=1)[q].mean())
    print("p18/p1 |lat|", nm, "n", q.sum(), "rmse/spread %.2f -> %.2f" % (rs(a), rs(F["p18/p1"](arms["shrink 1.0"]))), ch(res["shrink 1.0"]["p18/p1"], base["p18/p1"], q))
