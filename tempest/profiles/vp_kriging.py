"""V3-09: variance-preserving (VP) kriging between sample columns.

A plain weighted mean of K ensemble columns keeps the mean right but shrinks the spread: two independent
unit-variance columns averaged at the midpoint have variance 0.5. VP blending takes the weighted mean of the
column means, blends the anomalies with the same weights, and rescales the blended anomaly per column of D
so its variance equals the weighted mean of the column variances. Opt-in utility; nothing calls it by default.
"""
import numpy as np


def kriging_weights(xy_km, target_km, corr_km=300.0):
    """Ordinary kriging weights (sum 1) for K column positions xy_km (K, 2) at target_km (2,), exponential
    correlation exp(-d / corr_km). Exact at a column position."""
    xy = np.asarray(xy_km, float)
    t = np.asarray(target_km, float)
    K = len(xy)
    if K == 1:
        return np.ones(1)
    d = np.linalg.norm(xy[:, None] - xy[None], axis=-1)
    c = np.exp(-d / corr_km)
    A = np.ones((K + 1, K + 1))
    A[:K, :K], A[K, K] = c, 0.0
    b = np.append(np.exp(-np.linalg.norm(xy - t, axis=1) / corr_km), 1.0)
    return np.linalg.solve(A, b)[:K]


def vp_blend(samples, w, eps=1e-12):
    """samples (K, n, D) ensembles at K columns, w (K,) weights summing to 1 -> (n, D). The mean is the weighted
    mean of column means; the anomaly variance per D is the weighted mean of the column variances."""
    s = np.asarray(samples, float)
    w = np.asarray(w, float)
    if s.ndim != 3 or len(w) != len(s):
        raise ValueError("samples must be (K, n, D) with one weight per column")
    if not np.isclose(w.sum(), 1.0):
        raise ValueError("weights must sum to 1")
    mu = s.mean(1)                                   # (K, D)
    a = s - mu[:, None]
    m = np.tensordot(w, mu, 1)                       # (D,)
    ab = np.tensordot(w, a, 1)                       # (n, D)
    target = np.tensordot(np.abs(w), a.var(1), 1) / np.abs(w).sum()
    got = ab.var(0)
    return m + ab * np.sqrt(target / np.maximum(got, eps))
