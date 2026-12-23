"""Idea 4c: wind at 36-76 km against rocketsondes with the served chain as base (F1a fed with the rocket's own 18-34 km column: near-perfect input, harder to beat than live).
ERA5 on disk starts 1991, so the old state here is what the SAME station measured L days before (mean over the window): a check that real wind keeps memory beyond the chain,
not a test of the ERA5 recipe. Usage: l9_rockets.py <rocket_served2.npz>
Base = station group ridge on: season harmonics by zone, served mean (F1a weight 0 and 1) as departures from obs climatology. Arm = base + old (obs - served) and old obs anomaly at the level.
RULE (before the run): fit 1969-78, judge 1979-88. Memory survives if u at 4-6 d is at least 5 % below base at 36-50 km (station-year 95 % range below 0) and 35-45 d stays under 2 %."""
import sys, numpy as np
from scipy.special import erf
z = np.load(sys.argv[1]); st, y = z["st"], z["year"]; D = np.array([(np.datetime64(f"{a}-01-01") - np.datetime64("1960-01-01")).astype(int) for a in y]) + z["doy"].astype(int); o = np.lexsort((D, st)); st, y, D = st[o], y[o], D[o]; lat = z["lat"][o]; n = len(st); doy = z["doy"][o]
O = z["Y"][o].astype(float); S = np.stack([z["u"][:, o], z["v"][:, o]], 2).astype(float); tr, te = y <= 1978, (y >= 1979) & (y <= 1988)      # O (n,2,21), S (2,n,2,21)
H = np.column_stack([np.ones(n)] + [f(2 * np.pi * k * doy / 365.25) for k in (1, 2) for f in (np.sin, np.cos)]); C = np.full(O.shape, np.nan)
keep = [s for s in np.unique(st) if ((st == s) & tr).sum() >= 200 and ((st == s) & te).sum() >= 100]
for s in keep:
    i = np.flatnonzero(st == s)
    for v in (0, 1):
        for k in range(21):
            m = tr[i] & np.isfinite(O[i, v, k])
            if m.sum() >= 80: h = H[i][m]; C[i, v, k] = H[i] @ np.linalg.solve(h.T @ h + .5 * np.eye(5), h.T @ O[i, v, k][m])
A, E = O - C, O - S[1]; zone = np.where(abs(lat) < 25, 0, np.where(abs(lat) < 50, 1, 2)); win = np.cos(2 * np.pi * (doy - 15) / 365.25) * np.where(lat < 0, -1, 1); LAG = {"5 d": (4, 6), "10 d": (8, 12), "40 d": (35, 45), "365 d": (355, 375)}; P = {}
import warnings; warnings.simplefilter("ignore")
for nm, (a, b) in LAG.items():
    p = np.full((2,) + O.shape, np.nan)
    for s in keep:
        i = np.flatnonzero(st == s); l, r = np.searchsorted(D[i], D[i] - b), np.searchsorted(D[i], D[i] - a, "right")
        for q in np.flatnonzero(r > l): j = i[l[q]:r[q]]; p[0, i[q]], p[1, i[q]] = np.nanmean(A[j], 0), np.nanmean(E[j], 0)
    P[nm] = p
crps = lambda e, s: s * (e / s * erf(e / s / 2 ** .5) + 2 * np.exp(-(e / s) ** 2 / 2) / (2 * np.pi) ** .5 - np.pi ** -.5)
def ex(F): F = np.concatenate([F, F * win[:, None]], 1); return np.concatenate([F * (zone == g)[:, None] for g in range(3)], 1)
def fit(F, t, m):
    a = F[m]; p = F @ np.linalg.solve(a.T @ a + .02 * len(a) * np.diag(a.var(0) + 1e-6), a.T @ t[m]); s = np.zeros(n)
    for g in range(3):
        for w in (0, 1): k = (zone == g) & ((win > 0) == w); r = (t - p)[k & m]; s[k] = r.std() if len(r) > 40 else np.nan
    return crps(t - p, s), abs(t - p) < 1.645 * s
Zk = np.arange(36, 77, 2); R = np.random.default_rng(0)
print("stations", len(keep), "launches fit/judge", (tr & np.isin(st, keep)).sum(), (te & np.isin(st, keep)).sum())
for v in (0, 1):
    for z0, z1 in ((36, 50), (50, 65), (65, 77)):
        for nm in LAG:
            rec = []
            for k in np.flatnonzero((Zk >= z0) & (Zk < z1)):
                x = np.stack([S[0, :, v, k] - C[:, v, k], S[1, :, v, k] - C[:, v, k]], 1); q = P[nm][:, :, v, k].T; ok = np.isfinite(A[:, v, k]) & np.isfinite(x).all(1) & np.isfinite(q).all(1); mt, me = ok & tr, ok & te
                if mt.sum() < 300 or me.sum() < 100: continue
                t = np.where(ok, A[:, v, k], 0); x, q = np.where(ok[:, None], x, 0), np.where(ok[:, None], q, 0); b = np.c_[ex(np.ones((n, 1))), ex(x)]; c0, _ = fit(b, t, mt); c1, h1 = fit(np.c_[b, ex(q)], t, mt); i = np.flatnonzero(me); rec.append((i, c0[i], c1[i], h1[i]))
            if not rec: continue
            i, c0, c1, h = (np.concatenate([r[j] for r in rec]) for j in range(4)); g = np.isfinite(c0 + c1); i, c0, c1, h = i[g], c0[g], c1[g], h[g]; u, k = np.unique(np.char.add(st[i], y[i].astype(str)), return_inverse=True); a, b = np.bincount(k, c1), np.bincount(k, c0); w = R.integers(0, len(u), (1000, len(u))); bs = 100 * (a[w].sum(1) / b[w].sum(1) - 1)
            print(f"{'uv'[v]} {z0}-{z1} km {nm:6s} launches {len(np.unique(i)):5d} station-years {len(u):3d} base {c0.mean():.2f} m/s  arm {100*(a.sum()/b.sum()-1):+.1f} % [{np.percentile(bs,2.5):+.1f}, {np.percentile(bs,97.5):+.1f}]  cov90 {h.mean():.3f}")
