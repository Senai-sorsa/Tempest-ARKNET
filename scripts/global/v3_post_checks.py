"""V3 s1.137 extra checks (report-only, DEV 2022-23, station-block bootstrap, % change of arm vs base):
  lat50  BASE ARM : crps T per band at |lat| > 50 deg (dr.02 rule: not worse than 0.5 %)
  tdiff  BASE ARM : crps of T(z1) - T(z0) for 300-500, 500-1000, 1000-2000 m (dr.11 rule: 500-1000 better, CI below 0)
Usage: python scripts/global/v3_post_checks.py lat50|tdiff BASE ARM"""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import pandas as pd

B = "data/kit/rebuild/"


def crps(x, y):
    """x (n, M) members, y (n,) truth -> (n,) fair CRPS."""
    M = x.shape[1]; xs = np.sort(x, 1); i = np.arange(1, M + 1)
    e1 = np.abs(x - y[:, None]).mean(1)
    e2 = (2 * (2 * i - M - 1) * xs).sum(1) / (M * (M - 1))
    return e1 - 0.5 * e2


def boot_pct(a, b, st, n=2000, seed=0):
    """% change of mean(b) vs mean(a), resampling whole stations."""
    u, inv = np.unique(st, return_inverse=True); K = len(u)
    sa = np.bincount(inv, a, K); sb = np.bincount(inv, b, K); c = np.bincount(inv, None, K)
    r = np.random.default_rng(seed); j = r.integers(0, K, (n, K))
    pb = 100 * (sb[j].sum(1) / sa[j].sum(1) - 1)
    return 100 * (b.sum() / a.sum() - 1), np.quantile(pb, .025), np.quantile(pb, .975)


def load(name, case):
    z = np.load(B + name + ".npz"); assert list(z["case"]) == list(case), name
    return z["T"].astype(float)


def main(mode, base, arm):
    import rebuild_exp as RE
    h = np.asarray(RE.H, float); cd = pd.read_csv(B + "dev_cases.csv"); k = cd.year.isin([2022, 2023]).to_numpy()
    t = np.load(B + "dev_truth.npz"); assert list(t["case"]) == cd.case.astype(str).tolist()
    y = t["T"].astype(float)[k]; st = cd.station.to_numpy()[k]; lat = cd.lat.to_numpy()[k]
    xa, xb = load(base, cd.case.astype(str))[k], load(arm, cd.case.astype(str))[k]
    print(f"V3 post checks ({mode}): {arm} vs {base} - DEV 2022-23, n {k.sum()}")
    if mode == "lat50":
        m = np.abs(lat) > 50; print(f"cases |lat| > 50: {m.sum()} at {len(np.unique(st[m]))} stations")
        for a0, a1 in ((0, 1000), (1000, 5000), (5000, 12000), (12000, 18000)):
            j = np.flatnonzero((h >= a0) & (h <= a1))
            ca, cb = (np.nanmean(np.stack([crps(x[m][:, :, q], y[m][:, q]) for q in j], 1), 1) for x in (xa, xb))
            ok = np.isfinite(ca) & np.isfinite(cb)
            print("crps T %5.0f-%5.0f m |lat|>50  %+.2f [%+.2f,%+.2f] %%" % (a0, a1, *boot_pct(ca[ok], cb[ok], st[m][ok])))
    elif mode == "tdiff":
        I = lambda z: int(np.flatnonzero(h == z)[0])
        for z0, z1 in ((300, 500), (500, 1000), (1000, 2000)):
            d = lambda x: x[:, :, I(z1)] - x[:, :, I(z0)]
            yd = y[:, I(z1)] - y[:, I(z0)]; ok = np.isfinite(yd)
            ca, cb = crps(d(xa)[ok], yd[ok]), crps(d(xb)[ok], yd[ok])
            print("crps T(%d)-T(%d)  %+.2f [%+.2f,%+.2f] %%" % (z1, z0, *boot_pct(ca, cb, st[ok])))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
