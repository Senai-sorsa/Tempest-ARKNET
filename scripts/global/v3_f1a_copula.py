"""V3 s1.103c (adapted, 2026-12-20): vertical correlation of the F1a 36-76 km T draws, judged on MLS.
The shipped draws (tempest/output/upper_f1a.draws_T) are mu + sd * eps with eps Gaussian-correlated over the 21 output levels at a
fixed length L = 6 km. The marginals (and so CRPS) do not depend on the correlation; only joint scores do. Candidates:
  g6     shipped: Gaussian correlation, L 6 km
  gL     Gaussian correlation with L picked on the fit cache (2020-21) by variogram score
  emp    empirical correlation of the standardised residuals (y - mu) / sd on the fit cache (2020-21)
Fit: data/kit/v3/f1a/fit_mls_cache_2021.npz (years <= 2021, asserted). Judge: shift_mls_cache_2223.npz (DEV 2022-23).
Inputs are the MERRA-2 columns stored in the caches (as in f1a_mls_judge), the net is the shipped api bundle.
Scores per profile: variogram score p 0.5 over all level pairs, energy score, mean CRPS; paired bootstrap CI vs g6.
Read-only diagnostic, writes data/kit/v3/f1a/copula_s1_103c.json (refuses to overwrite).
    PYTHONPATH=. python scripts/global/v3_f1a_copula.py [--test]"""
import json
import os
import sys

import numpy as np

ROOT = os.getcwd()
sys.path[:0] = [ROOT]
from tempest.output import upper_f1a as UF

Z = UF.Z[UF.OUT_K]
M = 100
OUT = "data/kit/v3/f1a/copula_s1_103c.json"


def gauss_R(L):
    return np.exp(-0.5 * ((Z[:, None] - Z[None]) / L) ** 2) + 1e-9 * np.eye(Z.size)


def emp_R(r):
    """standardised residuals (n, L) with NaN -> pairwise-complete correlation, nudged to positive definite."""
    ok = np.isfinite(r)
    R = np.eye(r.shape[1])
    for i in range(r.shape[1]):
        for j in range(i):
            m = ok[:, i] & ok[:, j]
            R[i, j] = R[j, i] = np.corrcoef(r[m, i], r[m, j])[0, 1]
    w, V = np.linalg.eigh(R)
    R = (V * np.clip(w, 1e-4, None)) @ V.T
    d = np.sqrt(np.diag(R))
    return R / d[:, None] / d[None]


def draws(mu, sd, R, seed=0):
    eps = np.random.default_rng([seed, 103]).standard_normal((len(mu), M, Z.size)) @ np.linalg.cholesky(R).T
    return mu[:, None] + sd[:, None] * eps


def scores(x, y):
    """x (n, M, L) draws, y (n, L) truth with NaN -> per-profile vario p0.5, energy, mean CRPS (NaN levels dropped)."""
    n = len(y)
    vs, es, cr = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    for i in range(n):
        k = np.isfinite(y[i])
        if k.sum() < 5:
            continue
        a, t = x[i][:, k], y[i][k]
        dx = np.abs(a[:, :, None] - a[:, None, :]) ** 0.5
        dy = np.abs(t[:, None] - t[None]) ** 0.5
        vs[i] = np.triu((dy - dx.mean(0)) ** 2, 1).sum()
        es[i] = np.linalg.norm(a - t, axis=1).mean() - 0.5 * np.linalg.norm(a[:, None] - a[None], axis=2).mean()
        cr[i] = (np.abs(a - t).mean(0) - 0.5 * np.abs(a[:, None] - a[None]).mean((0, 1))).mean()
    return vs, es, cr


def boot(d, n=2000, seed=0):
    d = d[np.isfinite(d)]
    b = np.random.default_rng(seed).choice(d, (n, d.size)).mean(1)
    return [float(d.mean()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def predict_cache(B, path):
    with np.load(path) as z:
        c = {k: z[k] for k in z.files}
    d = {"X": c["X"], "lat": c["lat"], "lon": c["lon"], "month": c["month"].astype(np.int64), "doy": c["doy"],
         "hour": c["hour"].astype(np.float64)}
    _, mu, sd = UF.predict(B, d)
    return c, mu[:, 0], sd[:, 0]


def selftest():
    rng = np.random.default_rng(1)
    assert np.allclose(np.diag(gauss_R(6000.0)), 1 + 1e-9)
    R = gauss_R(8000.0)
    r = rng.standard_normal((4000, Z.size)) @ np.linalg.cholesky(R).T
    r[::7, 3] = np.nan
    assert np.abs(emp_R(r) - R).max() < 0.06                          # recovers a known correlation with gaps
    mu, sd = np.zeros((300, Z.size)), np.ones((300, Z.size))
    y = (rng.standard_normal((300, Z.size)) @ np.linalg.cholesky(R).T)
    v_ok, e_ok, c_ok = scores(draws(mu, sd, R), y)
    v_bad, e_bad, c_bad = scores(draws(mu, sd, np.eye(Z.size)), y)
    assert v_ok.mean() < v_bad.mean() and e_ok.mean() < e_bad.mean()  # the right correlation wins the joint scores
    assert abs(c_ok.mean() - c_bad.mean()) / c_ok.mean() < 0.03       # and leaves CRPS alone
    print("v3_f1a_copula selftest ok")


def main():
    selftest()
    if "--test" in sys.argv:
        return
    assert not os.path.exists(OUT), f"{OUT} exists (new tag needed)"
    B = UF.load()
    cf, muf, sdf = predict_cache(B, "data/kit/v3/f1a/fit_mls_cache_2021.npz")
    assert int(cf["year"].max()) <= 2021
    cd, mud, sdd = predict_cache(B, "data/kit/v3/f1a/shift_mls_cache_2223.npz")
    assert set(np.unique(cd["year"]).tolist()) <= {2022, 2023}
    print(f"fit n {len(muf)} (months {cf['month'].min()}-{cf['month'].max()}), DEV n {len(mud)}")
    rf = (cf["y"] - muf) / sdf
    print(f"fit standardised residual sd by level: {np.nanstd(rf, 0).round(2).tolist()}")
    Rs = {"g6": gauss_R(6000.0), "emp": emp_R(rf)}
    sub = np.random.default_rng(0).choice(len(muf), 1500, replace=False)
    best = None
    for L in (2000.0, 3000.0, 4000.0, 6000.0, 8000.0, 12000.0, 20000.0):
        v = np.nanmean(scores(draws(muf[sub], sdf[sub], gauss_R(L)), cf["y"][sub])[0])
        print(f"fit L {L / 1000:.0f} km vario {v:.2f}")
        best = (v, L) if best is None or v < best[0] else best
    Rs["gL"] = gauss_R(best[1])
    print(f"gL: L {best[1] / 1000:.0f} km; emp lag-1 corr {np.diag(Rs['emp'], 1).round(2).tolist()}")
    res = {"L_best_m": best[1], "n_dev": int(len(mud)), "scores": {}, "ci_vs_g6": {}}
    S = {k: scores(draws(mud, sdd, R), cd["y"]) for k, R in Rs.items()}
    for k, (v, e, c) in S.items():
        res["scores"][k] = {"vario": float(np.nanmean(v)), "energy": float(np.nanmean(e)), "crps": float(np.nanmean(c))}
        print(f"DEV {k}: vario {np.nanmean(v):.3f} energy {np.nanmean(e):.4f} crps {np.nanmean(c):.4f}")
    for k in ("gL", "emp"):
        res["ci_vs_g6"][k] = {s: boot(S[k][j] - S["g6"][j]) for j, s in enumerate(("vario", "energy", "crps"))}
        print(f"{k} - g6: {res['ci_vs_g6'][k]}")
    json.dump(res, open(OUT, "w"), indent=1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
