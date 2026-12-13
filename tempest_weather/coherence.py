"""Hourly coherence (group C, C1): make the samples of several hours one consistent sequence.

Each hour of a query comes from its own ensemble (marginals per hour are right, the samples of different hours are unrelated). Here the samples are tied together with a Gaussian
copula over time: per column (variable x height) the correlation between hour i and hour k is rho(|o_i - o_k|), the lag correlation of ERA5 anomalies of that season (scripts/c1_fit_lagcorr.py).
z_i = sum_k L_ik e_k with L the Cholesky factor of that Toeplitz matrix and e_k the normal scores of the ranks of a RANDOM WHOLE sample of hour k's own ensemble (independent permutation per hour), so the
vertical structure of every e_k is a real one and all columns of one sample keep their vertical relation. Hour i is then read back from its own sorted samples at probability Phi(z_i):
every hour keeps its marginal distribution exactly (up to the ensemble size) and sample j is one coherent sequence. numpy only.
"""
import numpy as np

from tempest_weather.distributions import norm_cdf, norm_ppf

# FR-13 R8-S1 (0m2): fine-scale wind decorrelation in time, SGP Doppler lidar, law per band chosen on VAL <= 2021 (minutes; DEV 2022-23 max err 0.057).
# (top of band m, law, params): ou_floor (tau, a, b) = a exp(-t / tau) + b; ou2 (t1, t2, a) = a exp(-t / t1) + (1 - a) exp(-t / t2).
FINE_LAW = ((1000.0, "ou_floor", (95.0, 0.48, 0.40)), (2000.0, "ou2", (5.0, 79.0, 0.30)), (np.inf, "ou2", (5.0, 69.0, 0.40)))


def fine_rho(heights, t_min):
    """(H,) heights (m above ground), lags t (minutes, any shape) -> (..., H) fine-scale time correlation of the wind; 1 at lag 0 (both laws are positive-definite kernels).
    shortcut: measured 0-3 km at one site (SGP); heights above 3 km reuse the 2-3 km law, upgrade with a profiler / NVW fit aloft."""
    t = np.abs(np.asarray(t_min, float))[..., None]
    out = np.empty(t.shape[:-1] + (len(heights),))
    lo = -np.inf
    for top, name, q in FINE_LAW:
        k = (np.asarray(heights) > lo) & (np.asarray(heights) <= top)
        r = q[1] * np.exp(-t / q[0]) + q[2] if name == "ou_floor" else q[2] * np.exp(-t / q[0]) + (1 - q[2]) * np.exp(-t / q[1])
        out[..., k] = np.broadcast_to(r, t.shape[:-1] + (1,))
        lo = top
    return np.where(t == 0, 1.0, out)


# FR-13 0mf variant 2 (opt-in): afternoon re-tie of the fine wind residual (value - mean over +-250 m) across hours. Laws ou_floor
# (tau min, a, b) per band [0, 1), [1, 2), [2, 3) km, fit to SGP lidar pairs starting 16-18 UTC, 2018-21; DEV 2022-23 max err
# 0.090-0.100 (both seeds). Levels 100-3000 m only (the lidar range scored); 3000 m enters the residual but is not re-tied.
RETIE_LAW = ((1000.0, (75.0, 0.76, 0.0)), (2000.0, (60.0, 0.78, 0.18)), (3000.0, (60.0, 0.78, 0.18)))
RETIE_RANGE, RETIE_HALF_M = (100.0, 3000.0), 250.0


def fine_retie(X, heights, offsets_h, rng):
    """X list over hours of (n, H) one wind component (sample j = one trajectory) -> new list with the member anomaly of the fine
    residual re-tied across hours by RETIE_LAW; each hour keeps its ensemble-mean residual, the coarse part and all other levels.
    shortcut: one site, one afternoon window (SGP, starts 16-18 UTC); other hours / climates use the same laws, upgrade with a
    per-hour lidar fit."""
    H = np.asarray(heights, float)
    sel = np.flatnonzero((H >= RETIE_RANGE[0]) & (H <= RETIE_RANGE[1]))
    Hs, n = H[sel], X[0].shape[0]
    win = np.abs(Hs[:, None] - Hs[None, :]) <= RETIE_HALF_M
    D = np.eye(len(Hs)) - win / win.sum(1, keepdims=True)            # residual r = x @ D.T
    Dp = np.linalg.pinv(D, rcond=1e-8)
    R = [x[:, sel] @ D.T for x in X]
    M = [r.mean(0, keepdims=True) for r in R]
    Ri = [(r - m)[rng.permutation(n)] for r, m in zip(R, M)]
    lawed = Hs < RETIE_LAW[-1][0]                                     # audit S1-01: levels no law covers (3000 m) keep their own residual
    T = [np.where(lawed, np.repeat(m, n, 0), r) for r, m in zip(R, M)]
    t = 60.0 * np.asarray(offsets_h, float)
    lag = np.abs(t[:, None] - t[None, :])
    lo = 0.0
    for top, (tau, a, b) in RETIE_LAW:
        g = np.flatnonzero((Hs >= lo) & (Hs < top))
        L = np.linalg.cholesky(np.where(lag == 0, 1.0, a * np.exp(-lag / tau) + b) + 1e-10 * np.eye(len(t)))
        for k in range(len(X)):
            for j in range(k + 1):
                T[k][:, g] += L[k, j] * Ri[j][:, g]
        lo = top
    out = [np.array(x, float, copy=True) for x in X]
    for o, tt, r in zip(out, T, R):
        o[:, sel] += (tt - r) @ Dp.T                                  # least-squares change: residual(x') = the re-tied residual
    return out


def _scores(x):
    """(n, D) -> normal scores of the ranks per column."""
    r = np.argsort(np.argsort(x, axis=0), axis=0)
    return norm_ppf((r + 0.5) / len(x))


def _chol_by_column(rho, offsets, kappa=None, rho_x=None, fine=None):
    """rho (L, D) lag correlations (L >= 1; lags above L-1 use the last), offsets (K,) hours -> (D, K, K) Cholesky factors of the per-column Toeplitz correlation matrices.
    fine (opt-in, FR-13 R8-S1): callable |lag| hours (K, K) -> (K, K, D) correlation of the nugget part, which is then re-drawn by that law instead of independently each hour."""
    off = np.asarray(offsets, float)
    if rho_x is None and not np.all(off == np.round(off)):                # audit #13: fractional hours -> interpolate between the hourly rows
        rho_x = np.arange(rho.shape[0], dtype=float)
    if rho_x is None:                                                      # integer lags (hours): row = lag
        lag = np.minimum(np.abs(off[:, None] - off[None, :]), rho.shape[0] - 1).astype(int)
        R = np.moveaxis(rho[lag], -1, 0).astype(np.float64)              # (D, K, K)
    else:                                                                  # rows belong to the distances rho_x (km): linear interpolation between them, the last row beyond
        x = np.asarray(rho_x, float)
        pos = np.interp(np.abs(off[:, None] - off[None, :]).astype(float), x, np.arange(len(x)))
        i0 = np.floor(pos).astype(int)
        i1 = np.minimum(i0 + 1, len(x) - 1)
        w = (pos - i0)[..., None]
        R = np.moveaxis((1 - w) * rho[i0] + w * rho[i1], -1, 0).astype(np.float64)
        R[:, np.arange(len(off)), np.arange(len(off))] = 1.0
    if kappa is not None:                                                  # nugget: the part of the variance that is rough (balloon-like) and not shared between hours; hours apart share only kappa of the ERA5 correlation
        k = np.asarray(kappa, float)[:, None, None]
        F = np.eye(len(off))[None] if fine is None else np.moveaxis(np.asarray(fine(np.abs(off[:, None] - off[None, :])), float), -1, 0)
        R = k * R + (1 - k) * F
    w, v = np.linalg.eigh((R + np.swapaxes(R, 1, 2)) / 2)
    R = np.einsum("dik,dk,djk->dij", v, np.maximum(w, 1e-6), v)
    d = np.sqrt(np.einsum("dii->di", R))
    R = R / d[:, :, None] / d[:, None, :]
    return np.linalg.cholesky(R + 1e-9 * np.eye(len(off))[None])


def sequence(samples, offsets, rho, rng=None, kappa=None, rho_x=None, rho_regime=None, regime_of=None, fine=None):
    """samples: list of K arrays (n, D), the ensembles of the hours `offsets` (hours, K of them); rho (L, D). -> list of K arrays (n, D), sample j coherent over the K hours."""
    rng = rng or np.random.default_rng()
    K, (n, D) = len(samples), samples[0].shape
    perms = [rng.permutation(n) for _ in samples]
    e = np.stack([_scores(s[p]) for s, p in zip(samples, perms)], 0)      # (K, n, D): one whole random sample of each hour's ensemble
    if rho_regime is None:
        L = _chol_by_column(np.asarray(rho), offsets, kappa, rho_x, fine)  # (D, K, K)
        z = np.einsum("dik,knd->ind", L, e)                                # (K, n, D)
    else:                                                                  # C3: the correlation depends on the weather regime of the trajectory (tercile of the 0-3 km shear of its first sample)
        reg = np.asarray(regime_of(samples[0][perms[0]]))                  # (n,) 0 .. R-1
        if not ((reg >= 0) & (reg < len(rho_regime))).all():               # audit AUD-076: rows of an unknown regime were left uninitialised
            raise ValueError(f"regime_of returned values outside 0..{len(rho_regime) - 1}")
        z = np.empty((len(samples), n, D))
        for r in range(len(rho_regime)):
            m = reg == r
            if m.any():
                Lr = _chol_by_column(np.asarray(rho_regime[r]), offsets, kappa, rho_x, fine)
                z[:, m] = np.einsum("dik,knd->ind", Lr, e[:, m])
    out = []
    srt = [np.sort(s, axis=0) for s in samples]
    pos = lambda u: np.clip(u * n - 0.5, 0, n - 1)
    for i in range(K):
        p = pos(norm_cdf(z[i]))
        i0 = np.floor(p).astype(int)
        i1 = np.minimum(i0 + 1, n - 1)
        w = p - i0
        cols = np.arange(D)[None, :]
        out.append(srt[i][i0, cols] * (1 - w) + srt[i][i1, cols] * w)
    return out
