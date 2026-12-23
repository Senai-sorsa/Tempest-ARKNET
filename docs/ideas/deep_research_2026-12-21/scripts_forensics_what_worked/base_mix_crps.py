"""Mean-swap over two ERA5 bases (8k + 16k steps) against the shipped mean-swap over seeds of one base, fair CRPS.
Members = one seed's deviations + pooled ensemble mean (v3_pool_recal meanswap form). DEV 2022-23 diagnostic only,
station-cluster bootstrap. Not a gate: no tail or structure cells beyond a 1-lag check."""
import os, sys
import numpy as np
R = r"."; os.chdir(R); sys.path[:0] = [R, R + "/scripts/global", R + "/data/kit/rebuild"]
import rebuild_bench as RB
from tempest.generator.train import HEIGHTS
c, y, *_ = RB.load(); dev = c.year.isin([2022, 2023]).to_numpy(); H = np.asarray(HEIGHTS, float); st = c.station.to_numpy()[dev]
k = ["gxs_lr4nf4k_s%d" % s for s in (100, 200, 300)]; b = ["gxs_lr4nf4kb16_s%d" % s for s in (100, 200, 300)]
def ld(n, v): return np.load(f"data/kit/rebuild/{n}.npz")[v][dev].astype("f4")
def crps(E, o):
    M = E.shape[1]; S = np.sort(E, 1); i = np.arange(1, M + 1)[None, :, None]
    return np.abs(E - o[:, None]).mean(1) - ((2 * i - M - 1) * S).sum(1) / (M * (M - 1))
B = [(0, 1e3), (1e3, 5e3), (5e3, 12e3), (12e3, 18001)]; rng = np.random.default_rng(0); us, ix = np.unique(st, return_inverse=True)
W = np.array([np.bincount(rng.integers(len(us), size=len(us)), minlength=len(us)) for _ in range(1000)])[:, ix]
def ci(d, base):
    g = np.isfinite(d); r = [100 * (w * np.where(g, d, 0)).sum() / (w * np.where(g, base, 0)).sum() for w in W]; return 100 * np.nansum(d) / np.nansum(base[g]), *np.percentile(r, [2.5, 97.5])
arms = {"kkb (s100,s200,b16 s300)": k[:2] + b[2:], "kbb (s100,b16 s200,s300)": k[:1] + b[1:], "all six": k + b, "bbb": b}
print("fair CRPS, % vs shipped-form msw3 (k100,k200,k300), same s-deviations; [95% station CI]; bands 0-1 1-5 5-12 12-18")
for devi in (k[0], k[1], k[2]):
    print("deviations from", devi)
    for v in "uvT":
        o = np.asarray(y[v])[dev].astype("f4"); mu = {n: ld(n, v).mean(1) for n in k + b}; e = ld(devi, v); e = e - e.mean(1, keepdims=True)
        sc = lambda ns: crps(e + np.mean([mu[n] for n in ns], 0)[:, None], o)
        ref = sc(k)
        for a, ns in arms.items():
            s = sc(ns); print("  %s %-26s" % (v, a), "  ".join("%+.2f [%+.2f,%+.2f]" % ci(np.nanmean((s - ref)[:, (H >= p) & (H < q)], 1), np.nanmean(ref[:, (H >= p) & (H < q)], 1)) for p, q in B))
