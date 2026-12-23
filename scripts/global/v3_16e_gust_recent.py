"""V3-16e (row 0p7): is the V3-16d calibration miss (M1 calib -0.013 on DEV, rule |calib| < 0.01) year drift?

Same sites, c_site, ERA5 join and model-wind view as V3-16d. Reports
  * gust-report rate per year (FIT 2016-2021, DEV 2022-23) and M1's in-sample FIT calibration;
  * M1r: the B1 law refit on the most recent FIT years 2019-2021 only (closest to DEV), scored on DEV 2022-23.
Rule (fixed before the run, same as V3-16d): M1r is adopted if its DEV NLL beats A0m with site-block CI < 0, Brier is
not worse than A0m (CI upper < +1 %), |calib| < 0.01, AND M1rh (2019-21, half the sites) beats A0m on the unseen half
with NLL CI < 0. Fit <= 2021 only, DEV 2022-23 only; never later years.
"""
import os
import sys

import numpy as np
import pandas as pd

R = sys.argv[1]; os.chdir(R); sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "scripts", "global"))
import v3_16_gust_global as S  # noqa: E402
import v3_16b_gust_censored as B  # noqa: E402
import v3_16d_gust_modelwind as D  # noqa: E402  (its main() is guarded)
FIT, DEV, RECENT = S.FIT, S.DEV, [2019, 2020, 2021]


def main():
    assert max(RECENT) <= 2021 and set(RECENT) <= set(FIT)
    B.selfcheck(); D.selfcheck_join()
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
    print("gust-report rate per year:", " ".join(f"{y}:{r:.2%}" for y, r in dm.groupby("year").rep.mean().items()))
    fit, dev = dm[dm.year.isin(FIT)], dm[dm.year.isin(DEV)].reset_index(drop=True)
    a = lambda d: (d.g.to_numpy(), d.cen.to_numpy(), d.thr.to_numpy())  # noqa: E731
    p16d = np.load("data/kit/v3/v3_16d_gust_params.npz")
    us = np.load("models/gust_model.npz")
    m = {"A0m": dict(theta=us["wind_theta"], phi=us["wind_phi"]), "M1": dict(theta=p16d["M1_theta"], phi=p16d["M1_phi"])}
    fsam = fit.sample(min(len(fit), 1500000), random_state=1).reset_index(drop=True)
    print(f"  M1 in-sample FIT calib {B.scores(m['M1'], S.design(fsam, 'B1'), *a(fsam))[2]:+.4f}")
    for y in FIT:
        fy = fit[fit.year == y]
        fy = fy.sample(min(len(fy), 300000), random_state=0).reset_index(drop=True)
        print(f"    {y}: M1 calib {B.scores(m['M1'], S.design(fy, 'B1'), *a(fy))[2]:+.4f}")
    rec = fit[fit.year.isin(RECENT)]
    fr = rec.sample(min(len(rec), 1500000), random_state=0).reset_index(drop=True)
    st = {"M1": np.r_[m["M1"]["theta"], m["M1"]["phi"]], "us": np.r_[us["wind_theta"][:7], us["wind_phi"][:7]]}
    print(f"  fit M1r on {RECENT} ({len(rec)} rows)"); m["M1r"] = B.cfit(S.design(fr, "B1"), *a(fr), p0=st)
    site = dev.site.to_numpy(); sc = {}
    for arm, X in (("A0m", S.design(dev, "A0")), ("M1", S.design(dev, "B1")), ("M1r", S.design(dev, "B1"))):
        sc[arm] = B.scores(m[arm], X, *a(dev))
    print("\n== DEV 2022-23, model wind input")
    for arm in sc:
        print(f"  {arm}: NLL {sc[arm][0].mean():.4f}  Brier {sc[arm][1].mean():.5f}  calib {sc[arm][2]:+.4f}")
    res = {}
    for x, y in (("M1r", "A0m"), ("M1r", "M1")):
        dn, cn = B.ndiff(sc[x][0], sc[y][0], site); db, cb = B.boot(sc[x][1], sc[y][1], site)
        res[(x, y)] = (cn[1] < 0, cb[1] < 1.0)
        print(f"  {x} vs {y}: NLL {dn:+.4f}/row (CI {cn[0]:+.4f} .. {cn[1]:+.4f}); Brier {db:+.2f} % (CI {cb[0]:+.2f} .. {cb[1]:+.2f})")
    half = set(np.array(sorted(keep))[::2])
    fa = fr[fr.site.isin(half)].reset_index(drop=True)
    print("  fit M1rh on half the sites"); m["M1rh"] = B.cfit(S.design(fa, "B1"), *a(fa), p0=st)
    du = dev[~dev.site.isin(half)].reset_index(drop=True)
    sh = B.scores(m["M1rh"], S.design(du, "B1"), *a(du)); s0 = B.scores(m["A0m"], S.design(du, "A0"), *a(du))
    dh, ch = B.ndiff(sh[0], s0[0], du.site.to_numpy())
    print(f"  M1rh (unseen sites) vs A0m: NLL {dh:+.4f}/row (CI {ch[0]:+.4f} .. {ch[1]:+.4f}); calib {sh[2]:+.4f} vs {s0[2]:+.4f}")
    lat = np.abs(dev.lat.to_numpy())
    for lo, hi in ((0, 23.5), (23.5, 45), (45, 90)):
        k = (lat >= lo) & (lat < hi)
        if k.any():
            print(f"  |lat| {lo:4.1f}-{hi:4.1f}: M1r - A0m NLL {sc['M1r'][0][k].mean() - sc['A0m'][0][k].mean():+.4f}/row (n {k.sum()})")
    ok = res[("M1r", "A0m")][0] and res[("M1r", "A0m")][1] and abs(sc["M1r"][2]) < 0.01 and ch[1] < 0
    chosen = "M1r" if ok else "A0m"
    print(f"\nRULE {'PASS' if ok else 'FAIL'}: chosen {chosen}")
    np.savez("data/kit/v3/v3_16e_gust_params.npz", **{f"{k}_theta": v["theta"] for k, v in m.items()},
             **{f"{k}_phi": v["phi"] for k, v in m.items()}, chosen=chosen, fit_years="2019-2021", wind="era5-0.25deg-cell")


if __name__ == "__main__":
    main()
