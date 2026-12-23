"""Q4 (s1.123): PIT tails by band against the finite-ensemble expectation. Usage: pit.py a|b|c
100 members give 101 equally likely ranks; tail = lowest 5 / highest 5 ranks, so a perfect ensemble scores 4.95 % on each side.
Sources: chain = model top + strat_v2_fit2021; oracle = balloon's own 16-18 km + the same draws (spread of the extension alone).
s/s = sqrt((M+1)/M mean variance / mse), 1 = calibrated. 'debiased' takes the mean error of the same cell away first (diagnostic only).
k = the factor on member deviations with the lowest CRPS (grid), a look on DEV; on b5 it could be used as a fit."""
from ua import *
s = sys.argv[1]; Kg = np.round(np.arange(.8, 1.41, .05), 2)
for nm in ("b5", "dev"):
    c, ix, ot, oe, _ = rows(nm); X = members(nm, s, ix); st = c.station.to_numpy(); M = 100
    src = {"chain": ext(c, {v: X[v][:, :, IC] for v in VARS}, 11), "oracle": ext(c, {v: np.repeat(ot[v][:, None], M, 1) for v in VARS}, 11)}
    print(f"\n{nm} msw3{s}: {len(c)} balloons; low / high tail % (expected 4.95 each) [station bootstrap]")
    for g, e in src.items():
        for v in VARS:
            for b, (z0, z1) in BD.items():
                j = np.flatnonzero((EXT_M >= z0) & (EXT_M <= z1)); x, y = e[v][:, :, j], oe[v][:, j]; ok = np.isfinite(y); mu = x.mean(1); bias = np.nanmean(mu - y)
                def tails(sh):
                    r = (x < (y + sh)[:, None]).sum(1).astype(float); lo, hi = (np.where(ok, q, np.nan) for q in (r < 5, r > M - 5)); return lo, hi
                a, h = tails(0.); da, dh = tails(bias); err = np.where(ok, mu - y, np.nan); vr = np.where(ok, x.var(1, ddof=1), np.nan)
                f = lambda i: 100 * np.array([np.nanmean(a[i]), np.nanmean(h[i]), np.nanmean(da[i]), np.nanmean(dh[i]), np.sqrt(1.01 * np.nanmean(vr[i]) / np.nanmean(err[i] ** 2)) / 100])
                m = f(np.arange(len(y))); lo, hi = bootci(f, st, 300); cs = [np.nanmean(cr(mu[:, None] + q * (x - mu[:, None]), y)) for q in Kg]; q = int(np.argmin(cs)); i1 = int(np.argmin(np.abs(Kg - 1)))
                fl = "BOTH SHORT" if lo[0] > 4.95 and lo[1] > 4.95 else ("both short after debias" if lo[2] > 4.95 and lo[3] > 4.95 else "")
                print(f"{g:6s} {v} {b} n {ok.any(1).sum():4d} bias {bias:+.2f} low {m[0]:4.1f} [{lo[0]:.1f},{hi[0]:.1f}] high {m[1]:4.1f} [{lo[1]:.1f},{hi[1]:.1f}] debiased {m[2]:4.1f}/{m[3]:4.1f} s/s {m[4]:.2f} [{lo[4]:.2f},{hi[4]:.2f}] best k {Kg[q]:.2f} ({100 * (cs[q] / cs[i1] - 1):+.2f}%) {fl}", flush=True)
