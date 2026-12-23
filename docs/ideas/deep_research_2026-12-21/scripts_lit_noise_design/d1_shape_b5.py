"""D1: what does the balloon truth have that the members lack? b5 set (balloons 2019-21, no locked year), CPU, < 2 min.
z = (x - mean of the other members) / their sd. Pseudo-truth = one member scored against the other 99 (exact null for the statistic).
Caveat: 2019-21 is inside the fine-tune's training span, so the year-to-year error is understated here."""
import sys
import numpy as np
from tempest.profiles.to_heights import HEIGHTS
R = "data/kit/rebuild/"
H = np.asarray(HEIGHTS, float)
names = sys.argv[1:] or ["b5_gxs_lr4nf4k_s100"]
t = np.load(R + "b5_truth.npz")
bands = [(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)]
rng = np.random.default_rng(0)


def stats(z):      # z (n, h): pooled skew, excess kurtosis (per level, then mean), P(|z| > 3)
    a = z - np.nanmean(z, 0); s = np.nanstd(z, 0)
    return np.nanmean(np.nanmean(a**3, 0) / s**3), np.nanmean(np.nanmean(a**4, 0) / s**4) - 3, np.nanmean(np.abs(z) > 3) * 100


for nm in names:
    m = np.load(R + nm + ".npz"); assert (m["case"] == t["case"]).all()
    print(nm)
    print("var band      | rms z  truth memb | skew truth  memb [5-95] | ex.kurt truth memb [5-95] | %|z|>3 truth memb | sd log(mean z2) truth memb [5-95]")
    for v in "uvT":
        X, y = m[v].astype(np.float32), t[v].astype(np.float32)
        S1, S2 = X.sum(1), (X.astype(np.float64) ** 2).sum(1); M = X.shape[1]
        for lo, hi in bands:
            k = (H >= lo) & (H < hi)
            ok = np.isfinite(y[:, k]).all(1) & np.isfinite(X[:, :, k]).all((1, 2))

            def z_of(x, drop):   # drop: member index per case removed from mean/sd
                d = X[np.arange(len(X)), drop]
                mu = (S1 - d) / (M - 1); var = (S2 - d.astype(np.float64)**2) / (M - 1) - mu**2
                return ((x - mu) / np.sqrt(var * (M - 1) / (M - 2)))[ok][:, k]
            dr = rng.integers(0, M, len(X))
            zt = z_of(y, dr)

            def row(z):
                l = np.log((z**2).mean(1)); return (np.sqrt((z**2).mean()),) + stats(z) + (l.std(),)
            a = row(zt); P = np.array([row(z_of(X[np.arange(len(X)), d], d)) for d in (rng.integers(0, M, len(X)) for _ in range(60))])
            q = lambda j: f"{np.median(P[:, j]):6.2f} [{np.quantile(P[:, j], .05):5.2f},{np.quantile(P[:, j], .95):5.2f}]"
            print(f"{v} {lo/1000:>4.0f}-{hi//1000:<3.0f} n{ok.sum():5d} | {a[0]:5.2f} {np.median(P[:,0]):5.2f} | {a[1]:6.2f} {q(1)} | {a[2]:6.2f} {q(2)} | {a[3]:5.2f} {q(3)} | {a[4]:5.2f} {q(4)}")
