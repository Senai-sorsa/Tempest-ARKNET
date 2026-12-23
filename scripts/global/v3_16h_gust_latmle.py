"""V3-16h (row 0pb): latitude knots on intercept AND log-scale of the served gust law M1c, by joint max likelihood.

V3-16g (0pa) root-solved intercept knots for per-band calibration: calibration fixed (band |calib| <= 0.007) but the
knot shifts were large (-4.8 / +3.9 m/s) and the DEV NLL gain's CI upper (+0.0040) missed the +0.002 bar -> FAIL.
Diagnosis: a mean shift alone is a poor fix if the bands differ in gust spread; root-solving the mean is not NLL-optimal.
M1T keeps M1c fixed and adds hat-weight knot deltas (same knots as 0pa) to theta[0] and phi[0] (6 parameters),
fitted by L-BFGS on the FIT 2016-2021 censored NLL (small ridge 1e-4 on the deltas). M1hT does the same for M1hc on
the fit half of sites; scored on the unseen half.
Rule (fixed before the run, same as 0pa): M1T adopted if DEV NLL vs M1c <= 0 with CI upper < +0.002/row, overall
|calib| < 0.01, max band |calib| < 0.025, AND M1hT on unseen sites beats A0m with NLL CI < 0 and has a lower max band
|calib| than M1hc. Fit <= 2021 only, DEV 2022-23 only.
"""
import os
import sys

import numpy as np

R = sys.argv[1]; os.chdir(R); sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "scripts", "global"))
import v3_16_gust_global as S  # noqa: E402
import v3_16b_gust_censored as B  # noqa: E402
import v3_16d_gust_modelwind as D  # noqa: E402
import v3_16g_gust_latcal as G  # noqa: E402
FIT, DEV = S.FIT, S.DEV
L2 = 1e-4


def aug2(m, dt, dp):
    """model + knot deltas on both theta and phi -> model on the augmented design [X, lat_w]."""
    return dict(theta=np.concatenate([m["theta"], dt]), phi=np.concatenate([m["phi"], dp]))


def latmle(m, X, W, g, cen, thr):
    """L-BFGS over the 2*K knot deltas with the base model fixed; analytic gradient from B.nll_parts."""
    from scipy.optimize import minimize
    K, n = W.shape[1], len(g)
    Xa = np.hstack([X, W])

    def f(q):
        mm = aug2(m, q[:K], q[K:])
        val, dmu, dlb = B.nll_parts(np.concatenate([mm["theta"], mm["phi"]]), Xa, g, cen, thr)
        gr = np.concatenate([W.T @ dmu, W.T @ dlb]) / n + 2 * L2 * q
        return val.mean() + L2 * (q @ q), gr
    r = minimize(f, np.zeros(2 * K), jac=True, method="L-BFGS-B", options=dict(maxiter=300, gtol=1e-9))
    print(f"    latmle: {r.message}, nll/n {r.fun:.5f}, it {r.nit}, |grad| {np.abs(r.jac).max():.1e}")
    return aug2(m, r.x[:K], r.x[K:]), r.x


def selfcheck_latmle():
    rng = np.random.default_rng(5); n = 40000
    lat = rng.uniform(-80, 80, n); a = np.abs(lat)
    tm = np.where(a < 23.5, -0.8, np.where(a < 45, 0.0, 0.7)); tb = np.where(a < 23.5, -0.3, np.where(a < 45, 0.0, 0.3))
    g = 5.0 + tm - 1.5 * np.exp(tb) * np.log(-np.log(rng.random(n))); thr = np.full(n, 6.0); cen = g < thr
    base = dict(theta=np.array([5.0]), phi=np.array([np.log(1.5)]))
    W = G.lat_w(lat)
    m, q = latmle(base, np.ones((n, 1)), W, g, cen, thr)
    Xa = np.hstack([np.ones((n, 1)), W])
    s0 = B.scores(aug2(base, np.zeros(3), np.zeros(3)), Xa, g, cen, thr)[0].mean()
    s1 = B.scores(m, Xa, g, cen, thr)[0].mean()
    assert s1 < s0 - 1e-3, (s0, s1)
    assert q[0] < -0.3 and q[2] > 0.3 and q[3] < 0 and q[5] > 0, q
    # gradient check against finite differences
    from scipy.optimize import approx_fprime
    k = 3
    def fv(qq):
        mm = aug2(base, qq[:k], qq[k:])
        return B.nll_parts(np.concatenate([mm["theta"], mm["phi"]]), Xa[:3000], g[:3000], cen[:3000], thr[:3000])[0].mean()
    q0 = np.array([0.1, -0.2, 0.3, 0.05, -0.1, 0.1])
    mm = aug2(base, q0[:k], q0[k:])
    _, dmu, dlb = B.nll_parts(np.concatenate([mm["theta"], mm["phi"]]), Xa[:3000], g[:3000], cen[:3000], thr[:3000])
    an = np.concatenate([W[:3000].T @ dmu, W[:3000].T @ dlb]) / 3000
    assert np.allclose(an, approx_fprime(q0, fv, 1e-6), atol=1e-4), (an, approx_fprime(q0, fv, 1e-6))
    print("selfcheck ok (latmle)", np.round(q, 3))


def main():
    B.selfcheck(); D.selfcheck_join(); G.selfcheck_latcal(); selfcheck_latmle()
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
    m["M1T"], q1 = latmle(m["M1c"], S.design(fs, "B1"), G.lat_w(fs.lat), *a(fs))
    half = set(np.array(sorted(keep))[::2])          # same half as V3-16d / f / g
    fh = fs[fs.site.isin(half)].reset_index(drop=True)
    m["M1hT"], qh = latmle(m["M1hc"], S.design(fh, "B1"), G.lat_w(fh.lat), *a(fh))
    print(f"  knots {G.KNOTS} deg: M1T d_mu {np.round(q1[:3], 4)} m/s, d_logbeta {np.round(q1[3:], 4)}; "
          f"M1hT d_mu {np.round(qh[:3], 4)}, d_logbeta {np.round(qh[3:], 4)} (FIT {len(fs)} rows)")
    site, dlat = dev.site.to_numpy(), dev.lat.to_numpy()
    XB = S.design(dev, "B1"); XL = np.hstack([XB, G.lat_w(dlat)])
    sc = {"A0m": B.scores(m["A0m"], S.design(dev, "A0"), *a(dev)), "M1c": B.scores(m["M1c"], XB, *a(dev)),
          "M1T": B.scores(m["M1T"], XL, *a(dev))}
    print("\n== DEV 2022-23, model wind input")
    for arm in sc:
        print(f"  {arm}: NLL {sc[arm][0].mean():.4f}  Brier {sc[arm][1].mean():.5f}  calib {sc[arm][2]:+.4f}")
    bc = {"M1c": G.band_cal(m["M1c"], XB, *a(dev), dlat), "M1T": G.band_cal(m["M1T"], XL, *a(dev), dlat)}
    for arm, v in bc.items():
        print(f"  {arm} band calib (0-23.5 / 23.5-45 / 45-90): " + " / ".join(f"{x:+.4f}" for x in v))
    res = {}
    for x, y in (("M1T", "M1c"), ("M1T", "A0m")):
        dn, cn = B.ndiff(sc[x][0], sc[y][0], site); db, cb = B.boot(sc[x][1], sc[y][1], site)
        res[(x, y)] = (dn, cn)
        print(f"  {x} vs {y}: NLL {dn:+.4f}/row (CI {cn[0]:+.4f} .. {cn[1]:+.4f}); Brier {db:+.2f} % (CI {cb[0]:+.2f} .. {cb[1]:+.2f})")
    for y in DEV:
        k = dev.year.to_numpy() == y
        print(f"    {y}: M1T calib {B.scores(m['M1T'], XL[k], *[v[k] for v in a(dev)])[2]:+.4f}")
    du = dev[~dev.site.isin(half)].reset_index(drop=True)
    XBu = S.design(du, "B1"); XLu = np.hstack([XBu, G.lat_w(du.lat)])
    shT = B.scores(m["M1hT"], XLu, *a(du)); s0 = B.scores(m["A0m"], S.design(du, "A0"), *a(du))
    shc = B.scores(m["M1hc"], XBu, *a(du))
    dh, ch = B.ndiff(shT[0], s0[0], du.site.to_numpy())
    dhc, chc = B.ndiff(shT[0], shc[0], du.site.to_numpy())
    bu = {"M1hc": G.band_cal(m["M1hc"], XBu, *a(du), du.lat.to_numpy()),
          "M1hT": G.band_cal(m["M1hT"], XLu, *a(du), du.lat.to_numpy())}
    print(f"  M1hT (unseen sites) vs A0m: NLL {dh:+.4f}/row (CI {ch[0]:+.4f} .. {ch[1]:+.4f}); calib {shT[2]:+.4f}")
    print(f"  M1hT vs M1hc (unseen sites, info): NLL {dhc:+.4f}/row (CI {chc[0]:+.4f} .. {chc[1]:+.4f})")
    for arm, v in bu.items():
        print(f"  {arm} unseen band calib: " + " / ".join(f"{x:+.4f}" for x in v))
    dn, cn = res[("M1T", "M1c")]
    ok = (dn <= 0 and cn[1] < 0.002 and abs(sc["M1T"][2]) < 0.01 and max(map(abs, bc["M1T"])) < 0.025
          and ch[1] < 0 and max(map(abs, bu["M1hT"])) < max(map(abs, bu["M1hc"])))
    chosen = "M1T" if ok else "M1c"
    print(f"\nRULE {'PASS' if ok else 'FAIL'}: chosen {chosen}")
    np.savez("data/kit/v3/v3_16h_gust_params.npz", **{f"{k}_theta": v["theta"] for k, v in m.items()},
             **{f"{k}_phi": v["phi"] for k, v in m.items()}, knots=G.KNOTS, delta=q1, chosen=chosen,
             fit_years="2016-2021", wind="era5-0.25deg-cell")


if __name__ == "__main__":
    main()
