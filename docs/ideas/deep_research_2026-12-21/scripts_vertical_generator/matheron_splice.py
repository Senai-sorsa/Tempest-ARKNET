"""Vertical-generator toy (CPU, 2019-21 B5 bench, prints only). (A) What T correlation does each way of building the anchored target give?
The arm's own members stand in for the anchor model's draws (4 per case). (B) band_T map of band_maps.py fitted per |lat| zone (leave one year out).
Usage: python matheron_splice.py <arm>"""
import sys
import numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import rebuild_exp as RE
B = "data/kit/rebuild/"; H = np.asarray(RE.H, float); rng = np.random.default_rng(0)
c = pd.read_csv(B + "b5_cases.csv"); assert c.year.between(2019, 2021).all()
zt, zm = np.load(B + "b5_truth.npz"), np.load(B + f"b5_{sys.argv[1]}.npz")
assert list(zt["case"]) == c.case.tolist() == list(zm["case"])
yr, la = c.year.to_numpy(), c["lat"].abs().to_numpy(); zone = np.digitize(la, [30, 50])
x, y = zm["T"].astype(float), zt["T"].astype(float); mu = x.mean(1); r = y - mu; e = x - mu[:, None]; ok = np.isfinite(r).all(1)
s = int(np.searchsorted(H, 11000)); w = np.clip(1 - (H - H[s]) / 4500, 0, 1)[s:]
P = np.stack([((H >= a) & (H < b)) / ((H >= a) & (H < b)).sum() for a, b in ((1000, 5000), (5000, 11000))] + [(np.arange(len(H)) == s - 1) * 1.0], 1)   # predictors below the seam
fit = lambda a: np.linalg.solve((a @ P).T @ (a @ P) + 1e-3 * np.eye(3), (a @ P).T @ a[:, s:])
m5, up = (H >= 5000) & (H < 11000), (H >= 12000) & (H <= 18000); m1 = (H >= 1000) & (H < 5000)
out = {k: np.full((len(x), len(H) - s), np.nan) for k in ("plain", "taper (now)", "matheron")}
for z in range(3):
    for q in np.unique(yr):
        tr, te = ok & (zone == z) & (yr != q), np.flatnonzero(ok & (zone == z) & (yr == q))
        Ko, Km = fit(r[tr]), fit(e[tr].reshape(-1, len(H)))
        for i in te:
            d = e[i][rng.permutation(e.shape[1])[:4]]; a = d[0]; m = d.mean(0)
            out["plain"][i] = a[s:]; out["taper (now)"][i] = a[s:] + w * (r[i, s - 1] - a[s - 1])
            out["matheron"][i] = a[s:] - ((a - m) @ P) @ Km + ((r[i] - m) @ P) @ Ko
cor = lambda a, b: np.corrcoef(a, b)[0, 1]
u_ = up[s:]
for z, nm in ((None, "all"), (0, "|lat|<30"), (1, "30-50"), (2, ">50")):
    q = ok if z is None else ok & (zone == z)
    print(f"{nm:9s} obs    corr 1-5 {cor(r[q][:, m1].mean(1), r[q][:, up].mean(1)):+.2f}  5-11 {cor(r[q][:, m5].mean(1), r[q][:, up].mean(1)):+.2f}  sd 14/18 km {r[q][:, H == 14000].std():.2f} {r[q][:, H == 18000].std():.2f}")
    for k, a in out.items():
        print(f"{'':9s} {k:12s} {cor(r[q][:, m1].mean(1), a[q][:, u_].mean(1)):+.2f}  5-11 {cor(r[q][:, m5].mean(1), a[q][:, u_].mean(1)):+.2f}  sd {a[q][:, H[s:] == 14000].std():.2f} {a[q][:, H[s:] == 18000].std():.2f}")
# (B)
sd = x.std(1, ddof=1, keepdims=True); es, rs = e / sd, r / sd[:, 0]
G = np.stack([(j / j.sum()) for j in RE.BAND.values()], 1).astype(float); new = np.empty_like(x)
root = lambda S, p: (lambda v, Q: (Q * np.clip(v, 1e-8, None) ** p) @ Q.T)(*np.linalg.eigh(S))
for z in range(3):
    for q in np.unique(yr):
        tr, te = (zone == z) & (yr != q), (zone == z) & (yr == q)
        g = (es[tr] @ G).reshape(-1, 4); S0 = np.cov(g.T); d = np.sqrt(np.diag(S0)); S1 = np.corrcoef((rs[tr & ok] @ G).T) * d * d[:, None]
        h, hi = root(S0, .5), root(S0, -.5); A = hi @ root(h @ S1 @ h, .5) @ hi; L = np.linalg.solve(S0, g.T @ es[tr].reshape(-1, len(H)) / len(g))
        n = es[te] + (es[te] @ G) @ (A - np.eye(4)) @ L; new[te] = n / n.std(1, ddof=1, keepdims=True)
new = mu[:, None] + sd * new
RT = 9.80665 / 287.05
crps = lambda t, o: np.abs(t - o[:, None]).mean(1) - (np.sort(t, 1) * (2 * np.arange(1, t.shape[1] + 1) - t.shape[1] - 1)).sum(1) / (t.shape[1] * (t.shape[1] - 1))   # fair
lay = lambda t, z0, z1: np.exp(-RT * np.trapezoid(1 / t[..., (H >= z0) & (H <= z1)], H[(H >= z0) & (H <= z1)], axis=-1))   # pressure ratio p(z1)/p(z0), hydrostatic, dry
st = c.station.to_numpy(); us, gi = np.unique(st, return_inverse=True); W = np.stack([np.bincount(rng.integers(0, len(us), len(us)), minlength=len(us)) for _ in range(1000)])[:, gi]
for nm, f in {"p18/p1": lambda t: lay(t, 1000, 18000), "p12/p1": lambda t: lay(t, 1000, 12000), "p18/p12": lambda t: lay(t, 12000, 18000), "density 18 km / p1": lambda t: lay(t, 1000, 18000) / t[..., -1],
              "density 14 km / p1": lambda t: lay(t, 1000, 14000) / t[..., H == 14000][..., 0], "minT 5-18": lambda t: t[..., H >= 5000].min(-1)}.items():
    a, b, o = f(x), f(new), f(y); g = np.isfinite(o); c0, c1 = crps(a, o), crps(b, o); t = lambda w: 100 * ((w[..., g] @ c1[g]) / (w[..., g] @ c0[g]) - 1); lo, hi = np.percentile(t(W), [2.5, 97.5])
    print(f"{nm:20s} CRPS {t(np.ones(len(x))):+.2f} % [{lo:+.2f},{hi:+.2f}]  n {g.sum()}  rmse/spread {np.sqrt(((a.mean(1) - o)[g] ** 2).mean()) / np.sqrt(a.var(1, ddof=1)[g].mean()):.2f} -> {np.sqrt(((b.mean(1) - o)[g] ** 2).mean()) / np.sqrt(b.var(1, ddof=1)[g].mean()):.2f}")
