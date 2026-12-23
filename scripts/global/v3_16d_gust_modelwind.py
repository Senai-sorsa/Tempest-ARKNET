"""V3-16d: the censored global gust law (V3-16c) refit on the MODEL wind, the input the global paths serve.

Why: C1 (V3-16c) was fitted with the station (METAR) mean wind as input. The global forecast / climate sets hand the gust
law a model wind (grid-cell 10 m wind), not the station wind; feeding a station-wind law a model wind is the W8c mismatch
(US lesson: the shipped US default had to be refit on the model wind, GUST_PHYS_MODEL). Here the input is the ERA5
10 m wind at the site's nearest 0.25 deg cell (data/raw/era5_gust_sites, fetch_v3_gust_era5.py), joined to the METAR
hour (rounded to the nearest hour). The target and its censoring stay the station gust: a no-gust hour means
G < ws_station + c_site (the censoring threshold is a fact of the report, not a predictor).

Fit 2016-2021, score DEV 2022-23 (never later years). Same sites and c_site as V3-16c.

Arms (B1 design: local solar hour, hemisphere-flipped season):
  A0m  shipped US law (models/gust_model.npz, station flag 0) fed the model wind
  C1m  V3-16c C1 parameters fed the model wind (the mismatch)
  M1   censored refit on the model wind
  M2   M1 + ERA5 fg10 columns (fg10, fg10 - ws_model): diagnostic only, fg10 is not in the served global sets
  M1h  M1 refit on half the sites, scored on the other half (vs A0m on the same unseen sites)

Rules (fixed before the run):
  M1 is adopted (opt-in global gust) if its censored NLL beats A0m AND C1m with CI < 0, its Brier is not worse than
  A0m (CI upper < +1 %), |calibration| < 0.01, AND M1h beats A0m on unseen sites with NLL CI < 0.
  M2 is reported only (not servable); if it beats M1 with CI < 0 it is logged as a stage 2 idea (serve a model gust).
Output: data/kit/v3/v3_16d_gust_params.npz (theta/phi per arm, chosen). Nothing shipped reads it.
"""
import os
import sys

import numpy as np
import pandas as pd

R = sys.argv[1]; os.chdir(R); sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "scripts", "global"))
import v3_16_gust_global as S  # noqa: E402
import v3_16b_gust_censored as B  # noqa: E402  (its main() is guarded)
FIT, DEV = S.FIT, S.DEV
E5 = "data/raw/era5_gust_sites"


def era5_join(df):
    """Add mws (ERA5 10 m wind speed at the site cell) and fg (ERA5 fg10) by site and nearest hour; drop rows without."""
    parts = []
    for s in df.site.unique():
        f = os.path.join(E5, f"{s}.npz")
        if not os.path.exists(f):
            continue
        d = np.load(f)
        parts.append(pd.DataFrame(dict(site=s, hr=d["time"].astype("datetime64[ns]"),
                                       mws=np.hypot(d["u10"], d["v10"]).astype(float), fg=d["fg10"].astype(float))))
    e = pd.concat(parts, ignore_index=True)
    df = df.assign(hr=df.t.dt.round("h").to_numpy().astype("datetime64[ns]"))
    out = df.merge(e, on=["site", "hr"], how="inner")
    out = out[np.isfinite(out.mws) & np.isfinite(out.fg)]
    return out.reset_index(drop=True)


def selfcheck_join():
    t = pd.to_datetime(["2016-01-01 00:50", "2016-01-01 02:10"])
    df = pd.DataFrame(dict(site="X", t=t))
    hr = df.t.dt.round("h").to_numpy().astype("datetime64[ns]")
    assert (hr == np.array(["2016-01-01T01", "2016-01-01T02"], "datetime64[ns]")).all()
    print("selfcheck ok (hour join)")


def main():
    B.selfcheck(); selfcheck_join()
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
    n0 = len(df)
    df = era5_join(df)
    keep = set(df.site.unique())
    print(f"kept sites {len(keep)}; rows with ERA5 {len(df)} of {n0}; corr(ws_station, ws_model) {np.corrcoef(df.ws, df.mws)[0, 1]:.3f};"
          f" mean ws station {df.ws.mean():.2f} model {df.mws.mean():.2f} m/s")
    dm = df.assign(ws=df.mws)                              # the model-wind view: design reads .ws
    fit, dev = dm[dm.year.isin(FIT)], dm[dm.year.isin(DEV)].reset_index(drop=True)
    print(f"rows fit {len(fit)} dev {len(dev)}; gust hours dev {dev.rep.mean():.1%}")
    fs = fit.sample(min(len(fit), 1500000), random_state=0).reset_index(drop=True)
    a = lambda d: (d.g.to_numpy(), d.cen.to_numpy(), d.thr.to_numpy())  # noqa: E731

    def x2(d):
        X = S.design(d, "B1"); fg = d.fg.to_numpy()
        return np.column_stack([X, fg, fg - d.ws.to_numpy()])
    us = np.load("models/gust_model.npz"); c = np.load("data/kit/v3/v3_16c_gust_params.npz")
    m = {"A0m": dict(theta=us["wind_theta"], phi=us["wind_phi"]), "C1m": dict(theta=c["C1_theta"], phi=c["C1_phi"])}
    st = {"C1": np.r_[c["C1_theta"], c["C1_phi"]], "us": np.r_[us["wind_theta"][:7], us["wind_phi"][:7]]}
    print("  fit M1"); m["M1"] = B.cfit(S.design(fs, "B1"), *a(fs), p0=st)
    print("  fit M2"); m["M2"] = B.cfit(x2(fs), *a(fs), p0=dict(st, M1=np.r_[m["M1"]["theta"], m["M1"]["phi"]]))
    site = dev.site.to_numpy(); sc = {}
    for arm, X in (("A0m", S.design(dev, "A0")), ("C1m", S.design(dev, "B1")), ("M1", S.design(dev, "B1")), ("M2", x2(dev))):
        sc[arm] = B.scores(m[arm], X, *a(dev))
    print("\n== DEV 2022-23, model wind input: censored NLL / row, Brier (gust reported), calibration")
    for arm in sc:
        print(f"  {arm}: NLL {sc[arm][0].mean():.4f}  Brier {sc[arm][1].mean():.5f}  calib {sc[arm][2]:+.4f}")
    res = {}
    for x, y in (("M1", "A0m"), ("M1", "C1m"), ("C1m", "A0m"), ("M2", "M1")):
        dn, cn = B.ndiff(sc[x][0], sc[y][0], site); db, cb = B.boot(sc[x][1], sc[y][1], site)
        res[(x, y)] = (cn[1] < 0, cb[1] < 1.0)
        print(f"  {x} vs {y}: NLL {dn:+.4f}/row (CI {cn[0]:+.4f} .. {cn[1]:+.4f}); Brier {db:+.2f} % (CI {cb[0]:+.2f} .. {cb[1]:+.2f})")
    sites = np.array(sorted(keep)); half = set(sites[::2])
    fa = fs[fs.site.isin(half)].reset_index(drop=True)
    print("  fit M1h on half the sites"); m["M1h"] = B.cfit(S.design(fa, "B1"), *a(fa), p0=st)
    du = dev[~dev.site.isin(half)].reset_index(drop=True)
    sh = B.scores(m["M1h"], S.design(du, "B1"), *a(du)); s0 = B.scores(m["A0m"], S.design(du, "A0"), *a(du))
    dh, ch = B.ndiff(sh[0], s0[0], du.site.to_numpy())
    print(f"  M1h (unseen sites) vs A0m: NLL {dh:+.4f}/row (CI {ch[0]:+.4f} .. {ch[1]:+.4f}); calib {sh[2]:+.4f} vs {s0[2]:+.4f}")
    lat = np.abs(dev.lat.to_numpy())
    for lo, hi in ((0, 23.5), (23.5, 45), (45, 90)):
        k = (lat >= lo) & (lat < hi)
        if k.any():
            print(f"  |lat| {lo:4.1f}-{hi:4.1f}: M1 - A0m NLL {sc['M1'][0][k].mean() - sc['A0m'][0][k].mean():+.4f}/row (n {k.sum()}, sites {len(np.unique(site[k]))})")
    ok = (res[("M1", "A0m")][0] and res[("M1", "C1m")][0] and res[("M1", "A0m")][1] and abs(sc["M1"][2]) < 0.01 and ch[1] < 0)
    chosen = "M1" if ok else "A0m"
    print(f"\nRULE {'PASS' if ok else 'FAIL'}: chosen {chosen}; M2 vs M1 NLL CI<0: {res[('M2', 'M1')][0]} (diagnostic)")
    np.savez("data/kit/v3/v3_16d_gust_params.npz", **{f"{k}_theta": v["theta"] for k, v in m.items()},
             **{f"{k}_phi": v["phi"] for k, v in m.items()}, chosen=chosen, fit_years="2016-2021", wind="era5-0.25deg-cell")


if __name__ == "__main__":
    main()
