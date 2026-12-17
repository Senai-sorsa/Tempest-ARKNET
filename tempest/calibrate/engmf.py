"""V3-14 (docs/plans/V3_WORKPLAN.md, Track 6): day-of-launch update of an ensemble column on a few point readings.

enkf_update  - the Gaussian (perturbed-observation EnKF) update: the linear-Gaussian conditioning Launch.observe does in its
               copula's normal space, applied to the members directly. The baseline.
engmf_update - the ensemble Gaussian mixture filter (Anderson & Anderson 1999; Liu, Ait-El-Fquih & Hoteit 2016): each member
               is a Gaussian kernel with covariance beta * Sigma; the kernels are reweighted by the likelihood of the readings,
               each is Kalman-updated with the kernel covariance, and M new members are drawn from the weighted posterior
               mixture (systematic resampling + a perturbed-observation draw inside the chosen kernel). beta -> 1 with flat
               weights is the EnKF; small beta keeps non-Gaussian (e.g. inversion / no-inversion) structure.

X: (M, D) members (NaN allowed: filled with the level mean for the statistics, kept NaN in the output); obs_idx: the D-indices
observed; y: readings; r: their error sd. loc: optional (D, p) taper multiplying Sigma H' (e.g. vertical localisation)."""
import numpy as np


def _prep(X, obs_idx, loc):
    X = np.asarray(X, float)
    mu = np.nanmean(X, 0)
    mu = np.where(np.isfinite(mu), mu, 0.0)
    A = np.where(np.isfinite(X), X - mu, 0.0)
    M = len(X)
    HA = A[:, obs_idx]
    PHt = A.T @ HA / (M - 1)                                  # (D, p) = Sigma H'
    if loc is not None:
        PHt = PHt * loc
    HPHt = HA.T @ HA / (M - 1)                                # (p, p)
    return X, mu, A, PHt, HPHt


def enkf_update(X, obs_idx, y, r, rng, loc=None):
    X, mu, A, PHt, HPHt = _prep(X, obs_idx, loc)
    R = np.diag(np.asarray(r, float) ** 2)
    K = PHt @ np.linalg.inv(HPHt + R)                         # (D, p)
    Hx = np.where(np.isfinite(X[:, obs_idx]), X[:, obs_idx], mu[obs_idx])
    e = rng.standard_normal((len(X), len(obs_idx))) * np.asarray(r, float)
    return X + (np.asarray(y, float)[None] + e - Hx) @ K.T


def engmf_update(X, obs_idx, y, r, beta, rng, loc=None, return_ess=False):
    X, mu, A, PHt, HPHt = _prep(X, obs_idx, loc)
    M = len(X)
    r = np.asarray(r, float); y = np.asarray(y, float)
    S = beta * HPHt + np.diag(r ** 2)
    Si = np.linalg.inv(S)
    K = beta * PHt @ Si                                       # kernel gain (D, p)
    Hx = np.where(np.isfinite(X[:, obs_idx]), X[:, obs_idx], mu[obs_idx])
    d = y[None] - Hx                                          # (M, p) innovations
    ll = -0.5 * np.einsum("ip,pq,iq->i", d, Si, d)
    w = np.exp(ll - ll.max()); w /= w.sum()
    pick = np.searchsorted(np.cumsum(w), (rng.random() + np.arange(M)) / M).clip(0, M - 1)   # systematic resampling
    centre = X[pick] + d[pick] @ K.T                          # updated kernel means
    j = rng.integers(0, M, M)                                  # a kernel-covariance draw: sqrt(beta) * an ensemble anomaly
    eta = np.sqrt(beta) * A[j]
    e = rng.standard_normal((M, len(obs_idx))) * r
    out = centre + eta - (eta[:, obs_idx] + e) @ K.T          # covariance (I - KH) beta Sigma
    return (out, float(1.0 / np.sum(w ** 2))) if return_ess else out


def hybrid_update(X, obs_idx, y, r, beta, rng, a, loc=None):
    """Localised EnGMF (0p1 variant): the EnGMF members where a = 1 (near the readings), the EnKF members where a = 0 (aloft,
    where resampling on a surface reading only costs diversity), blended in between as mean + (a dg + (1 - a) dk) / sqrt(a^2 +
    (1 - a)^2) (dg / dk departures from each update's mean; keeps the variance of independent draws). a: (D,) in [0, 1]."""
    a = np.asarray(a, float)
    k = enkf_update(X, obs_idx, y, r, rng, loc=loc)            # first: with the same rng it equals enkf_update where a = 0
    g = engmf_update(X, obs_idx, y, r, beta, rng, loc=loc)
    mg, mk = np.nanmean(g, 0), np.nanmean(k, 0)
    m = a * mg + (1 - a) * mk
    with np.errstate(invalid="ignore"):
        mid = m + (a * (g - mg) + (1 - a) * (k - mk)) / np.sqrt(a ** 2 + (1 - a) ** 2)
    return np.where(a == 0, k, np.where(a == 1, g, mid))      # exact at the ends (no 0 * NaN leaking a resampled gap aloft)
