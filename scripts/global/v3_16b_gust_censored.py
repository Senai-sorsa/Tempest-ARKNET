"""V3-16b: global gust law with a censored likelihood (follow-up to V3-16, whose naive target broke).

Why V3-16 broke: outside the US most METARs carry a gust group only when the gust beats the mean wind by about
10 kt (WMO rule), and a third of the 198 sites never report one. V3-16 took G = max(gust, ws), so a no-gust hour
became a point mass G = ws, the Gumbel scale collapsed onto its clip and every refit scored worse than the
shipped US law. Here a no-gust hour means only "G < ws + c_site" (right-censored), where c_site = the 5th
percentile of (gust - ws) over the site's reported gusts in the fit years (clipped to 0..6 m/s).

Data: data/raw/asos_global (loader of v3_16_gust_global). Fit 2016-2021, score DEV 2022-23; never later years.
Sites kept: those that report gusts (share of gust hours at ws >= 5 m/s >= 2 % in the fit years); rows ws < 40 m/s.

Arms (design from v3_16):
  A0  shipped US law (models/gust_model.npz, station flag 0), as is
  N1  B1 design (local solar hour, hemisphere-flipped season), naive G = max(gust, ws) fit on the kept sites
      (fits use a per-row mean objective with tight tolerances; the first 16b run used a raw sum and stopped early)
  C1  B1 design, censored fit
  C2  C1 + site gust-factor prior + |lat| (B2 design; sites without a prior get the pooled median)
  C3  C2 refit on half the sites, scored on the other half with the pooled-median prior (vs C1 refit on the same half)

Scores on DEV rows of the kept sites (site-block bootstrap, 400 draws):
  primary   censored NLL per row (exact Gumbel density for gust hours, log F(ws + c_site) for no-gust hours)
  secondary Brier score of the event "a gust is reported" = P(G >= ws + c_site); calibration = mean P - observed freq

Rules (fixed before the run):
  C1 is adopted over A0 if its censored NLL beats A0 with CI < 0 AND its Brier is not worse (CI upper < +1 %)
  AND |calibration| < 0.01.
  C2 replaces C1 if its NLL beats C1 with CI < 0 and C3 beats C1-half on unseen sites with CI < 0.
  N1 is reported only to show the size of the censoring effect.
Output: data/kit/v3/v3_16c_gust_params.npz (run c; run b = v3_16b_gust_params.npz, stalled fits) (theta/phi per arm, chosen arm, c_site, priors). Opt-in only;
nothing in the shipped forecast reads it.
"""
import os
import sys

import numpy as np
import pandas as pd

R = sys.argv[1]; os.chdir(R); sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "scripts", "global"))
import v3_16_gust_global as S  # noqa: E402  (its main() is guarded)
GM = S.GM
FIT, DEV = S.FIT, S.DEV
LB = (-5.0, 5.0)


def nll_parts(p, X, g, cen, thr):
    """Censored Gumbel NLL and gradient. cen=True rows: G < thr (NLL = exp(-z), z = (thr - mu)/beta);
    cen=False rows: exact density at g. Gradient is zero for the log-scale where the clip is active."""
    k = X.shape[1]
    mu, lraw = X @ p[:k], X @ p[k:]
    lb = np.clip(lraw, *LB); act = (lraw > LB[0]) & (lraw < LB[1])
    ib = np.exp(-lb)
    y = np.where(cen, thr, g)
    z = (y - mu) * ib; ez = np.exp(np.minimum(-z, 700.0))
    val = np.where(cen, ez, lb + z + ez)
    dmu = np.where(cen, ez * ib, (ez - 1.0) * ib)
    dlb = np.where(cen, z * ez, 1.0 - z + z * ez) * act
    return val, dmu, dlb


def cfit(X, g, cen, thr, l2=1.0, p0=None):
    """p0: optional dict name -> full parameter vector [theta, phi] of any length (truncated / zero-padded) as extra starts."""
    """censored Gumbel MLE. Columns 1.. of X are standardised for the fit (column 0 must be the intercept) and the
    coefficients mapped back, because raw columns (ws up to 40 m/s next to unit harmonics) left L-BFGS stalled."""
    from scipy.optimize import minimize
    k, n = X.shape[1], len(g)
    if not np.allclose(X[:, 0], 1.0):
        raise ValueError("column 0 of the design must be the intercept")
    m_, s_ = X[:, 1:].mean(0), X[:, 1:].std(0)
    s_ = np.where(s_ > 1e-9, s_, 1.0)
    Xs = X.copy(); Xs[:, 1:] = (X[:, 1:] - m_) / s_

    def to_s(c):   # original -> standardised coefficients
        cs = c.copy(); cs[1:] = c[1:] * s_; cs[0] = c[0] + np.sum(c[1:] * m_); return cs

    def to_o(c):
        co = c.copy(); co[1:] = c[1:] / s_; co[0] = c[0] - np.sum(co[1:] * m_); return co

    def f(p):  # per-row mean objective (a raw sum over ~1e6 rows trips the relative-reduction stop)
        val, dmu, dlb = nll_parts(p, Xs, g, cen, thr)
        gr = np.concatenate([Xs.T @ dmu, Xs.T @ dlb]); gr[1:k] += 2 * l2 * p[1:k]; gr[k + 1:] += 2 * l2 * p[k + 1:]
        return (val.sum() + l2 * (np.sum(p[1:k] ** 2) + np.sum(p[k + 1:] ** 2))) / n, gr / n
    starts = []                                             # multi-start: a single default start stalled at a flat spot
    th = np.linalg.lstsq(Xs, g, rcond=None)[0]; q = np.zeros(2 * k); q[:k] = th
    q[k] = np.log(max((g - Xs @ th).std() * np.sqrt(6) / np.pi, 0.3)); starts.append(("ols", q))
    for nm, c in ((p0 or {}).items() if isinstance(p0, dict) else ()):
        q = np.zeros(2 * k); kk = min(k, len(c) // 2)
        q[:kk], q[k:k + kk] = c[:kk], c[len(c) // 2:len(c) // 2 + kk]
        starts.append((nm, np.concatenate([to_s(q[:k]), to_s(q[k:])])))
    best = None
    for nm, q0 in starts:
        r = minimize(f, q0, jac=True, method="L-BFGS-B", options=dict(maxiter=5000, ftol=1e-14, gtol=1e-8, maxcor=30))
        print(f"    cfit k={k} start {nm}: {r.message}, nll/n {r.fun:.4f}, it {r.nit}, |grad| {np.linalg.norm(r.jac):.1e}", flush=True)
        if best is None or r.fun < best.fun:
            best = r
    return dict(theta=to_o(best.x[:k]), phi=to_o(best.x[k:]))


def scores(m, X, g, cen, thr):
    p = np.concatenate([m["theta"], m["phi"]])
    val, _, _ = nll_parts(p, X, g, cen, thr)
    mu, beta = GM.params(m, X)
    pe = 1.0 - np.exp(-np.exp(-(thr - mu) / beta))      # P(G >= thr) = P(gust reported)
    ev = (~cen).astype(float)
    return val, (pe - ev) ** 2, float(pe.mean() - ev.mean())


def selfcheck():
    r = np.random.default_rng(0); n, k = 3000, 3
    X = np.column_stack([np.ones(n), r.normal(size=(n, k - 1))])
    g = 4 + X[:, 1] - 1.5 * np.log(-np.log(r.random(n))); thr = 5.0 + 0 * g; cen = g < thr
    p = r.normal(scale=0.3, size=2 * k); p[k] = 0.3
    def tot(q):
        return nll_parts(q, X, g, cen, thr)[0].sum()
    _, dmu, dlb = nll_parts(p, X, g, cen, thr); ga = np.concatenate([X.T @ dmu, X.T @ dlb])
    gn = np.array([(tot(p + e) - tot(p - e)) / 2e-6 for e in np.eye(2 * k) * 1e-6])
    assert np.allclose(ga, gn, rtol=1e-4, atol=1e-3), (ga, gn)
    # censored fit recovers mu/beta from data censored at thr
    gt = 5.0 - 1.5 * np.log(-np.log(r.random(40000))); th = np.full(gt.size, 6.0); c = gt < th
    m = cfit(np.ones((gt.size, 1)), np.where(c, th, gt), c, th, l2=0.0)
    assert abs(m["theta"][0] - 5.0) < 0.1 and abs(np.exp(m["phi"][0]) - 1.5) < 0.1, m
    print("selfcheck ok (gradient, censored recovery)")


def boot(a, b, site, nb=400):
    us = np.unique(site); idx = {s: np.flatnonzero(site == s) for s in us}
    sa = np.array([a[idx[s]].sum() for s in us]); sb = np.array([b[idx[s]].sum() for s in us])
    out = []
    for j in range(nb):
        k = np.random.default_rng(7 + j).integers(0, len(us), len(us))
        out.append(100 * (sa[k].sum() / abs(sb[k].sum()) - np.sign(sb[k].sum())))
    return 100 * (a.sum() / abs(b.sum()) - np.sign(b.sum())), np.percentile(out, [2.5, 97.5])


def ndiff(a, b, site, nb=400):
    """Mean difference per row (a - b) with site-block CI; used for the NLL, which can be negative."""
    us = np.unique(site); idx = {s: np.flatnonzero(site == s) for s in us}
    da = np.array([(a[idx[s]] - b[idx[s]]).sum() for s in us]); na = np.array([len(idx[s]) for s in us])
    out = []
    for j in range(nb):
        k = np.random.default_rng(7 + j).integers(0, len(us), len(us))
        out.append(da[k].sum() / na[k].sum())
    return da.sum() / na.sum(), np.percentile(out, [2.5, 97.5])


def main():
    selfcheck()
    df = S.load(None)
    df = df[df.ws < 40].reset_index(drop=True)
    df["rep"] = df.g > df.ws
    fit0 = df[df.year.isin(FIT)]
    w5 = fit0[fit0.ws >= 5]
    share = w5.groupby("site").rep.mean()
    keep = set(share[share >= 0.02].index)
    gx = (fit0.g - fit0.ws)[fit0.rep]
    cs = gx.groupby(fit0.site[fit0.rep]).quantile(0.05).clip(0, 6)
    keep &= set(cs.index)
    print(f"sites {df.site.nunique()} -> kept {len(keep)} (gust share at ws>=5 >= 2 %); c_site median {cs[list(keep)].median():.2f} m/s")
    df = df[df.site.isin(keep)].reset_index(drop=True)
    df["thr"] = df.ws + df.site.map(cs)
    df["cen"] = ~df.rep
    # a reported gust below the site threshold is kept as exact (it is information, not censored)
    fit, dev = df[df.year.isin(FIT)], df[df.year.isin(DEV)].reset_index(drop=True)
    print(f"rows fit {len(fit)} dev {len(dev)}; gust hours fit {fit.rep.mean():.1%} dev {dev.rep.mean():.1%}")
    fs = fit.sample(min(len(fit), 1500000), random_state=0).reset_index(drop=True)
    prior, pmed = S.site_prior(fit)
    prior = {s: prior.get(s, pmed) for s in keep}
    a = lambda d: (d.g.to_numpy(), d.cen.to_numpy(), d.thr.to_numpy())  # noqa: E731
    us = np.load("models/gust_model.npz")
    m = {"A0": dict(theta=us["wind_theta"], phi=us["wind_phi"])}
    nocen = np.zeros(len(fs), bool)
    th7 = lambda c: c[:7]  # noqa: E731  (US law: 7 shared columns + station flag)
    st = {"us": np.r_[th7(m["A0"]["theta"]), th7(m["A0"]["phi"])]}
    print("  fit N1 (naive)"); m["N1"] = cfit(S.design(fs, "B1"), fs.g.to_numpy(), nocen, fs.g.to_numpy(), p0=st)
    print("  fit C1"); m["C1"] = cfit(S.design(fs, "B1"), *a(fs), p0=st)
    print("  fit C2"); m["C2"] = cfit(S.design(fs, "B2", prior), *a(fs), p0=dict(st, C1=np.r_[m["C1"]["theta"], m["C1"]["phi"]]))
    site = dev.site.to_numpy(); sc = {}
    arm_design = {"A0": "A0", "N1": "B1", "C1": "B1", "C2": "B2"}
    for arm, dz in arm_design.items():
        sc[arm] = scores(m[arm], S.design(dev, dz, prior), *a(dev))
    print("\n== DEV 2022-23, kept sites: censored NLL / row, Brier (gust reported), calibration (mean P - freq)")
    for arm in sc:
        print(f"  {arm}: NLL {sc[arm][0].mean():.4f}  Brier {sc[arm][1].mean():.5f}  calib {sc[arm][2]:+.4f}")
    res = {}
    for x, y in (("C1", "A0"), ("N1", "A0"), ("C2", "C1")):
        dn, cn = ndiff(sc[x][0], sc[y][0], site); db, cb = boot(sc[x][1], sc[y][1], site)
        res[(x, y)] = (cn[1] < 0, cb[1] < 1.0)
        print(f"  {x} vs {y}: NLL {dn:+.4f}/row (CI {cn[0]:+.4f} .. {cn[1]:+.4f}); Brier {db:+.2f} % (CI {cb[0]:+.2f} .. {cb[1]:+.2f})")
    # C3: site split
    sites = np.array(sorted(keep)); half = set(sites[::2])
    fa = fs[fs.site.isin(half)].reset_index(drop=True)
    pa, pam = S.site_prior(fit[fit.site.isin(half)])
    pa = {s: pa.get(s, pam) for s in half}
    print("  fit C3 / C1-half on half the sites")
    m1h = cfit(S.design(fa, "B1"), *a(fa), p0=st)
    m3 = cfit(S.design(fa, "B2", pa), *a(fa), p0=dict(st, C1=np.r_[m1h["theta"], m1h["phi"]]))
    du = dev[~dev.site.isin(half)].reset_index(drop=True)
    s3 = scores(m3, S.design(du, "B2", {s: pam for s in sites}), *a(du)); s1 = scores(m1h, S.design(du, "B1"), *a(du))
    d3, c3 = ndiff(s3[0], s1[0], du.site.to_numpy())
    print(f"  C3 (unseen sites, pooled prior) vs C1-half: NLL {d3:+.4f}/row (CI {c3[0]:+.4f} .. {c3[1]:+.4f}); calib {s3[2]:+.4f} vs {s1[2]:+.4f}")
    lat = np.abs(dev.lat.to_numpy())
    for lo, hi in ((0, 23.5), (23.5, 45), (45, 90)):
        k = (lat >= lo) & (lat < hi)
        if k.any():
            print(f"  |lat| {lo:4.1f}-{hi:4.1f}: C1 - A0 NLL {sc['C1'][0][k].mean() - sc['A0'][0][k].mean():+.4f}/row (n {k.sum()}, sites {len(np.unique(site[k]))})")
    ok1 = res[("C1", "A0")][0] and res[("C1", "A0")][1] and abs(sc["C1"][2]) < 0.01
    chosen = "A0"
    if ok1:
        chosen = "C1"
        if res[("C2", "C1")][0] and c3[1] < 0 and abs(sc["C2"][2]) < 0.01:
            chosen = "C2"
    print(f"\nRULE {'PASS' if ok1 else 'FAIL'}: chosen {chosen}")
    np.savez("data/kit/v3/v3_16c_gust_params.npz", **{f"{k}_theta": v["theta"] for k, v in m.items()},
             **{f"{k}_phi": v["phi"] for k, v in m.items()}, chosen=chosen,
             c_sites=np.array(list(cs[list(keep)].index)), c_vals=cs[list(keep)].to_numpy(),
             prior_sites=np.array(list(prior)), prior_vals=np.array(list(prior.values())), prior_median=pmed,
             fit_years="2016-2021")


if __name__ == "__main__":
    main()
