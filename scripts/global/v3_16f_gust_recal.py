"""V3-16f (row 0p7b): FIT-only intercept recalibration of the V3-16d model-wind gust law M1.

V3-16e showed the DEV calibration miss of M1 (-0.013) is not year drift: M1 is already -0.0073 low in-sample on FIT
(the censored MLE weighs gust values and the l2 penalty, not the report rate alone). M1c shifts only the location
intercept theta[0] by delta, solved on FIT 2016-2021 so that mean P(gust reported) equals the FIT report rate.
M1hc does the same for M1h (fit on half the sites) with delta solved on the same half; scored on the unseen half.
Rule (fixed before the run, same as V3-16d/e): M1c adopted if DEV NLL vs A0m CI < 0, Brier CI upper < +1 % vs A0m,
|calib| < 0.01, AND M1hc on unseen sites beats A0m with NLL CI < 0. Fit <= 2021 only, DEV 2022-23 only.
"""
import os
import sys

import numpy as np

R = sys.argv[1]; os.chdir(R); sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "scripts", "global"))
import v3_16_gust_global as S  # noqa: E402
import v3_16b_gust_censored as B  # noqa: E402
import v3_16d_gust_modelwind as D  # noqa: E402
FIT, DEV = S.FIT, S.DEV


def recal(m, X, g, cen, thr):
    """delta on theta[0] so that mean P(report) == observed report rate (monotone in delta: bisection)."""
    from scipy.optimize import brentq
    def f(d):
        mm = dict(theta=m["theta"].copy(), phi=m["phi"]); mm["theta"][0] += d
        return B.scores(mm, X, g, cen, thr)[2]
    d = brentq(f, -3.0, 3.0, xtol=1e-5)
    out = dict(theta=m["theta"].copy(), phi=m["phi"].copy()); out["theta"][0] += d
    return out, d


def selfcheck_recal():
    r = np.random.default_rng(3); n = 20000
    X = np.ones((n, 1)); g = 5.0 - 1.5 * np.log(-np.log(r.random(n))); thr = np.full(n, 7.0); cen = g < thr
    m, d = recal(dict(theta=np.array([4.0]), phi=np.array([np.log(1.5)])), X, g, cen, thr)
    assert abs(B.scores(m, X, g, cen, thr)[2]) < 1e-4 and abs(d - 1.0) < 0.1, d
    print("selfcheck ok (recal)")


def main():
    B.selfcheck(); D.selfcheck_join(); selfcheck_recal()
    df = S.load(None)
    df = df[df.ws < 40].reset_index(drop=True)
    df["rep"] = df.g > df.ws
    fit0 = df[df.year.isin(FIT)]
    share = fit0[fit0.ws >= 5].groupby("site").rep.mean()
    keep = set(share[share >= 0.02].index)
    gx = (fit0.g - fit0.ws)[fit0.rep]
    cs = gx.groupby(fit0.site[fit0.rep]).quantile(0.05).clip(0, 6)
    keep &= set(cs.index)
    df = df[df.site.isin(keep)].reset_index(drop=True)
    df["thr"] = df.ws + df.site.map(cs)
    df["cen"] = ~df.rep
    df = D.era5_join(df)
    keep = set(df.site.unique())
    dm = df.assign(ws=df.mws)
    fit, dev = dm[dm.year.isin(FIT)], dm[dm.year.isin(DEV)].reset_index(drop=True)
    a = lambda d: (d.g.to_numpy(), d.cen.to_numpy(), d.thr.to_numpy())  # noqa: E731
    p16d = np.load("data/kit/v3/v3_16d_gust_params.npz"); us = np.load("models/gust_model.npz")
    m = {"A0m": dict(theta=us["wind_theta"], phi=us["wind_phi"])}
    for k in ("M1", "M1h"):
        m[k] = dict(theta=p16d[f"{k}_theta"], phi=p16d[f"{k}_phi"])
    fs = fit.sample(min(len(fit), 2000000), random_state=2).reset_index(drop=True)
    m["M1c"], d1 = recal(m["M1"], S.design(fs, "B1"), *a(fs))
    half = set(np.array(sorted(keep))[::2])          # same half as V3-16d (sorted sites, every other)
    fh = fs[fs.site.isin(half)].reset_index(drop=True)
    m["M1hc"], dh_ = recal(m["M1h"], S.design(fh, "B1"), *a(fh))
    print(f"  delta M1c {d1:+.4f} m/s, M1hc {dh_:+.4f} m/s (FIT {len(fs)} rows)")
    site = dev.site.to_numpy(); sc = {}
    for arm, X in (("A0m", S.design(dev, "A0")), ("M1", S.design(dev, "B1")), ("M1c", S.design(dev, "B1"))):
        sc[arm] = B.scores(m[arm], X, *a(dev))
    print("\n== DEV 2022-23, model wind input")
    for arm in sc:
        print(f"  {arm}: NLL {sc[arm][0].mean():.4f}  Brier {sc[arm][1].mean():.5f}  calib {sc[arm][2]:+.4f}")
    res = {}
    for x, y in (("M1c", "A0m"), ("M1c", "M1")):
        dn, cn = B.ndiff(sc[x][0], sc[y][0], site); db, cb = B.boot(sc[x][1], sc[y][1], site)
        res[(x, y)] = (cn[1] < 0, cb[1] < 1.0)
        print(f"  {x} vs {y}: NLL {dn:+.4f}/row (CI {cn[0]:+.4f} .. {cn[1]:+.4f}); Brier {db:+.2f} % (CI {cb[0]:+.2f} .. {cb[1]:+.2f})")
    for y in DEV:
        k = dev.year.to_numpy() == y
        dy = dev[k].reset_index(drop=True)
        print(f"    {y}: M1c calib {B.scores(m['M1c'], S.design(dy, 'B1'), *a(dy))[2]:+.4f}")
    du = dev[~dev.site.isin(half)].reset_index(drop=True)
    sh = B.scores(m["M1hc"], S.design(du, "B1"), *a(du)); s0 = B.scores(m["A0m"], S.design(du, "A0"), *a(du))
    dh, ch = B.ndiff(sh[0], s0[0], du.site.to_numpy())
    print(f"  M1hc (unseen sites) vs A0m: NLL {dh:+.4f}/row (CI {ch[0]:+.4f} .. {ch[1]:+.4f}); calib {sh[2]:+.4f} vs {s0[2]:+.4f}")
    lat = np.abs(dev.lat.to_numpy())
    for lo, hi in ((0, 23.5), (23.5, 45), (45, 90)):
        k = (lat >= lo) & (lat < hi)
        if k.any():
            kd = dev[k].reset_index(drop=True)
            print(f"  |lat| {lo:4.1f}-{hi:4.1f}: M1c - A0m NLL {sc['M1c'][0][k].mean() - sc['A0m'][0][k].mean():+.4f}/row,"
                  f" M1c calib {B.scores(m['M1c'], S.design(kd, 'B1'), *a(kd))[2]:+.4f} (n {k.sum()})")
    ok = res[("M1c", "A0m")][0] and res[("M1c", "A0m")][1] and abs(sc["M1c"][2]) < 0.01 and ch[1] < 0
    chosen = "M1c" if ok else "A0m"
    print(f"\nRULE {'PASS' if ok else 'FAIL'}: chosen {chosen}")
    np.savez("data/kit/v3/v3_16f_gust_params.npz", **{f"{k}_theta": v["theta"] for k, v in m.items()},
             **{f"{k}_phi": v["phi"] for k, v in m.items()}, chosen=chosen, delta=d1, fit_years="2016-2021",
             wind="era5-0.25deg-cell")


if __name__ == "__main__":
    main()
