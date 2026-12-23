"""Reads yg.npz. Ratio table: var(e)/mean(v) (1 = calibrated), CRPS, coverage, tail exceedance, and cross-level correlation of residuals, in-years vs independent years, station-paired."""
import sys, numpy as np
d = dict(np.load(sys.argv[1], allow_pickle=True)); d = {k: (a.astype(str) if a.dtype == object else a) for k, a in d.items()}; bands = [(1,5),(5,12),(12,18)]
Z = np.array([float(a) for a in sys.argv[2].split(",")])
def bm(b): return (Z >= b[0]) & (Z < b[1] + (b[1] == 18))
rng = np.random.default_rng(0)
st = np.unique(d["bs"])
for v in "uvT":
    for b in bands:
        L = bm(b); row = []
        for t, sk, yk in (("B5","bs","by"),("DEV","ds","dy")):
            A = []
            for s in (100,200,300):
                e, vv, rk, c = (d[f"{t}_{v}_{s}_{k}"][:, L] for k in ("e","v","rk","crps"))
                ok = np.isfinite(e); num = np.where(ok, e**2, np.nan); den = np.where(ok, vv, np.nan)
                g = [np.where(d[sk] == q)[0] for q in st]
                n_ = np.array([np.nansum(num[i]) for i in g]); d_ = np.array([np.nansum(den[i]) for i in g]); k_ = np.array([ok[i].sum() for i in g])
                cr = np.array([np.nansum(np.where(ok, c, np.nan)[i]) for i in g])
                bias = np.nanmean(np.where(ok, e, np.nan)); cov = np.nanmean(((rk >= 5) & (rk < 95))[ok]); out = np.nanmean(((rk <= 0) | (rk >= 100))[ok])
                A.append((n_, d_, k_, cr, bias, cov, out))
            row.append([np.mean([a[i] for a in A], 0) for i in range(7)])
        def rat(r, w): return (r[0]*w).sum()/(r[1]*w).sum()
        w1 = np.ones(len(st)); bs = [rng.multinomial(len(st), w1/len(st)) for _ in range(500)]
        dd = [rat(row[1],w)-rat(row[0],w) for w in bs]
        cc = [(row[1][3]*w).sum()/(row[1][2]*w).sum()/((row[0][3]*w).sum()/(row[0][2]*w).sum()) for w in bs]
        print(f"{v} {b}: var ratio in {rat(row[0],w1):.3f} out {rat(row[1],w1):.3f} diff CI [{np.quantile(dd,.025):+.3f},{np.quantile(dd,.975):+.3f}] | CRPS out/in {np.mean(cc):.3f} | cov90 {row[0][5]:.3f} {row[1][5]:.3f} | outside(ideal .020) {row[0][6]:.4f} {row[1][6]:.4f} | bias {row[0][4]:+.2f} {row[1][4]:+.2f}")
# year-shared error: variance of station x month mean residual above sampling, share of total
print("shared error: station-season-year mean of standardised residual, variance minus 1/n")
for v in "uvT":
    for b in bands:
        L = bm(b); o = []
        for t, sk, yk, tk in (("B5","bs","by","bt"),("DEV","ds","dy","dt")):
            e = d[f"{t}_{v}_100_e"][:, L] / np.sqrt(d[f"{t}_{v}_100_v"][:, L]); r = np.nanmean(e, 1); ok = np.isfinite(r)
            seas = np.array([(int(q[5:7]) % 12)//3 for q in d[tk]]); key = np.char.add(np.char.add(d[sk], d[yk].astype(str)), seas.astype(str))
            num = den = 0
            for k in np.unique(key[ok]):
                q = r[ok & (key == k)]
                if len(q) > 1: num += q.sum()**2 - (q**2).sum(); den += len(q)*(len(q)-1)
            o.append((num/den)/np.nanvar(r))
        print(v, b, "within-group error correlation  in %.3f  out %.3f" % tuple(o))
# conditional miscalibration by predicted spread quintile (within level)
print("var ratio by predicted-spread quintile, DEV then B5")
for v in "uvT":
    for b in bands:
        L = bm(b); txt = []
        for t in ("DEV","B5"):
            q5 = []
            for s in (100,200,300):
                e = d[f"{t}_{v}_{s}_e"][:, L]; vv = d[f"{t}_{v}_{s}_v"][:, L]; r = np.argsort(np.argsort(vv, 0), 0) * 5 // len(vv); ok = np.isfinite(e)
                q5.append([ (e[ok & (r==q)]**2).sum()/vv[ok & (r==q)].sum() for q in range(5)])
            txt.append(" ".join(f"{x:.2f}" for x in np.mean(q5,0)))
        print(v, b, " | ".join(txt))
