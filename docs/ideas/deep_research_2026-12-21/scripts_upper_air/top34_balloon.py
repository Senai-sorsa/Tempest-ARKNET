"""Q1b companion: are the chain's 26-34 km steps and kinks (2 km spacing, what F1a reads) like the balloons'? Same cases, balloon present at all levels. Usage: top34_balloon.py a|b|c"""
from ua import *
s = sys.argv[1]
for nm in ("b5", "dev"):
    c, ix, ot, oe, _ = rows(nm); X = members(nm, s, ix); e = ext(c, {v: X[v][:, :, IC] for v in VARS}, 11); st = c.station.to_numpy(); print(f"\n{nm} msw3{s}")
    lev = [int(np.flatnonzero(EXT_M == z * 1000)[0]) for z in (26, 28, 30, 32, 34)]
    for v in VARS:
        y, x = oe[v][:, lev], e[v][:, :, lev]; ok = np.isfinite(y).all(1); y, x, q = y[ok], x[ok], st[ok]
        for k, z in enumerate((28, 30, 32, 34)):
            for lab, f in (("step", lambda a: a[..., k + 1] - a[..., k]), ("kink", lambda a: a[..., k + 1] - 2 * a[..., k] + a[..., k - 1])):
                if lab == "kink" and k == 0: continue
                b, m = f(y), f(x); lo, hi = np.percentile(b, [1, 99]); g = lambda i: np.array([m[i].std() / b[i].std()]); l, h = bootci(g, q, 300); at = f"{z - 2}->{z}" if lab == "step" else f"at {z - 2}"
                print(f"{v} {lab} {at:7s} n {len(b)} balloon mean {b.mean():+.2f} sd {b.std():.2f} | chain mean {m.mean():+.2f} sd ratio {m.std() / b.std():.2f} [{l[0]:.2f},{h[0]:.2f}] | beyond q01/q99 x{((m < lo) | (m > hi)).mean() / ((b < lo) | (b > hi)).mean():.2f}", flush=True)
