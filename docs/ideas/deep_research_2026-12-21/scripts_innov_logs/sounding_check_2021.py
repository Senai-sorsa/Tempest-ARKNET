"""Fresh check of the repaired spread (C2), on cases that played no part in choosing it: fit 2019-20, judge 2021, station left out. RULE set before the run, as T1 in sounding_update.py:
 mean of the 9 cells above 1 km <= -10 %, each <= -5 % with CI < 0, no cell of 12 worse, cover90 0.86-0.94 everywhere. Limit: the net itself was trained on years up to 2021."""
import sys, os, warnings; warnings.filterwarnings("ignore")
sys.path[:0] = [".", "scripts/global", os.path.dirname(os.path.abspath(__file__))]
from sounding_update import *
c = pd.read_csv(B + "b5_cases.csv"); k = (c.year <= 2021).to_numpy(); c = c[k].reset_index(drop=True); y, x, s = bench("b5_truth", k), bench("b5_lr4nf4k_msw3a", k), soundings(c, [12, 24, 48])
st, yr = c.station.to_numpy(), c.year.to_numpy(); fold = {q: i % 4 for i, q in enumerate(np.random.default_rng(0).permutation(np.unique(st)))}; F = c.station.map(fold).to_numpy(); cl = lambda v: np.clip(v, -6, 6)
m, d = x.mean(1), x.std(1, ddof=1) + 1e-3; e = (x - m[:, None]) / d[:, None]; T = cl((y - m) / d); cells = list(J); print("cells", " ".join(a + b for a, b in cells))
for L in (12, 24, 48):
    P = cl((s[L] - m) / d); ok = np.isfinite(s[L]).mean(1) > .3; j = ok & (yr == 2021); z = e.copy()
    for f in range(4):
        i, o = ok & (yr < 2021) & (F != f), j & (F == f); X, Y = np.nan_to_num(P[i]), T[i]; K, r2, l = best_ridge(P[i], Y); g = np.isfinite(Y); Q = np.where(g, Y, 0); blk = np.arange(len(X)) * 5 // len(X); E = np.empty_like(Q)
        for b in range(5):
            h = blk != b; E[~h] = Q[~h] - X[~h] @ np.linalg.solve(X[h].T @ X[h] + l * h.sum() * np.eye(X.shape[1]), X[h].T @ Q[h])
        z[o] = (np.nan_to_num(P[o]) @ K)[:, None] + np.sqrt((E ** 2 * g).sum(0) / g.sum(0)) * e[o]
    print(f"LAG {L} h, {j.sum()} cases, {len(np.unique(st[j]))} stations"); report("C2", m[j][:, None] + d[j][:, None] * z[j], y[j], crps(x[j], y[j]), st[j], cells)
