"""RV9: is the RV1 slope < 1 member-sampling noise? Split-half reliability r = cov(mean_A, mean_B) / var(mean_all) of the
ensemble-mean anomaly (within-station demeaned), against the observed within-station slope of truth on mean_all.
Calibrated model + finite members -> slope ~= r. Read-only. PYTHONPATH=. python -u data/kit/rebuild/rv9_member_noise.py"""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB
from tempest.profiles.to_heights import HEIGHTS
K = "data/kit/rebuild/"; BANDS = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}

def demean(x, st):   # (n, L) -> per-station, per-level demeaned
    df = pd.DataFrame(x); return (df - df.groupby(st).transform("mean")).to_numpy()

def stats(X, t, cm, st, k, rng):   # X (n, M, L) -> slope, r
    perm = rng.permutation(X.shape[1]); A, B = perm[: X.shape[1] // 2], perm[X.shape[1] // 2:]
    ma, mb, m = (demean((np.nanmean(X[:, I], 1) - cm)[:, k], st) for I in (A, B, slice(None)))
    tt = demean((t - cm)[:, k], st); g = np.isfinite(ma) & np.isfinite(mb) & np.isfinite(m) & np.isfinite(tt)
    ma, mb, m, tt = ma[g], mb[g], m[g], tt[g]
    return (m * tt).sum() / (m * m).sum(), (ma * mb).mean() / (m * m).mean()

def selfcheck():   # calibrated ensemble: truth = signal + noise, members = signal + noise -> slope ~= r
    r = np.random.default_rng(0); n, M = 4000, 20; s = r.normal(0, .3, (n, 1)); X = s[:, None] + r.normal(0, 1, (n, M, 1)); t = s + r.normal(0, 1, (n, 1))
    sl, rr = stats(X, t, np.zeros((n, 1)), np.zeros(n, int), np.array([True]), r)
    assert abs(sl - rr) < 0.12 and rr < 0.9, (sl, rr); print(f"selfcheck ok (slope {sl:.2f}, r {rr:.2f}, expect ~{.09/(.09+1/M):.2f})")

if __name__ == "__main__":
    selfcheck(); rng = np.random.default_rng(1)
    cb = pd.read_csv(K + "b5_cases.csv"); assert (cb.year <= 2021).all()
    tb, zc = np.load(K + "b5_truth.npz"), np.load(K + "b5_clim.npz"); c, y, _, cl = RB.load(); dev = c.year.isin([2022, 2023]).to_numpy()
    for MODEL in ("ra78h_tz1k", "gx19b_ple16"):
        zb = np.load(K + f"b5_{MODEL}.npz"); m = RB.load_model(MODEL, c); print(f"{MODEL}: members {zb['u'].shape[1]}")
        for v in "uv":
            for b, (lo, hi) in BANDS.items():
                k = (HEIGHTS >= lo) & (HEIGHTS < hi)
                sb, rb = stats(zb[v].astype(float), tb[v].astype(float), np.nanmean(zc[v].astype(float), 1), cb.station.to_numpy(), k, rng)
                sd, rd = stats(m[v][dev].astype(float), y[v][dev], np.nanmean(cl[v][dev].astype(float), 1), c.station.to_numpy()[dev], k, rng)
                print(f"{MODEL} {v} {b:5s}: B5 slope {sb:.3f} r {rb:.3f} ratio {sb/rb:.2f} | DEV slope {sd:.3f} r {rd:.3f} ratio {sd/rd:.2f}")
