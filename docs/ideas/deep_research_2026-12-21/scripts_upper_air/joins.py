"""Q1: member-wise steps and kinks across the 18 km join vs the matched balloons (s1.113, s1.122). Usage: joins.py dev|b5 a|b|c
Sources: chain = model top + strat_v2_fit2021; oracle = the balloon's own 16-18 km + the same extension (100 draws).
Steps inside the model (16->17->18) and inside the extension (19->20->21) are the neighbours the join is compared with."""
from ua import *
nm, s = sys.argv[1:3]; c, ix, ot, oe, _ = rows(nm); X = members(nm, s, ix); st = c.station.to_numpy(); n = len(c); lat = c.lat.abs().to_numpy()
top = {v: X[v][:, :, IC] for v in VARS}; M = 100; e = ext(c, top, 11); orc = {v: np.repeat(ot[v][:, None], M, 1) for v in VARS}; eo = ext(c, orc, 11)
ch = {v: np.concatenate([top[v], e[v]], 2) for v in VARS}; oc = {v: np.concatenate([orc[v], eo[v]], 2) for v in VARS}; bal = {v: np.concatenate([ot[v], oe[v]], 1) for v in VARS}
L = {int(z / 1000): i for i, z in enumerate(ZU)}
print(f"{nm} msw3{s}: {n} balloons, {len(set(st))} stations, {M} members")
def stats(a, b, idx):
    """a (n, M) member steps, b (n,) balloon steps -> mean diff, sd ratio, KS, 90 % range ratio, share beyond balloon q01/q99 over 2 %"""
    a, b = a[idx].ravel(), b[idx]; b = np.sort(b[np.isfinite(b)]); a = np.sort(a[np.isfinite(a)]); g = np.r_[a[::50], b]
    ks = np.abs(np.searchsorted(a, g, "right") / len(a) - np.searchsorted(b, g, "right") / len(b)).max()
    q = np.percentile(b, [1, 5, 95, 99]); qa = np.percentile(a, [5, 95])
    return np.array([a.mean() - b.mean(), a.std() / b.std(), ks, (qa[1] - qa[0]) / (q[2] - q[1]), ((a < q[0]) | (a > q[3])).mean() / .02])
def show(tag, f):
    for v in VARS:
        b = f(bal[v][:, None])[:, 0]
        for k, src in (("chain", ch), ("oracle", oc)):
            a = f(src[v]); m = stats(a, b, np.arange(n)); lo, hi = bootci(lambda i: stats(a, b, i), st, 200)
            print(f"{tag:14s} {v} {k:6s} n {np.isfinite(b).sum():4d} balloon sd {np.nanstd(b):6.2f} | mean diff {m[0]:+6.2f} [{lo[0]:+.2f},{hi[0]:+.2f}]  sd ratio {m[1]:.2f} [{lo[1]:.2f},{hi[1]:.2f}]"
                  f"  KS {m[2]:.3f}  90% range x{m[3]:.2f}  beyond q01/q99 x{m[4]:.2f} [{lo[4]:.2f},{hi[4]:.2f}]", flush=True)
print("\nSTEPS upper minus lower")
for a, b in ((16, 17), (17, 18), (16, 18), (18, 19), (18, 20), (19, 20), (20, 21)): show(f"step {a}->{b}", lambda x: x[..., L[b]] - x[..., L[a]])
print("\nKINKS second difference x(z+1) - 2 x(z) + x(z-1)")
for z in (17, 18, 19, 20, 21): show(f"kink at {z}", lambda x: x[..., L[z + 1]] - 2 * x[..., L[z]] + x[..., L[z - 1]])
print("\ncorrelation of neighbouring 1 km steps: below z with above z (balloon / chain / oracle)")
for z in (17, 18, 19, 20):
    r = lambda x: (lambda p, q: np.corrcoef(p[np.isfinite(p + q)], q[np.isfinite(p + q)])[0, 1])((x[..., L[z]] - x[..., L[z - 1]]).ravel(), (x[..., L[z + 1]] - x[..., L[z]]).ravel())
    print(z, " ".join(f"{v} {r(bal[v][:, None]):+.2f}/{r(ch[v]):+.2f}/{r(oc[v]):+.2f}" for v in VARS))
print("\nensemble spread (mean variance, root) and rmse of the mean by height, all cases with a balloon at 22 km")
k = np.all([np.isfinite(bal[v][:, L[22]]) for v in VARS], 0)
for v in VARS:
    print(v, " ".join(f"{z}km {np.sqrt(ch[v][k][:, :, L[z]].var(1, ddof=1).mean()):.2f}/{np.sqrt(np.nanmean((ch[v][k][:, :, L[z]].mean(1) - bal[v][k][:, L[z]]) ** 2)):.2f}" for z in (16, 17, 18, 19, 20, 21, 22)))
print("\nkink at 18 km by |lat|: sd ratio / excess beyond q01/q99")
for a, b in ((0, 30), (30, 50), (50, 91)):
    i = np.flatnonzero((lat >= a) & (lat < b)); f = lambda x: x[..., L[19]] - 2 * x[..., L[18]] + x[..., L[17]]
    print(f"{a}-{b} n {len(i)}", " ".join(f"{v} chain {stats(f(ch[v]), f(bal[v]), i)[1]:.2f}/x{stats(f(ch[v]), f(bal[v]), i)[4]:.2f} oracle {stats(f(oc[v]), f(bal[v]), i)[1]:.2f}/x{stats(f(oc[v]), f(bal[v]), i)[4]:.2f};" for v in VARS))
