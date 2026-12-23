"""GX11 real check on D29 (era5_g2 0.25 deg boxes, 6 sites): interpolate ensemble members from anchor columns A, B (k grid steps
either side of the box centre M, N-S and E-W) to M. Members = m random hours of one DEV month (2022 / 2023); truth = one more
held-out hour of that month. Kriging covariances (levels <= 850 hPa, per level) and the kriging-residual level covariance are fitted
on 2012-2021 anomalies from the 2012-21 monthly mean (fit <= 2021). Methods as gx11_synth: linear, VP, kriging(+clim), kriging+noise,
VPK (kriged member mean + variance-preserving anomaly).
Rule (0dt, set before the run): VPK PASS = pooled midpoint sd ratio in [0.99, 1.01] and CRPS vs kriging+noise <= +2 SE, at every k,
both years. usage: gx11_real.py [cases per site/var/orient=40] [m=50]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import numpy as np, xarray as xr

SITES = ["canaveral", "fairbanks", "hilo", "lamont", "saltlake", "vandenberg"]
KS = [1, 2, 4]; C0 = 4   # box centre index (9 x 9 grid)


def crps_ens(ens, y):
    """ens (m, NZ), y (NZ) -> mean over levels of the fair ensemble CRPS."""
    e1 = np.abs(ens - y).mean(0); mm = ens.shape[0]
    e2 = np.abs(ens[:, None] - ens[None]).sum((0, 1)) / (mm * (mm - 1))
    return float((e1 - 0.5 * e2).mean())


def fit(aA, aB, aM):
    """anomalies (T, NZ) -> per-level kriging weights (NZ, 2), rho_AB (NZ), residual level covariance Cholesky (NZ, NZ)."""
    nz = aA.shape[1]; w = np.zeros((nz, 2)); rho = np.zeros(nz)
    for j in range(nz):
        X = np.stack([aA[:, j], aB[:, j]], 1); C = X.T @ X / len(X); c = X.T @ aM[:, j] / len(X)
        w[j] = np.linalg.solve(C, c); rho[j] = C[0, 1] / np.sqrt(C[0, 0] * C[1, 1])
    k_ = w[:, 0] * aA + w[:, 1] * aB; r = aM - k_
    vf = (aM.var(0) / (0.5 * (aA + aB)).var(0), aM.var(0) / k_.var(0))   # v2: fitted variance-preserving factors (squared)
    return w, rho, np.linalg.cholesky(r.T @ r / len(r) + 1e-9 * np.eye(nz)), vf


def methods(A, B, cA, cB, cM, w, rho, Lr, rng, vf=None):
    """A, B (m, NZ) member columns; c* monthly clim (NZ) -> dict of (m, NZ) estimates at M."""
    m = len(A); mA, mB = A.mean(0), B.mean(0); vp = 1 / np.sqrt(0.5 + 0.5 * rho)
    kr = lambda a, b: cM + w[:, 0] * (a - cA) + w[:, 1] * (b - cB)
    krig = kr(A, B)
    return {"linear": 0.5 * (A + B), "VP": 0.5 * (mA + mB) + vp * 0.5 * ((A - mA) + (B - mB)), "kriging": krig,
            "kriging+noise": krig + rng.standard_normal((m, len(cM))) @ Lr.T,
            "VPK": kr(mA, mB) + vp * 0.5 * ((A - mA) + (B - mB)),
            # v2: same, factor fitted per level on <= 2021 (no equal-variance assumption); KAfit: kriged anomaly rescaled
            **({} if vf is None else {"VPfit": kr(mA, mB) + np.sqrt(vf[0]) * 0.5 * ((A - mA) + (B - mB)),
                                      "KAfit": kr(mA, mB) + np.sqrt(vf[1]) * (w[:, 0] * (A - mA) + w[:, 1] * (B - mB))})}


def _check():
    x = np.array([[0.0], [1.0]]); assert abs(crps_ens(x, np.array([0.5]))) < 1e-12   # fair CRPS: e1 0.5 - 0.5 * e2 1
    # fit() recovers simple-kriging weights of a known Gaussian (A, B, M) covariance
    rng = np.random.default_rng(0); C = np.array([[1, .5, .8], [.5, 1, .8], [.8, .8, 1]])
    z = rng.standard_normal((200_000, 3)) @ np.linalg.cholesky(C).T
    w, rho, _, _ = fit(z[:, :1], z[:, 1:2], z[:, 2:])
    wt = np.linalg.solve(C[:2, :2], C[:2, 2]); assert np.allclose(w[0], wt, atol=0.01) and abs(rho[0] - 0.5) < 0.01
    # VP keeps the variance of an equal-variance pair
    A = z[:, :1]; B = z[:, 1:2]; e = methods(A, B, np.zeros(1), np.zeros(1), np.zeros(1), w, rho, np.eye(1), rng)["VP"]
    assert abs(e.std() - 1) < 0.01, e.std()


def main(S, m):
    rng = np.random.default_rng(11)
    out = {}   # (year, k, method) -> [var_est, var_true, crps, dcrps]
    for site in SITES:
        for v in "uvt":
            ds = xr.open_zarr(f"data/raw/era5_g2_{site}/{v}.zarr")[v]
            ds = ds.sel(pressure_level=[p for p in ds.pressure_level.values if p <= 850])
            for orient in ("ns", "ew"):
                line = ds.isel(longitude=C0) if orient == "ns" else ds.isel(latitude=C0)   # (time, lev, 9)
                fitd = line.sel(valid_time=slice("2012-01-01", "2021-12-31T23")).isel(valid_time=slice(0, None, 3)).load()
                mon = fitd.valid_time.dt.month.values; F = fitd.values.transpose(0, 2, 1)   # (T, 9, NZ)
                clim = np.stack([F[mon == mo].mean(0) for mo in range(1, 13)])            # (12, 9, NZ)
                anom = F - clim[mon - 1]
                for yr in (2022, 2023):
                    dev = line.sel(valid_time=slice(f"{yr}-01-01", f"{yr}-12-31T23")).load()
                    dmon = dev.valid_time.dt.month.values; D = dev.values.transpose(0, 2, 1)
                    for k in KS:
                        iA, iB = C0 - k, C0 + k
                        w, rho, Lr, vf = fit(anom[:, iA], anom[:, iB], anom[:, C0])
                        for _ in range(S):
                            mo = rng.integers(1, 13); idx = rng.choice(np.flatnonzero(dmon == mo), m + 1, replace=False)
                            X = D[idx]; A, B, Mt, y = X[:m, iA], X[:m, iB], X[:m, C0], X[m, C0]
                            ests = methods(A, B, clim[mo - 1, iA], clim[mo - 1, iB], clim[mo - 1, C0], w, rho, Lr, rng, vf)
                            ref = crps_ens(ests["kriging+noise"], y); vt = Mt.var(0, ddof=1)
                            for name, e in ests.items():
                                c = crps_ens(e, y)
                                out.setdefault((yr, k, name), []).append((e.var(0, ddof=1).mean() / vt.mean(), c, c - ref,
                                                                         np.diff(e, axis=1).var(0, ddof=1).mean() / np.diff(Mt, axis=1).var(0, ddof=1).mean()))
            print(f"  {site} {v} done", flush=True)
    ok = {c: True for c in ("VPK", "VPfit", "KAfit")}
    for yr in (2022, 2023):
        for k in KS:
            print(f"{yr} k {k} ({k * 0.25 * 2:.1f} deg A-B):")
            for name in ("linear", "VP", "kriging", "kriging+noise", "VPK", "VPfit", "KAfit"):
                a = np.array(out[(yr, k, name)]); sr = np.sqrt(a[:, 0].mean()); dc = a[:, 2].mean(); se = a[:, 2].std(ddof=1) / np.sqrt(len(a))
                print(f"   {name:14s} sd ratio {sr:.3f}  CRPS {a[:, 1].mean():.4f}  vs k+n {dc:+.4f} +- {se:.4f}  shear sd ratio {np.sqrt(a[:, 3].mean()):.3f}", flush=True)
                if name in ok:
                    ok[name] &= (0.99 <= sr <= 1.01) and dc <= 2 * se
    print("GX11 real check: " + ", ".join(f"{c} {'PASS' if v else 'FAIL'}" for c, v in ok.items()), flush=True)


if __name__ == "__main__":
    _check(); print("self-check ok", flush=True)
    a = sys.argv[1:]; main(int(a[0]) if a else 40, int(a[1]) if len(a) > 1 else 50)
