"""V3-16 (2026-12-15): global gust law (T14, data on disk: data/raw/asos_global, ~200 ASOS / METAR sites, sknt + gust).
Target G = max(reported gust, sustained wind) in m/s, Gumbel law of tempest/gust/model.py (location linear, log-scale linear),
input = the observed sustained wind (stands in for the model 10 m wind, as in the US fit). Hourly subsample (first report
per site-hour). Fit 2016-2021, score DEV 2022-23 (never 2024-25). Arms:
  A0  shipped US law models/gust_model.npz 'wind' (MAF / TCS fit, UTC hour, station flag 0), applied as is
  B0  same design refit on the global sites (UTC hour harmonics)
  B1  local solar hour (UTC + lon / 15) and hemisphere-aware season (SH doy + 182.6)
  B2  B1 + per-site gust-factor climatology input (site median of G / ws for ws >= 3 m/s, 2016-2021 only) + abs(lat) / 90
  B3  B2 fitted on half the sites, scored on the other half (unseen-site check; site prior = pooled median)
Score: Gumbel CRPS (99-quantile pinball) and cov90 (5-95 %), site-block bootstrap 400.
Rules (set before, V3_WORKPLAN): B0 must beat A0 (global law needed) with CI < 0; B1 replaces B0 if CRPS lower with
CI < 0; B2 replaces B1 if CRPS lower with CI < 0 and B3 (unseen sites) still beats B1-on-unseen-sites; the chosen arm
must have DEV cov90 in [0.86, 0.94]. Served (opt-in) if the chosen arm passes. CPU, read-only.
  python -I scripts/global/v3_16_gust_global.py ROOT [--max-sites N]"""
import os, sys, glob
R = sys.argv[1]; os.chdir(R)
sys.path[:0] = [R]
import numpy as np
import pandas as pd
from tempest.gust import model as GM
KT = GM.KT
FIT, DEV = range(2016, 2022), range(2022, 2024)
PQ = (np.arange(1, 100) / 100.0)


def load(max_sites=None):
    st = pd.read_csv("data/raw/asos_global/stations.csv").set_index("id")
    rows = []
    sites = sorted(d for d in os.listdir("data/raw/asos_global") if os.path.isdir(os.path.join("data/raw/asos_global", d)))
    for s in sites[:max_sites]:
        if s not in st.index:
            continue
        for y in list(FIT) + list(DEV):
            f = f"data/raw/asos_global/{s}/{y}.csv"
            if not os.path.exists(f):
                continue
            d = pd.read_csv(f, usecols=["valid", "sknt", "gust"], na_values=["M", ""])
            d = d.assign(sknt=pd.to_numeric(d.sknt, errors="coerce"), gust=pd.to_numeric(d.gust, errors="coerce"))
            d = d[np.isfinite(d.sknt.to_numpy(float))]
            if d.empty:
                continue
            t = pd.to_datetime(d.valid, errors="coerce")
            d = d.assign(t=t).dropna(subset=["t"])
            d = d.assign(hr=d.t.dt.floor("h")).drop_duplicates("hr")
            ws = d.sknt.to_numpy() * KT
            gu = d.gust.to_numpy() * KT
            ok = (ws >= 0) & (ws < 60) & (~np.isfinite(gu) | ((gu < 80) & (gu >= ws)))
            g = np.where(np.isfinite(gu), np.maximum(gu, ws), ws)
            rows.append(pd.DataFrame(dict(site=s, t=d.t.to_numpy()[ok], ws=ws[ok], g=g[ok],
                                          lat=st.lat[s], lon=st.lon[s])))
    df = pd.concat(rows, ignore_index=True)
    df["year"] = df.t.dt.year
    return df


def design(df, arm, prior=None):
    doy = df.t.dt.dayofyear.to_numpy().astype(float)
    hu = (df.t.dt.hour + df.t.dt.minute / 60.0).to_numpy()
    ws = df.ws.to_numpy()
    if arm in ("A0", "B0"):
        X = GM.design(ws, doy, hu, station=np.zeros(len(df)) if arm == "A0" else None)
        return X
    hl = (hu + df.lon.to_numpy() / 15.0) % 24.0
    doy = np.where(df.lat.to_numpy() < 0, (doy + 182.6) % 365.25, doy)
    X = GM.design(ws, doy, hl)
    if arm in ("B2", "B3"):
        gf = df.site.map(prior).to_numpy(float)
        X = np.column_stack([X, (gf - 1.3) * ws, gf - 1.3, np.abs(df.lat.to_numpy()) / 90.0])
    return X


def gfit(X, g, l2=1.0):
    """GM.fit with an analytic gradient (the shared fit uses finite differences and stops early at 4e5 rows);
    same objective as GM._nll without the beta clip. Prints convergence."""
    from scipy.optimize import minimize
    k = X.shape[1]

    def f(p):
        mu, lb = X @ p[:k], np.clip(X @ p[k:], -5, 5)
        z = (g - mu) * np.exp(-lb); ez = np.exp(np.minimum(-z, 700.0))
        val = np.sum(lb + z + ez) + l2 * (np.sum(p[1:k] ** 2) + np.sum(p[k + 1:] ** 2))
        dmu = -(1 - ez) * np.exp(-lb); dlb = 1 - z + z * ez
        gr = np.concatenate([X.T @ dmu, X.T @ dlb]); gr[1:k] += 2 * l2 * p[1:k]; gr[k + 1:] += 2 * l2 * p[k + 1:]
        return val, gr
    sd = max(g.std() * np.sqrt(6) / np.pi, 1e-3)
    p0 = np.zeros(2 * k); p0[0], p0[k] = g.mean() - GM.EULER * sd, np.log(sd)
    r = minimize(f, p0, jac=True, method="L-BFGS-B", options=dict(maxiter=5000))
    print(f"    fit k={k}: success {r.success}, nll/n {r.fun / len(g):.4f}, it {r.nit}")
    return dict(theta=r.x[:k], phi=r.x[k:])


def site_prior(df, fallback=None):
    d = df[df.ws >= 3.0]
    p = (d.g / d.ws).groupby(d.site).median()
    return p.to_dict() if fallback is None else p.to_dict(), float(p.median())


def crps_q(mu, beta, y):
    q = mu[:, None] - beta[:, None] * np.log(-np.log(PQ[None]))
    e = y[:, None] - q
    return 2 * np.mean(np.maximum(PQ * e, (PQ - 1) * e), 1)


def cov90(mu, beta, y):
    lo, hi = mu - beta * np.log(-np.log(0.05)), mu - beta * np.log(-np.log(0.95))
    return float(np.mean((y >= lo) & (y <= hi)))


def selfcheck():
    r = np.random.default_rng(0); n = 20000
    mu, beta = np.full(n, 5.0), np.full(n, 1.5)
    y = mu - beta * np.log(-np.log(r.random(n)))
    c_true = crps_q(mu, beta, y).mean(); c_bad = crps_q(mu + 1.0, beta, y).mean()
    assert c_true < c_bad and abs(cov90(mu, beta, y) - 0.90) < 0.01, (c_true, c_bad)
    print("selfcheck ok")


def boot_ratio(cs, cb, site, nb=400):
    us = np.unique(site); idx = {s: np.flatnonzero(site == s) for s in us}
    sa = np.array([cs[idx[s]].sum() for s in us]); sb = np.array([cb[idx[s]].sum() for s in us])
    out = []
    for j in range(nb):
        k = np.random.default_rng(7 + j).integers(0, len(us), len(us))
        out.append(100 * (sa[k].sum() / sb[k].sum() - 1))
    return 100 * (cs.sum() / cb.sum() - 1), np.percentile(out, [2.5, 97.5])


def main():
    selfcheck()
    ms = int(sys.argv[sys.argv.index("--max-sites") + 1]) if "--max-sites" in sys.argv else None
    df = load(ms)
    fit, dev = df[df.year.isin(FIT)], df[df.year.isin(DEV)].reset_index(drop=True)
    print(f"rows fit {len(fit)} dev {len(dev)} sites {df.site.nunique()} (gust reported in {np.mean(df.g > df.ws):.1%})")
    fs = fit.sample(min(len(fit), 400000), random_state=0).reset_index(drop=True)
    prior, pmed = site_prior(fit)
    yd = dev.g.to_numpy(); site = dev.site.to_numpy()
    sc, cv = {}, {}
    us = np.load("models/gust_model.npz")
    m = {"A0": dict(theta=us["wind_theta"], phi=us["wind_phi"])}
    for arm in ("B0", "B1", "B2"):
        m[arm] = gfit(design(fs, arm, prior), fs.g.to_numpy())
    for arm in ("A0", "B0", "B1", "B2"):
        mu, beta = GM.params(m[arm], design(dev, arm, prior))
        sc[arm], cv[arm] = crps_q(mu, beta, yd), cov90(mu, beta, yd)
    # B3: site split (even / odd in sorted order)
    sites = np.array(sorted(df.site.unique())); half = set(sites[::2])
    fa = fs[fs.site.isin(half)]; pa, pam = site_prior(fit[fit.site.isin(half)])
    unseen = ~dev.site.isin(half).to_numpy()
    pr_u = {s: pam for s in sites}                         # unseen sites get the pooled median prior
    m3 = gfit(design(fa, "B2", pa), fa.g.to_numpy())
    m1h = gfit(design(fa, "B1"), fa.g.to_numpy())
    du = dev[unseen].reset_index(drop=True)
    mu3, b3 = GM.params(m3, design(du, "B2", pr_u)); c3 = crps_q(mu3, b3, du.g.to_numpy())
    mu1, b1 = GM.params(m1h, design(du, "B1")); c1u = crps_q(mu1, b1, du.g.to_numpy())
    print("\n== DEV 2022-23 Gumbel CRPS (m/s) and cov90")
    for arm in sc:
        print(f"  {arm}: CRPS {sc[arm].mean():.4f}  cov90 {cv[arm]:.3f}")
    res = {}
    for a, b in (("B0", "A0"), ("B1", "B0"), ("B2", "B1")):
        d, ci = boot_ratio(sc[a], sc[b], site); res[(a, b)] = ci[1] < 0
        print(f"  {a} vs {b}: {d:+.2f} % (CI {ci[0]:+.2f} .. {ci[1]:+.2f})")
    d3, ci3 = boot_ratio(c3, c1u, du.site.to_numpy())
    print(f"  B3 (unseen sites, pooled prior) vs B1-half on the same sites: {d3:+.2f} % (CI {ci3[0]:+.2f} .. {ci3[1]:+.2f}); cov90 {cov90(mu3, b3, du.g.to_numpy()):.3f}")
    # per-latitude band check of the chosen arm
    if not res[("B0", "A0")]:
        print("\nRULE FAIL: global refit does not beat the shipped US law"); return
    chosen = "B0"
    if res[("B1", "B0")]:
        chosen = "B1"
        if res[("B2", "B1")] and ci3[1] < 0:
            chosen = "B2"
    lat = np.abs(dev.lat.to_numpy())
    for lo, hi in ((0, 23.5), (23.5, 45), (45, 90)):
        k = (lat >= lo) & (lat < hi)
        if k.any():
            print(f"  |lat| {lo:4.1f}-{hi:4.1f}: {chosen} vs A0 {100 * (sc[chosen][k].mean() / sc['A0'][k].mean() - 1):+.2f} %, cov90 "
                  f"{np.mean(k)*0 + cov90(*GM.params(m[chosen], design(dev[k], chosen, prior)), yd[k]):.3f} (n {k.sum()})")
    ok = 0.86 <= cv[chosen] <= 0.94
    print(f"\nRULE {'PASS' if ok else 'FAIL (cov90)'}: chosen {chosen} (cov90 {cv[chosen]:.3f})")
    np.savez("data/kit/v3/v3_16_gust_params.npz", **{f"{k}_theta": v["theta"] for k, v in m.items()},
             **{f"{k}_phi": v["phi"] for k, v in m.items()}, chosen=chosen, prior_sites=np.array(list(prior)),
             prior_vals=np.array(list(prior.values())), prior_median=pmed, fit_years="2016-2021")


if __name__ == "__main__":
    main()
