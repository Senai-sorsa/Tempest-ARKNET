"""V3-16i (row 0pc): hybrid of 0pb and 0pa - latitude knots on log-scale and intercept by MLE (V3-16h), then the
intercept knots root-solved per band on FIT so each band's FIT calibration is 0 (the V3-16g step).

0pb (M1H) gained NLL vs M1c (-0.0121/row, CI upper -0.0022) but DEV overall calib -0.0136 missed |calib| < 0.01;
0pa fixed calibration but its NLL CI upper missed. M1H = M1H with the intercept knots re-solved by G.latcal.
Rule (fixed before the run, same as 0pa / 0pb): M1H adopted if DEV NLL vs M1c <= 0 with CI upper < +0.002/row,
overall |calib| < 0.01, max band |calib| < 0.025, AND M1hH on unseen sites beats A0m with NLL CI < 0 and has a lower
max band |calib| than M1hc. Fit <= 2021 only, DEV 2022-23 only.
"""
import os
import sys

import numpy as np

R = sys.argv[1]; os.chdir(R); sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "scripts", "global"))
import v3_16_gust_global as S  # noqa: E402
import v3_16b_gust_censored as B  # noqa: E402
import v3_16d_gust_modelwind as D  # noqa: E402
import v3_16g_gust_latcal as G  # noqa: E402
import v3_16h_gust_latmle as H  # noqa: E402
FIT, DEV = S.FIT, S.DEV


def hybrid(m, X, W, g, cen, thr, lat):
    """MLE knots (intercept + log-scale), then intercept knots re-solved per band; returns model on [X, W]."""
    mt, q = H.latmle(m, X, W, g, cen, thr)
    mc, d = G.latcal(mt, np.hstack([X, W]), W, g, cen, thr, lat)    # design [X, W, W]: merge the extra deltas
    K = W.shape[1]
    th = mc["theta"][:-K].copy(); th[-K:] += d
    return dict(theta=th, phi=mt["phi"]), np.concatenate([q[:K] + d, q[K:]])


def selfcheck_hybrid():
    rng = np.random.default_rng(6); n = 40000
    lat = rng.uniform(-80, 80, n); a = np.abs(lat)
    tm = np.where(a < 23.5, -0.8, np.where(a < 45, 0.0, 0.7)); tb = np.where(a < 23.5, -0.3, np.where(a < 45, 0.0, 0.3))
    g = 5.0 + tm - 1.5 * np.exp(tb) * np.log(-np.log(rng.random(n))); thr = np.full(n, 6.0); cen = g < thr
    W = G.lat_w(lat); X = np.ones((n, 1))
    m, q = hybrid(dict(theta=np.array([5.0]), phi=np.array([np.log(1.5)])), X, W, g, cen, thr, lat)
    Xa = np.hstack([X, W])
    assert len(m["theta"]) == 4 and len(m["phi"]) == 4
    for k in G.band_masks(lat):
        assert abs(B.scores(m, Xa[k], g[k], cen[k], thr[k])[2]) < 2e-3
    assert q[0] < -0.3 and q[2] > 0.3 and q[3] < 0 and q[5] > 0, q
    print("selfcheck ok (hybrid)", np.round(q, 3))


def main():
    B.selfcheck(); D.selfcheck_join(); G.selfcheck_latcal(); H.selfcheck_latmle(); selfcheck_hybrid()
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
    m["M1H"], q1 = hybrid(m["M1c"], S.design(fs, "B1"), G.lat_w(fs.lat), *a(fs), fs.lat.to_numpy())
    half = set(np.array(sorted(keep))[::2])          # same half as V3-16d / f / g
    fh = fs[fs.site.isin(half)].reset_index(drop=True)
    m["M1hH"], qh = hybrid(m["M1hc"], S.design(fh, "B1"), G.lat_w(fh.lat), *a(fh), fh.lat.to_numpy())
    print(f"  knots {G.KNOTS} deg: M1H d_mu {np.round(q1[:3], 4)} m/s, d_logbeta {np.round(q1[3:], 4)}; "
          f"M1hH d_mu {np.round(qh[:3], 4)}, d_logbeta {np.round(qh[3:], 4)} (FIT {len(fs)} rows)")
    site, dlat = dev.site.to_numpy(), dev.lat.to_numpy()
    XB = S.design(dev, "B1"); XL = np.hstack([XB, G.lat_w(dlat)])
    sc = {"A0m": B.scores(m["A0m"], S.design(dev, "A0"), *a(dev)), "M1c": B.scores(m["M1c"], XB, *a(dev)),
          "M1H": B.scores(m["M1H"], XL, *a(dev))}
    print("\n== DEV 2022-23, model wind input")
    for arm in sc:
        print(f"  {arm}: NLL {sc[arm][0].mean():.4f}  Brier {sc[arm][1].mean():.5f}  calib {sc[arm][2]:+.4f}")
    bc = {"M1c": G.band_cal(m["M1c"], XB, *a(dev), dlat), "M1H": G.band_cal(m["M1H"], XL, *a(dev), dlat)}
    for arm, v in bc.items():
        print(f"  {arm} band calib (0-23.5 / 23.5-45 / 45-90): " + " / ".join(f"{x:+.4f}" for x in v))
    res = {}
    for x, y in (("M1H", "M1c"), ("M1H", "A0m")):
        dn, cn = B.ndiff(sc[x][0], sc[y][0], site); db, cb = B.boot(sc[x][1], sc[y][1], site)
        res[(x, y)] = (dn, cn)
        print(f"  {x} vs {y}: NLL {dn:+.4f}/row (CI {cn[0]:+.4f} .. {cn[1]:+.4f}); Brier {db:+.2f} % (CI {cb[0]:+.2f} .. {cb[1]:+.2f})")
    for y in DEV:
        k = dev.year.to_numpy() == y
        print(f"    {y}: M1H calib {B.scores(m['M1H'], XL[k], *[v[k] for v in a(dev)])[2]:+.4f}")
    du = dev[~dev.site.isin(half)].reset_index(drop=True)
    XBu = S.design(du, "B1"); XLu = np.hstack([XBu, G.lat_w(du.lat)])
    shH = B.scores(m["M1hH"], XLu, *a(du)); s0 = B.scores(m["A0m"], S.design(du, "A0"), *a(du))
    shc = B.scores(m["M1hc"], XBu, *a(du))
    dh, ch = B.ndiff(shH[0], s0[0], du.site.to_numpy())
    dhc, chc = B.ndiff(shH[0], shc[0], du.site.to_numpy())
    bu = {"M1hc": G.band_cal(m["M1hc"], XBu, *a(du), du.lat.to_numpy()),
          "M1hH": G.band_cal(m["M1hH"], XLu, *a(du), du.lat.to_numpy())}
    print(f"  M1hH (unseen sites) vs A0m: NLL {dh:+.4f}/row (CI {ch[0]:+.4f} .. {ch[1]:+.4f}); calib {shH[2]:+.4f}")
    print(f"  M1hH vs M1hc (unseen sites, info): NLL {dhc:+.4f}/row (CI {chc[0]:+.4f} .. {chc[1]:+.4f})")
    for arm, v in bu.items():
        print(f"  {arm} unseen band calib: " + " / ".join(f"{x:+.4f}" for x in v))
    dn, cn = res[("M1H", "M1c")]
    ok = (dn <= 0 and cn[1] < 0.002 and abs(sc["M1H"][2]) < 0.01 and max(map(abs, bc["M1H"])) < 0.025
          and ch[1] < 0 and max(map(abs, bu["M1hH"])) < max(map(abs, bu["M1hc"])))
    chosen = "M1H" if ok else "M1c"
    print(f"\nRULE {'PASS' if ok else 'FAIL'}: chosen {chosen}")
    np.savez("data/kit/v3/v3_16i_gust_params.npz", **{f"{k}_theta": v["theta"] for k, v in m.items()},
             **{f"{k}_phi": v["phi"] for k, v in m.items()}, knots=G.KNOTS, delta=q1, chosen=chosen,
             fit_years="2016-2021", wind="era5-0.25deg-cell")


if __name__ == "__main__":
    main()
