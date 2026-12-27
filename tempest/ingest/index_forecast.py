"""Forecast the climate-driver indices (ONI, WWV, QBO30, QBO50) h months ahead as a joint distribution.

    from tempest.ingest import indices, index_forecast
    tab = indices.load()
    draws = index_forecast.draw(tab, origin="2026-09-01", horizon=6, m=200, rng=rng)   # (m, 4) in indices.COLS order

Ridge regression of each index at origin + h on the last 6 months of all four indices and the calendar month (fitted
on every origin whose target is already known), with the residual covariance across the four indices at that horizon, so
draws keep ENSO / warm water volume / QBO relations. On 2012-2025 hindcasts this beat both the analog draw
(indices.analog, K = 8) and climatology at every horizon from 1 to 12 months (scripts/index_bakeoff.py; ONI mean CRPS
0.342 vs 0.424 vs 0.457). Beyond ~12 months ONI skill is gone: the draw widens to climatology on its own because the
regression has nothing left to explain.
"""
import numpy as np
import pandas as pd

from tempest.ingest import indices

COLS = indices.COLS  # oni, qbo30, qbo50, wwv
LAGS = 6


def calendar(tab):
    """AUD-060: the table on a full monthly calendar from its first to its last complete month; a missing or partly missing month inside stays as a NaN row
    (dropna would close the gap and shift every lag and target by one row). On a gap-free table this equals tab.dropna(subset=COLS)."""
    ok = tab[COLS].notna().all(axis=1).to_numpy()
    if not ok.any():
        raise ValueError("index table has no complete month")
    t = tab[COLS][~tab.index.duplicated()]
    return t.reindex(pd.date_range(tab.index[ok][0], tab.index[ok][-1], freq="MS"))


def _complete(tab, idx, horizon):
    """True for origins idx whose LAGS-month input window and target (idx + horizon) have no NaN."""
    bad = np.isnan(tab[COLS].to_numpy()).any(1)
    lag = np.stack([bad[idx - L] for L in range(LAGS)], 1).any(1)
    return ~(lag | bad[idx + horizon])


def _qbo_sd(tab, pos):
    """Standard deviations of qbo30 and qbo50 over the rows known at position `pos` (no later data; gap rows skipped)."""
    q = [tab[c].to_numpy()[:pos + 1] for c in ("qbo30", "qbo50")]
    return np.array([q[0][~np.isnan(q[0])].std() + 1e-9, q[1][~np.isnan(q[1])].std() + 1e-9])


def _design(tab, idx, qbo_sd, qbo_phase=False):
    """Regression inputs at origin positions idx: the last LAGS monthly values of all four indices and the calendar month (the design of
    scripts/index_bakeoff.py and of the tool's tempest_weather/sources/indices.py). qbo_phase=True adds the QBO phase: the angle of (qbo30, qbo50) in
    standardised phase space as sin / cos plus its amplitude (fix F-28). AU-8: on the 2012-25 hindcast the phase terms made every index worse at almost
    every horizon (ONI CRPS +2 to +8 %, QBO +1 to +4 %; models/au8_index_bakeoff.csv), so they are off by default; True is the switch back."""
    cols = [tab[c].to_numpy()[idx - L] for c in COLS for L in range(LAGS)]
    month = tab.index[idx].month.to_numpy()
    if not qbo_phase:
        return np.stack(cols + [np.sin(2 * np.pi * month / 12), np.cos(2 * np.pi * month / 12)], 1)
    a30, a50 = tab["qbo30"].to_numpy()[idx] / qbo_sd[0], tab["qbo50"].to_numpy()[idx] / qbo_sd[1]
    theta, amp = np.arctan2(a50, a30), np.hypot(a30, a50)
    return np.stack(cols + [np.sin(2 * np.pi * month / 12), np.cos(2 * np.pi * month / 12), np.sin(theta), np.cos(theta), amp], 1)


def _psd_cov(resid):
    """Covariance of standardised residuals with the eigenvalues of the correlation matrix kept positive (a tiny negative eigenvalue made multivariate_normal warn)."""
    c = np.atleast_2d(np.corrcoef(resid.T))
    w, v = np.linalg.eigh(np.nan_to_num(c))
    c = (v * np.maximum(w, 1e-6)) @ v.T
    d = np.sqrt(np.diag(c))
    return c / np.outer(d, d) * np.outer(resid.std(0), resid.std(0))


def fit(tab, origin, horizon, ridge=3.0, qbo_phase=False):
    """-> dict(mean_x, sd_x, beta (k, 4), mean_y (4,), cov (4, 4), scale (4,), qbo_sd) using only targets known at `origin`.
    Targets are standardised before the regression and the residual covariance (WWV is of order 1e13, the others of order 1: the raw covariance was numerically
    degenerate), `beta` and `cov` are returned in standardised units; draw() rescales."""
    tab = calendar(tab)
    pos = tab.index.get_indexer([pd.Timestamp(origin)])[0]
    if pos < 0 or pos < LAGS - 1 or not _complete(tab, np.array([pos]), 0)[0]:     # AUD-060: the origin's own input window must be complete
        raise ValueError(f"origin {origin} is not a month of the index table with {LAGS} complete months before it")
    qsd = _qbo_sd(tab, pos)
    org = np.arange(LAGS, pos - horizon + 1)
    org = org[_complete(tab, org, horizon)]                           # AUD-060: drop only origins whose window or target holds a gap
    if len(org) < 2:                                                  # audit AUD-060: too little history before the origin -> singular solve
        raise ValueError(f"origin {origin}: not enough history for horizon {horizon}")
    X, Y = _design(tab, org, qsd, qbo_phase), tab[COLS].to_numpy()[org + horizon]
    mx, sx = X.mean(0), X.std(0) + 1e-9
    Z = (X - mx) / sx
    my, sy = Y.mean(0), Y.std(0) + 1e-12
    Ys = (Y - my) / sy
    beta = np.linalg.solve(Z.T @ Z + ridge * len(Z) / 100 * np.eye(Z.shape[1]), Z.T @ Ys)
    resid = Ys - Z @ beta
    return dict(org=org, resid=resid, mean_x=mx, sd_x=sx, beta=beta, mean_y=my, cov=_psd_cov(resid), scale=sy, qbo_sd=qsd, pos=pos, qbo_phase=qbo_phase)


def draw(tab, origin, horizon, m, rng, ridge=3.0, qbo_phase=False):
    """(m, 4) joint draws of the four indices `horizon` months after `origin`, columns in indices.COLS order."""
    tab = calendar(tab)
    f = fit(tab, origin, horizon, ridge, qbo_phase)
    x = (_design(tab, np.array([f["pos"]]), f["qbo_sd"], qbo_phase) - f["mean_x"]) / f["sd_x"]
    mean_s = (x @ f["beta"])[0]
    return f["mean_y"] + f["scale"] * rng.multivariate_normal(mean_s, f["cov"], size=m)


def draw_z(tab, origin, horizon, z, ridge=3.0, qbo_phase=False):
    """As draw(), from given standard normals z (m, 4). The Cholesky factor changes smoothly with the horizon, so the same z at two horizons gives
    matching members. draw() with a repeated seed does not: multivariate_normal uses the SVD, whose vectors change sign and order between horizons."""
    tab = calendar(tab)
    f = fit(tab, origin, horizon, ridge, qbo_phase)
    x = (_design(tab, np.array([f["pos"]]), f["qbo_sd"], qbo_phase) - f["mean_x"]) / f["sd_x"]
    return f["mean_y"] + f["scale"] * ((x @ f["beta"])[0] + np.asarray(z, float) @ np.linalg.cholesky(f["cov"]).T)


def draw_lag(tab, origin, horizon, lag, oni, rng, ridge=3.0):
    """AU-16: ONI `lag` months before the target month, jointly with `oni` (the target month's draws from draw(..., horizon, ...) at the same origin).
    If that month is already observed at the origin it is the observed value; otherwise a draw at horizon - lag whose standardised error has the
    correlation of the two horizons' hindcast residuals with the target's error (was an independent draw)."""
    tab = calendar(tab)
    h2 = horizon - lag
    f = fit(tab, origin, horizon, ridge)
    if h2 <= 0:
        if f["pos"] + h2 < 0:                                         # audit AUD-007: a negative index wrapped to the table end (future data)
            raise ValueError(f"lag {lag} reaches before the start of the index table")
        v = tab["oni"].to_numpy()[f["pos"] + h2]
        if np.isnan(v):
            raise ValueError(f"ONI {lag} months before the target is missing from the index table")
        return np.full(len(oni), v)
    g = fit(tab, origin, h2, ridge)
    _, i, j = np.intersect1d(f["org"], g["org"], return_indices=True)                   # AUD-060: pair residuals by origin month, not by row
    rho = float(np.corrcoef(f["resid"][i, 0], g["resid"][j, 0])[0, 1])
    mean = lambda q: q["mean_y"][0] + q["scale"][0] * ((_design(tab, np.array([q["pos"]]), q["qbo_sd"]) - q["mean_x"]) / q["sd_x"] @ q["beta"])[0, 0]
    sd = lambda q: q["scale"][0] * np.sqrt(q["cov"][0, 0])
    z = (np.asarray(oni, float) - mean(f)) / sd(f)
    return mean(g) + sd(g) * (rho * z + np.sqrt(max(1 - rho * rho, 0.0)) * rng.standard_normal(len(z)))
