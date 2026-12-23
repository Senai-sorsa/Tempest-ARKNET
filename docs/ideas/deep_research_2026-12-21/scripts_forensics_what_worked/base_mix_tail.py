"""Upper-tail speed twCRPS (values clipped below at t) of the wind-only base mix vs the 3-seed one-base mean-swap.
t = per-height q90 of DEV observed speed: a diagnostic threshold, NOT the gate's own; station-cluster CI."""
import os, sys
import numpy as np
R = r"."; os.chdir(R); sys.path[:0] = [R, R + "/scripts/global", R + "/data/kit/rebuild"]
import rebuild_bench as RB
from tempest.generator.train import HEIGHTS
c, y, *_ = RB.load(); dev = c.year.isin([2022, 2023]).to_numpy(); H = np.asarray(HEIGHTS, float); st = c.station.to_numpy()[dev]
k = ["gxs_lr4nf4k_s%d" % s for s in (100, 200, 300)]; b = ["gxs_lr4nf4kb16_s%d" % s for s in (100, 200, 300)]
Z = {n: np.load(f"data/kit/rebuild/{n}.npz") for n in k + b}; mu = {(n, v): Z[n][v][dev].astype("f4").mean(1) for n in k + b for v in "uv"}
o = np.hypot(*(np.asarray(y[v])[dev].astype("f4") for v in "uv")); q = np.nanquantile(o, .9, 0)
def crps(E, o):
    M = E.shape[1]; S = np.sort(E, 1); i = np.arange(1, M + 1)[None, :, None]
    return np.abs(E - o[:, None]).mean(1) - ((2 * i - M - 1) * S).sum(1) / (M * (M - 1))
us, ix = np.unique(st, return_inverse=True); rng = np.random.default_rng(0)
W = np.array([np.bincount(rng.integers(len(us), size=len(us)), minlength=len(us)) for _ in range(1000)])[:, ix]
for d in k:
    e = {v: Z[d][v][dev].astype("f4") for v in "uv"}; e = {v: x - x.mean(1, keepdims=True) for v, x in e.items()}
    f = lambda ns: crps(np.maximum(np.hypot(*(e[v] + np.mean([mu[n, v] for n in ns], 0)[:, None] for v in "uv")), q), np.maximum(o, q))
    r = f(k)
    for a, ns in {"kkb": k[:2] + b[2:], "six": k + b, "bbb": b}.items():
        s = f(ns); out = []
        for p, h in [(0, 1e3), (1e3, 5e3), (5e3, 12e3), (12e3, 18001)]:
            m = (H >= p) & (H < h); x, z = np.nanmean((s - r)[:, m], 1), np.nanmean(r[:, m], 1); g = np.isfinite(x)
            B = 100 * (W[:, g] @ x[g]) / (W[:, g] @ z[g]); out.append("%+.2f [%+.2f,%+.2f]" % (100 * x[g].sum() / z[g].sum(), *np.percentile(B, [2.5, 97.5])))
        print(d, a, "  ".join(out))
