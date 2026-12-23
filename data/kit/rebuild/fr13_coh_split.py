"""0mf variant 1 (2026-12-11), coherence step 1, model side: re-tie the FINE vertical residual of u, v across hours with an
afternoon law, instead of letting it ride on the ERA5 column copula. Read-only kit; DEV 2022-23 judged, law fit <= 2021.

Why: 0mf showed the Launch sequence (option off or on) keeps the fine residual (value - running mean +-250 m) far more coherent
than the SGP lidar in the afternoon (0-1 km at 120 min: model 0.63, truth 0.12), but close to the whole-day lidar. The copula
ties each height column as a whole, so the fine vertical scale inherits the slow ERA5 time correlation.

Method (on the model heights of the 0mf scorer, H <= 3.25 km): x_k = tied sequence at offset k (option off). r_k = residual(x_k)
(fr13_decor.residual). Independent residuals r_j[perm_j] (members permuted per hour). x'_k = x_k + pinv(D) (sum_j L[k, j] r_j[perm_j] - r_k), D = the residual operator
(least squares, so residual(x'_k) is the re-tied residual; a plain swap inflated residual variance ~20 % in the check),
L = Cholesky of the law matrix C[k, j] = law(|t_k - t_j|) per band (rows of L have unit norm, so the residual variance is kept).
Law per band: ou_floor a exp(-t / tau) + b (a, b >= 0, a + b <= 1: positive definite), fitted by least squares to the lidar
lag correlations at 15 / 30 / 60 / 120 min for pairs starting 16-18 UTC, years 2018-21 (60 days / year, seed 4).
2-3 km: truth band is empty in the 16-18 UTC window (0mf: 132 pairs, NaN), not judged; it reuses the 1-2 km law.

PASS (set before the run): |model - DEV truth 16-18 UTC| <= 0.10 at every lag in the judged bands 0-1 and 1-2 km, both seed sets.

  python -W ignore data/kit/rebuild/fr13_coh_split.py check
  python -W ignore data/kit/rebuild/fr13_coh_split.py run > data/kit/rebuild/fr13_coh_split.log
"""
import argparse
import importlib.util
import os
import sys

import numpy as np

sys.path.insert(0, ".")
HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("cw", os.path.join(HERE, "fr13_coh_wire.py"))
cw = importlib.util.module_from_spec(_s); _s.loader.exec_module(cw)
fd = cw.fd
TAUS = np.arange(5.0, 400.0, 5.0)
AB = [(a, b) for a in np.arange(0, 1.001, 0.02) for b in np.arange(0, 1.001, 0.02) if a + b <= 1.0 + 1e-9]


def law(q, t_min):
    tau, a, b = q
    t = np.abs(np.asarray(t_min, float))
    return np.where(t == 0, 1.0, a * np.exp(-t / tau) + b)


def fit_law(c):
    """c (lags,) truth corr at fd.LAGS -> (tau, a, b) least squares on the grid."""
    best = (np.inf, None)
    for tau in TAUS:
        e = np.exp(-fd.LAGS / tau)
        for a, b in AB:
            l = np.sum((a * e + b - c) ** 2)
            if l < best[0]:
                best = (l, (float(tau), float(a), float(b)))
    return best[1]


def chol(q, offs_h):
    t = 60.0 * np.asarray(offs_h, float)
    return np.linalg.cholesky(law(q, t[:, None] - t[None, :]) + 1e-10 * np.eye(len(t)))


def retie(X, H, laws, rng):
    """X list over offsets of (n, len(H)) tied fine-grid series -> same with the residual re-tied by the band laws."""
    K, n = len(X), X[0].shape[0]
    D = np.nan_to_num(fd.residual(H, np.eye(len(H)))).T          # residual operator: r = x @ D.T (rows with too short a window are 0)
    Dp = np.linalg.pinv(D, rcond=1e-8)
    R = [x @ D.T for x in X]
    Ri = [r[rng.permutation(n)] for r in R]
    T = [np.zeros_like(r) for r in R]
    for b, g in enumerate(cw.band_of(H)):
        L = chol(laws[b], cw.OFFS)
        for k in range(K):
            for j in range(k + 1):
                T[k][:, g] += L[k, j] * Ri[j][:, g]
    return [x + (t - r) @ Dp.T for x, t, r in zip(X, T, R)]   # least-squares change: residual(x') = the re-tied residual


def model(H, Hidx, dates, seed0, laws, n=512):
    from tempest_weather import api
    assert api.OPTIONS["coherence_fine_law"] is False
    acc = fd.Acc(len(fd.BANDS), len(fd.LAGS)); B = cw.band_of(H)
    for c, d in enumerate(dates):
        s, _ = api.atmosphere_sequence(cw.LAT, cw.LON, f"{d}T17:00:00Z", offsets=cw.OFFS, n=n, seed=seed0 * 100000 + 10 * c)
        rng = np.random.default_rng([seed0, c, 61])
        U = retie([a["u"][:, Hidx] for a in s], H, laws, rng); V = retie([a["v"][:, Hidx] for a in s], H, laws, rng)
        R = [(fd.residual(H, u), fd.residual(H, v)) for u, v in zip(U, V)]
        for l, L in enumerate(fd.LAGS):
            for p, q in cw.PAIRS[float(L)]:
                for w in (0, 1):
                    for b, g in enumerate(B):
                        acc.add(b, l, R[p][w][:, g].ravel(), R[q][w][:, g].ravel())
    return acc.corr()


def check():
    q = fit_law(0.5 * np.exp(-fd.LAGS / 60.0) + 0.2)
    assert abs(q[0] - 60) <= 5 and abs(q[1] - 0.5) < 0.03 and abs(q[2] - 0.2) < 0.03, q
    L = chol((30.0, 0.6, 0.1), cw.OFFS); assert np.allclose((L ** 2).sum(1), 1.0)
    H = np.array([100.0, 150, 200, 300, 500, 750, 1000, 1250, 1500, 2000]); rng = np.random.default_rng(0)
    X = [np.tile(np.sin(H / 300.0), (4000, 1)) + rng.normal(size=(4000, H.size)) for _ in cw.OFFS]
    Y = retie(X, H, [(30.0, 0.0, 0.0)] * 3, np.random.default_rng(1))   # law 0 at every lag > 0: re-tied residuals ~independent
    r0, r1 = fd.residual(H, Y[0]), fd.residual(H, Y[1])
    k = np.isfinite(r0) & np.isfinite(r1); assert abs(np.corrcoef(r0[k], r1[k])[0, 1]) < 0.05
    v0, v1 = np.nanvar(fd.residual(H, X[0])), np.nanvar(r0); assert abs(v1 / v0 - 1) < 0.1, (v0, v1)
    print("check ok")


def run(a):
    fit_days = fd.files(fd.LIDAR, 2018, 2021, a.per_year, np.random.default_rng(4))
    assert all(int(os.path.basename(f).split(".")[2][:4]) <= 2021 for f in fit_days), "fit <= 2021 only"
    dev_days = fd.files(fd.LIDAR, 2022, 2023, a.per_year, np.random.default_rng(3))   # the 0mf DEV days
    H, Hidx = cw.grid(dev_days[0])
    tf, nf = cw.truth(H, fit_days, True)
    print(cw.show("fit truth 2018-21 16-18 UTC", tf), "| pairs", nf[:, 0].astype(int).tolist(), flush=True)
    laws = [fit_law(tf[0]), fit_law(tf[1])]; laws.append(laws[1])
    print("laws (tau min, a, b) per band:", laws, "| fitted values", [np.round(law(q, fd.LAGS), 2).tolist() for q in laws], flush=True)
    tw, nw = cw.truth(H, dev_days, True)
    print(cw.show("DEV truth 16-18 UTC", tw), "| pairs", nw[:, 0].astype(int).tolist(), flush=True)
    dates = sorted({os.path.basename(f).split(".")[2][:8] for f in dev_days})
    dates = [f"{d[:4]}-{d[4:6]}-{d[6:]}" for d in dates][:a.max_days or None]
    ok_all = True
    for sd in (0, 1):
        m, _ = model(H, Hidx, dates, sd, laws, a.n)
        err = np.abs(m - tw)[:2]
        ok = bool(err.max() <= 0.10); ok_all &= ok
        print(cw.show(f"model seed {sd} retie", m) + f" | max err judged bands {err.max(1).round(3).tolist()} -> {'PASS' if ok else 'FAIL'}", flush=True)
    print(f"verdict (bands 0-1, 1-2 km, both seeds): {'PASS' if ok_all else 'FAIL'}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "run"])
    ap.add_argument("--per-year", type=int, default=60)
    ap.add_argument("--n", type=int, default=512)
    ap.add_argument("--max-days", type=int, default=0)
    a = ap.parse_args()
    check() if a.cmd == "check" else run(a)
