"""Launch-window pairs: how well do pairs of draws L hours apart predict the CHANGE x(t) - x(t-L)? DEV 2022-23, fit 2019-21, stations held out (4 folds).
 A = one memory exp(-L/57 h) for everything (today's default chain, linear form), K = full matrix fitted on balloon pairs. The members at t-L are
 stand-ins: the net's own members of the same case, shuffled. RULE, written before the run: K beats A on the mean of the 12 cells by >= 3 % at 12 and 24 h, no cell worse."""
import sys, os
sys.path[:0] = [".", "scripts/global", os.path.dirname(os.path.abspath(__file__))]
from sounding_update import *
import warnings; warnings.filterwarnings("ignore")
cf, cj = pd.read_csv(B + "b5_cases.csv"), pd.read_csv(B + "dev_cases.csv"); kf, kj = (cf.year <= 2021).to_numpy(), cj.year.isin([2022, 2023]).to_numpy()
cf, cj = cf[kf].reset_index(drop=True), cj[kj].reset_index(drop=True); lags = [12, 24, 48]
yf, yj, xf, xj = bench("b5_truth", kf), bench("dev_truth", kj), bench("b5_lr4nf4k_msw3a", kf), bench("lr4nf4k_msw3a", kj); sf, sj = soundings(cf, lags), soundings(cj, lags)
mf, df, mj, dj = xf.mean(1), xf.std(1, ddof=1) + 1e-3, xj.mean(1), xj.std(1, ddof=1) + 1e-3; e2 = (xj - mj[:, None]) / dj[:, None]; e1 = e2[:, np.random.default_rng(3).permutation(100)]
st = cj.station.to_numpy(); fold = {s: i % 4 for i, s in enumerate(np.random.default_rng(0).permutation(np.unique(st)))}; Ff, Fj = cf.station.map(fold).to_numpy(), cj.station.map(fold).to_numpy()
print("cells:", " ".join(a + b for a, b in J), "| change % against A, CI, cover90 of the change")
for L in lags:
    a, b = (np.isfinite(s[L]).mean(1) > .3 for s in (sf, sj)); r0 = np.exp(-L / 57); y = (yj - sj[L])[b]; D = {}
    D["A"] = dj[b][:, None] * ((r0 - 1) * e1[b] + np.sqrt(1 - r0 ** 2) * e2[b]); z = np.empty_like(e1)
    Pf, Tf = np.clip((sf[L] - mf) / df, -6, 6), np.clip((yf - mf) / df, -6, 6); rr = []
    for k in range(4):
        i, o = a & (Ff != k), Fj == k; K, r2, _ = best_ridge(Pf[i], Tf[i]); z[o] = e1[o] @ K + np.sqrt(1 - r2) * e2[o]
        g = np.isfinite(Pf[i] * Tf[i]); u, w = np.where(g, Pf[i], 0), np.where(g, Tf[i], 0); rr.append((u * w).sum(0) / np.sqrt((u ** 2).sum(0) * (w ** 2).sum(0)))
    D["K"] = dj[b][:, None] * (z - e1)[b]; ref = crps(D["A"], y); print(f"\nLAG {L} h, {b.sum()} cases; one memory for all = {r0:.2f}; balloon correlation per cell:", " ".join("%.2f" % np.mean(rr, 0)[j].mean() for j in J.values()))
    for n, x in D.items(): report(n, x, y, ref, st[b], list(J))
