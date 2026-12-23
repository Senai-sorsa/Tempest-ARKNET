"""GX16 step 1: which chain kernel matches ERA5 hourly anomaly changes better, OU exp(-L/tau) or Matern-3/2?
Per site (6 D29 boxes, centre point), u / v / t at 850 / 500 / 250 hPa: anomaly = x - mean(month, hour) fitted on 1991-2021.
Structure function S(L) = E[(a(t+L) - a(t))^2] / (2 var a) = 1 - r(L). Both kernels fitted on <= 2021 at lags 6 / 12 / 24 h
(the H9a lags); judged on 2022-23 at 1 / 3 / 12 h by |predicted change sd / ERA5 change sd - 1|. Reads <= 2023 only.
Self-check: synthetic AR(1) series recovers tau; synthetic Matern-3/2 series prefers Matern."""
import sys, numpy as np, xarray as xr
from scipy.optimize import minimize_scalar

SITES = ["canaveral", "fairbanks", "hilo", "lamont", "saltlake", "vandenberg"]
V3 = "--v3" in sys.argv; V2 = "--v2" in sys.argv or V3; FIT_L2 = [1, 2, 3, 6, 12, 24]
LEVELS, VARS, FIT_L, JUDGE_L = [850.0, 500.0, 250.0], ["u", "v", "t"], [6, 12, 24], [1, 3, 12]

def ou(L, tau): return np.exp(-np.asarray(L, float) / tau)
def m32(L, ell):
    r = np.sqrt(3) * np.asarray(L, float) / ell
    return (1 + r) * np.exp(-r)

def maternnu(L, ell, nu):
    """General Matern correlation (nu 0.5 = OU, 1.5 = Matern-3/2)."""
    from scipy.special import kv, gamma
    r = np.sqrt(2 * nu) * np.maximum(np.asarray(L, float), 1e-9) / ell
    return 2 ** (1 - nu) / gamma(nu) * r ** nu * kv(nu, r)

def mix(L, tau, ell, w):
    """w OU(tau) + (1 - w) Matern-3/2(ell): a fast rough part on a smooth synoptic part."""
    return w * ou(L, tau) + (1 - w) * m32(L, ell)

def ou2(L, t1, t2, w):
    """v3: w OU(t1) + (1 - w) OU(t2), Markov in a 2-component state, so a runtime chain can carry it."""
    return w * ou(L, t1) + (1 - w) * ou(L, t2)

def fit2(S, lags, kern, x0, bounds):
    """v2: kernels with 2-3 parameters, fitted by least squares on 1 - r(L) at the fit lags."""
    from scipy.optimize import minimize
    f = lambda p: float(((1 - kern(lags, *p)) - S) @ ((1 - kern(lags, *p)) - S))
    return minimize(f, x0, bounds=bounds, method="L-BFGS-B").x

def sfun(a, lags):
    v = np.nanvar(a)
    return np.array([np.nanmean((a[L:] - a[:-L]) ** 2) / (2 * v) for L in lags])

def fit(S, lags, kern):
    f = lambda p: ((1 - kern(lags, p)) - S) @ ((1 - kern(lags, p)) - S)
    return minimize_scalar(f, bounds=(1.0, 2000.0), method="bounded").x

def selftest():
    rng = np.random.default_rng(0); n = 200_000; tau = 40.0; rho = np.exp(-1 / tau)
    x = np.empty(n); x[0] = 0
    e = rng.standard_normal(n) * np.sqrt(1 - rho * rho)
    for i in range(1, n): x[i] = rho * x[i - 1] + e[i]
    lags = np.arange(1, 49); S = sfun(x, lags)
    assert abs(fit(S, lags, ou) / tau - 1) < 0.15, fit(S, lags, ou)
    # Matern-3/2 = AR(1) smoothed twice in the state-space sense: build via its 2-state SDE exactly
    lam = np.sqrt(3) / 30.0; F = np.array([[0, 1], [-lam ** 2, -2 * lam]]); from scipy.linalg import expm
    A = expm(F); Pinf = np.diag([1.0, lam ** 2]); Q = Pinf - A @ Pinf @ A.T; Lq = np.linalg.cholesky(Q + 1e-12 * np.eye(2))
    s = np.zeros(2); y = np.empty(n)
    for i in range(n): s = A @ s + Lq @ rng.standard_normal(2); y[i] = s[0]
    S = sfun(y, [1, 3, 6, 12, 24]); eo = ((1 - ou([1, 3, 6, 12, 24], fit(S, np.array([1, 3, 6, 12, 24]), ou))) - S) ** 2
    em = ((1 - m32([1, 3, 6, 12, 24], fit(S, np.array([1, 3, 6, 12, 24]), m32))) - S) ** 2
    assert em.sum() < eo.sum(), (em.sum(), eo.sum())
    print("selftest ok")

def main():
    rows = []
    for site in SITES:
        for var in VARS:
            ds = xr.open_zarr(f"data/raw/era5_g2_{site}/{var}.zarr")
            ds = ds.sel(valid_time=slice("1991-01-01", "2023-12-31T23"))   # lock: nothing after 2023 is read
            c = ds[var].isel(latitude=len(ds.latitude) // 2, longitude=len(ds.longitude) // 2).sel(pressure_level=LEVELS).load()
            tt = c.valid_time.to_index()
            for lev in LEVELS:
                x = c.sel(pressure_level=lev).values.astype(float)
                fitm = tt.year <= 2021; key = tt.month * 100 + tt.hour
                clim = {k: x[fitm & (key == k)].mean() for k in np.unique(key)}
                a = x - np.array([clim[k] for k in key])
                full = np.ones(len(tt), bool)
                # hourly continuity check: lags are in rows; the store is hourly without gaps
                assert np.all(np.diff(tt.values[:1000]).astype("timedelta64[h]").astype(int) == 1)
                af, aj = np.where(fitm, a, np.nan), np.where(tt.year >= 2022, a, np.nan)
                Sf = sfun(af, FIT_L); tau = fit(Sf, np.array(FIT_L), ou); ell = fit(Sf, np.array(FIT_L), m32)
                Sj = sfun(aj, JUDGE_L)
                eo = np.sqrt(1 - ou(JUDGE_L, tau)) / np.sqrt(Sj) - 1; em = np.sqrt(1 - m32(JUDGE_L, ell)) / np.sqrt(Sj) - 1
                if V2:
                    lf = np.array(FIT_L2); Sf2 = sfun(af, lf)
                    tau = fit(Sf2, lf, ou); ell = fit(Sf2, lf, m32)
                    eo = np.sqrt(1 - ou(JUDGE_L, tau)) / np.sqrt(Sj) - 1; em = np.sqrt(1 - m32(JUDGE_L, ell)) / np.sqrt(Sj) - 1
                    pn = fit2(Sf2, lf, maternnu, [30.0, 1.0], [(1.0, 2000.0), (0.5, 2.5)])
                    pm = fit2(Sf2, lf, mix, [30.0, 30.0, 0.3], [(0.5, 2000.0), (1.0, 2000.0), (0.0, 1.0)])
                    en = np.sqrt(1 - maternnu(JUDGE_L, *pn)) / np.sqrt(Sj) - 1; ex = np.sqrt(1 - mix(JUDGE_L, *pm)) / np.sqrt(Sj) - 1
                    print(f"      v2 (fit 1-24 h): OU tau {tau:.1f} / M32 ell {ell:.1f} / Matern nu {pn[1]:.2f} ell {pn[0]:.1f} / mix w {pm[2]:.2f} tau {pm[0]:.1f} ell {pm[1]:.1f}: "
                          + "  ".join(f"{o:+.2f}/{m:+.2f}/{n:+.2f}/{x:+.2f}" for o, m, n, x in zip(eo, em, en, ex)), flush=True)
                    if V3:
                        p2 = fit2(Sf2, lf, ou2, [3.0, 60.0, 0.3], [(0.2, 50.0), (5.0, 2000.0), (0.0, 1.0)])
                        pf = fit2(Sf2, lf, lambda L, e: maternnu(L, e, 0.7), [30.0], [(1.0, 2000.0)])
                        e2 = np.sqrt(1 - ou2(JUDGE_L, *p2)) / np.sqrt(Sj) - 1; ef = np.sqrt(1 - maternnu(JUDGE_L, pf[0], 0.7)) / np.sqrt(Sj) - 1
                        print(f"      v3: 2-OU w {p2[2]:.2f} t1 {p2[0]:.1f} t2 {p2[1]:.1f} / Matern nu .7 ell {pf[0]:.1f}: " + "  ".join(f"{a:+.2f}/{b:+.2f}" for a, b in zip(e2, ef)), flush=True)
                        en, ex = e2, ef
                    rows.append((site, var, lev, tau, ell, eo, em, en, ex)); continue
                rows.append((site, var, lev, tau, ell, eo, em))
                print(f"{site:10s} {var} {lev:5.0f}  tau {tau:6.1f} h  ell {ell:6.1f} h  change-sd error OU / M32 at 1,3,12 h: "
                      + "  ".join(f"{o:+.2f}/{m:+.2f}" for o, m in zip(eo, em)), flush=True)
    if V2:
        E = {k: np.abs(np.array([r[5 + i] for r in rows])) for i, k in enumerate(["OU", "Matern-3/2"] + (["2-OU mix", "Matern nu.7"] if V3 else ["Matern-nu", "OU+M32 mix"]))}
        print(); print("v2 mean |change-sd error| at 1 / 3 / 12 h (judged 2022-23):")
        for k, e in E.items(): print(f"  {k:12s} " + " ".join(f"{v:.3f}" for v in e.mean(0)) + "   closer than OU: " + " ".join(f"{v:.2f}" for v in (e < E['OU']).mean(0)))
        return
    eo = np.array([r[5] for r in rows]); em = np.array([r[6] for r in rows])
    print("\nmean |error| at 1 / 3 / 12 h:  OU " + " ".join(f"{v:.3f}" for v in np.abs(eo).mean(0)) + "   Matern-3/2 " + " ".join(f"{v:.3f}" for v in np.abs(em).mean(0)))
    print("share of series where Matern-3/2 is closer: " + " ".join(f"{v:.2f}" for v in (np.abs(em) < np.abs(eo)).mean(0)))

if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else (selftest(), main())
