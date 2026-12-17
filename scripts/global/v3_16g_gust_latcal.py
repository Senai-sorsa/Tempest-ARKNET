"""V3-16g (row 0pa): latitude-varying intercept recalibration of the served global gust law M1c (V3-16f).

V3-16f left a band calibration miss on DEV: tropics +0.053, mid -0.002, high -0.048 (P(report) minus observed).
M1L adds to theta[0] a piecewise-linear delta(|lat|) through knots at the band centres KNOTS (held flat outside),
the three knot values solved on FIT 2016-2021 so that each band's mean P(report) equals its FIT report rate.
M1hL does the same for M1hc on the fit half of the sites; scored on the unseen half.
Rule (fixed before the run): M1L adopted if DEV NLL vs M1c <= 0 with CI upper < +0.002/row, overall |calib| < 0.01,
max band |calib| < 0.025, AND M1hL on unseen sites beats A0m with NLL CI < 0 and has a lower max band |calib| than M1hc.
Fit <= 2021 only, DEV 2022-23 only.
"""
import os
import sys

import numpy as np

R = sys.argv[1]; os.chdir(R); sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "scripts", "global"))
import v3_16_gust_global as S  # noqa: E402
import v3_16b_gust_censored as B  # noqa: E402
import v3_16d_gust_modelwind as D  # noqa: E402
FIT, DEV = S.FIT, S.DEV
KNOTS = np.array([11.75, 34.25, 67.5])            # band centres of |lat| 0-23.5 / 23.5-45 / 45-90
BANDS = ((0.0, 23.5), (23.5, 45.0), (45.0, 90.01))


def lat_w(lat):
    """(n, 3) hat weights: delta(|lat|) = lat_w @ knot_values (linear between knots, flat outside)."""
    a = np.clip(np.abs(np.asarray(lat, float)), KNOTS[0], KNOTS[-1])
    w = np.zeros((len(a), len(KNOTS)))
    j = np.clip(np.searchsorted(KNOTS, a, side="right") - 1, 0, len(KNOTS) - 2)
    f = (a - KNOTS[j]) / (KNOTS[j + 1] - KNOTS[j])
    w[np.arange(len(a)), j] = 1 - f
    w[np.arange(len(a)), j + 1] = f
    return w


def aug(m, d):
    """model + knot deltas -> model on the augmented design [X, lat_w] (phi gets zeros)."""
    return dict(theta=np.concatenate([m["theta"], d]), phi=np.concatenate([m["phi"], np.zeros(len(d))]))


def band_masks(lat):
    a = np.abs(np.asarray(lat, float))
    return [(a >= lo) & (a < hi) for lo, hi in BANDS]


def latcal(m, X, W, g, cen, thr, lat, sweeps=6):
    """Gauss-Seidel: per band, brentq on that knot so the band's calibration is 0; a few sweeps (bands couple weakly)."""
    from scipy.optimize import brentq
    Xa, d, ks = np.hstack([X, W]), np.zeros(len(KNOTS)), band_masks(lat)
    for _ in range(sweeps):
        for b, k in enumerate(ks):
            if not k.any():
                continue
            def f(x, b=b, k=k):
                dd = d.copy(); dd[b] = x
                return B.scores(aug(m, dd), Xa[k], g[k], cen[k], thr[k])[2]
            lo, hi = -4.0, 4.0
            while f(lo) * f(hi) > 0 and hi < 40:           # widen the bracket (a band far off the pooled intercept)
                lo, hi = 2 * lo, 2 * hi
            if f(lo) * f(hi) > 0:
                print(f"    latcal band {b}: no root in [{lo}, {hi}]: f {f(lo):+.4f} / {f(hi):+.4f}, n {int(k.sum())}; knot left 0")
                continue
            d[b] = brentq(f, lo, hi, xtol=1e-5)
    return aug(m, d), d


def selfcheck_latcal():
    r = np.random.default_rng(4); n = 30000
    lat = r.uniform(-80, 80, n); true = np.where(np.abs(lat) < 23.5, -0.8, np.where(np.abs(lat) < 45, 0.0, 0.7))
    g = 5.0 + true - 1.5 * np.log(-np.log(r.random(n))); thr = np.full(n, 7.0); cen = g < thr
    m, d = latcal(dict(theta=np.array([5.0]), phi=np.array([np.log(1.5)])), np.ones((n, 1)), lat_w(lat), g, cen, thr, lat)
    Xa = np.hstack([np.ones((n, 1)), lat_w(lat)])
    for k in band_masks(lat):
        assert abs(B.scores(m, Xa[k], g[k], cen[k], thr[k])[2]) < 2e-3
    assert d[0] < -0.3 and d[2] > 0.3, d
    w = lat_w(np.array([0.0, 11.75, 23.0, 34.25, 90.0]))
    assert np.allclose(w.sum(1), 1) and w[0, 0] == 1 and w[1, 0] == 1 and w[3, 1] == 1 and w[4, 2] == 1
    print("selfcheck ok (latcal)", np.round(d, 3))


def band_cal(m, Xa, g, cen, thr, lat):
    return [B.scores(m, Xa[k], g[k], cen[k], thr[k])[2] for k in band_masks(lat)]


def main():
    B.selfcheck(); D.selfcheck_join(); selfcheck_latcal()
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
    p16f = np.load("data/kit/v3/v3_16f_gust_params.npz"); us = np.load("models/gust_model.npz")
    m = {"A0m": dict(theta=us["wind_theta"], phi=us["wind_phi"])}
    for k in ("M1c", "M1hc"):
        m[k] = dict(theta=p16f[f"{k}_theta"], phi=p16f[f"{k}_phi"])
    fs = fit.sample(min(len(fit), 2000000), random_state=2).reset_index(drop=True)
    m["M1L"], d1 = latcal(m["M1c"], S.design(fs, "B1"), lat_w(fs.lat), *a(fs), fs.lat.to_numpy())
    half = set(np.array(sorted(keep))[::2])          # same half as V3-16d / f
    fh = fs[fs.site.isin(half)].reset_index(drop=True)
    m["M1hL"], dh_ = latcal(m["M1hc"], S.design(fh, "B1"), lat_w(fh.lat), *a(fh), fh.lat.to_numpy())
    print(f"  knots {KNOTS} deg: M1L delta {np.round(d1, 4)}, M1hL {np.round(dh_, 4)} m/s (FIT {len(fs)} rows)")
    site, dlat = dev.site.to_numpy(), dev.lat.to_numpy()
    XB = S.design(dev, "B1"); XL = np.hstack([XB, lat_w(dlat)])
    sc = {"A0m": B.scores(m["A0m"], S.design(dev, "A0"), *a(dev)), "M1c": B.scores(m["M1c"], XB, *a(dev)),
          "M1L": B.scores(m["M1L"], XL, *a(dev))}
    print("\n== DEV 2022-23, model wind input")
    for arm in sc:
        print(f"  {arm}: NLL {sc[arm][0].mean():.4f}  Brier {sc[arm][1].mean():.5f}  calib {sc[arm][2]:+.4f}")
    bc = {"M1c": band_cal(m["M1c"], XB, *a(dev), dlat), "M1L": band_cal(m["M1L"], XL, *a(dev), dlat)}
    for arm, v in bc.items():
        print(f"  {arm} band calib (0-23.5 / 23.5-45 / 45-90): " + " / ".join(f"{x:+.4f}" for x in v))
    res = {}
    for x, y in (("M1L", "M1c"), ("M1L", "A0m")):
        dn, cn = B.ndiff(sc[x][0], sc[y][0], site); db, cb = B.boot(sc[x][1], sc[y][1], site)
        res[(x, y)] = (dn, cn)
        print(f"  {x} vs {y}: NLL {dn:+.4f}/row (CI {cn[0]:+.4f} .. {cn[1]:+.4f}); Brier {db:+.2f} % (CI {cb[0]:+.2f} .. {cb[1]:+.2f})")
    for y in DEV:
        k = dev.year.to_numpy() == y
        print(f"    {y}: M1L calib {B.scores(m['M1L'], XL[k], *[v[k] for v in a(dev)])[2]:+.4f}")
    du = dev[~dev.site.isin(half)].reset_index(drop=True)
    XBu = S.design(du, "B1"); XLu = np.hstack([XBu, lat_w(du.lat)])
    shL = B.scores(m["M1hL"], XLu, *a(du)); s0 = B.scores(m["A0m"], S.design(du, "A0"), *a(du))
    dh, ch = B.ndiff(shL[0], s0[0], du.site.to_numpy())
    bu = {"M1hc": band_cal(m["M1hc"], XBu, *a(du), du.lat.to_numpy()), "M1hL": band_cal(m["M1hL"], XLu, *a(du), du.lat.to_numpy())}
    print(f"  M1hL (unseen sites) vs A0m: NLL {dh:+.4f}/row (CI {ch[0]:+.4f} .. {ch[1]:+.4f}); calib {shL[2]:+.4f}")
    for arm, v in bu.items():
        print(f"  {arm} unseen band calib: " + " / ".join(f"{x:+.4f}" for x in v))
    dn, cn = res[("M1L", "M1c")]
    ok = (dn <= 0 and cn[1] < 0.002 and abs(sc["M1L"][2]) < 0.01 and max(map(abs, bc["M1L"])) < 0.025
          and ch[1] < 0 and max(map(abs, bu["M1hL"])) < max(map(abs, bu["M1hc"])))
    chosen = "M1L" if ok else "M1c"
    print(f"\nRULE {'PASS' if ok else 'FAIL'}: chosen {chosen}")
    np.savez("data/kit/v3/v3_16g_gust_params.npz", **{f"{k}_theta": v["theta"] for k, v in m.items()},
             **{f"{k}_phi": v["phi"] for k, v in m.items()}, knots=KNOTS, delta=d1, chosen=chosen,
             fit_years="2016-2021", wind="era5-0.25deg-cell")


if __name__ == "__main__":
    main()
