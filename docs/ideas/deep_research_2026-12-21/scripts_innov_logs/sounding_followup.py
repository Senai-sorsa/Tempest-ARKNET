"""Follow-up to sounding_update.py, lags 12 and 24 h. Written AFTER seeing that run (24 h, u 12-18 cover 0.85), so it is a second look at DEV, not a fresh pass.
 C  = as before: spread factor sqrt(1 - r2), which assumes the standardised anomaly has variance 1.
 C2 = spread factor sqrt(mean out-of-block squared residual) from the 2019-21 fit, no such assumption. RULE: cover90 0.86-0.94 in all 12 cells and no cell > 0.5 % worse than C.
 Also: net prior against climatology prior, paired; the same gains on the FINAL post stack members; tail score (twCRPS of speed above the case's own station q90, from dev_clim members)."""
import sys, os, warnings; warnings.filterwarnings("ignore")
sys.path[:0] = [".", "scripts/global", os.path.dirname(os.path.abspath(__file__))]
from sounding_update import *
cf, cj = pd.read_csv(B + "b5_cases.csv"), pd.read_csv(B + "dev_cases.csv"); kf, kj = (cf.year <= 2021).to_numpy(), cj.year.isin([2022, 2023]).to_numpy()
cf, cj = cf[kf].reset_index(drop=True), cj[kj].reset_index(drop=True); lags = [12, 24]; yf, yj = bench("b5_truth", kf), bench("dev_truth", kj); sf, sj = soundings(cf, lags), soundings(cj, lags)
st = cj.station.to_numpy(); fold = {s: i % 4 for i, s in enumerate(np.random.default_rng(0).permutation(np.unique(st)))}; Ff, Fj = cf.station.map(fold).to_numpy(), cj.station.map(fold).to_numpy()
def ld(f, k): x = bench(f, k); return np.where(np.isfinite(x), x, np.nanmean(x, 1)[:, None])
def oob(X, Y, lam):
    P = np.nan_to_num(X); ok = np.isfinite(Y); Q = np.where(ok, Y, 0); blk = np.arange(len(P)) * 5 // len(P); R = np.empty_like(Q)
    for b in range(5):
        k = blk != b; R[~k] = Q[~k] - P[~k] @ np.linalg.solve(P[k].T @ P[k] + lam * k.sum() * np.eye(P.shape[1]), P[k].T @ Q[k])
    return np.sqrt((R ** 2 * ok).sum(0) / ok.sum(0))
net = "lr4nf4k_msw3a"; G = {}
fc, jc = ld("b5_clim", kf), ld("dev_clim", kj); fn, jn, jz = ld("b5_" + net, kf), ld(net, kj), ld(net + "_lqm70s50_sshigh_uv", kj); ms = lambda x: (x.mean(1), x.std(1, ddof=1) + 1e-3)
q90 = np.quantile(np.hypot(jc[..., :NH], jc[..., NH:2 * NH]), .9, 1)
def tw(x, y):
    f = lambda a, t: np.maximum(np.hypot(a[..., :NH], a[..., NH:2 * NH]), t); return crps(f(x, q90b[:, None]), f(y, q90b))
cells = list(J)
for L in lags:
    b = np.isfinite(sj[L]).mean(1) > .3; a = np.isfinite(sf[L]).mean(1) > .3; q90b = q90[b]; X = {}
    for nm, xf, xj, x0 in (("net", fn, jn, jn), ("clim", fc, jc, jc), ("final", fn, jn, jz)):
        mf, df = ms(xf); m0, d0 = ms(xj); m1, d1 = ms(x0); cl = lambda v: np.clip(v, -6, 6)
        Pf, Tf, Pj = cl((sf[L] - mf) / df), cl((yf - mf) / df), cl(np.nan_to_num((sj[L] - m1) / d1))[b]; e = ((x0 - m1[:, None]) / d1[:, None])[b]; P, R2, SG = (np.zeros_like(Pj) for _ in range(3))
        for k in range(4):
            i, o = a & (Ff != k), Fj[b] == k; K, r2, l = best_ridge(Pf[i], Tf[i]); P[o] = Pj[o] @ K; R2[o] = r2; SG[o] = oob(Pf[i], Tf[i], l)
        X[nm] = update(m1[b], d1[b], e, P, R2[:, None]); X[nm + "2"] = m1[b][:, None] + d1[b][:, None] * (P[:, None] + SG[:, None] * e)
    y = yj[b]; s = st[b]; print(f"\nLAG {L} h, {b.sum()} cases; change %[CI]cover90; cells", " ".join(v + z for v, z in cells))
    print("C2 against C, net members"); report("C2", X["net2"], y, crps(X["net"], y), s, cells)
    print("net prior against climatology prior, both C2"); report("n/cl", X["net2"], y, crps(X["clim2"], y), s, cells)
    print("C2 on the final stack, against the final stack without update"); report("fin", X["final2"], y, crps(jz[b], y), s, cells)
    t1, t0 = tw(X["final2"], y), tw(jz[b], y); print("twCRPS speed>q90, final stack:", " ".join("%s %+.1f[%+.1f,%+.1f]" % (z, *boot(np.nanmean(t1[:, j], 1), np.nanmean(t0[:, j], 1), s)) for z, j in ((c[1], J[c]) for c in cells[:4])))
