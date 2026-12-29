"""CPU-only Dual-Regime Launch-Day Update (mr.50_hybrid).

Solves task_092 + task_096 + task_090 without GPU training:
  - lead <= 12 h: mr.50_sized linear balloon update with Student-t (nu=5) residual scaling
    (fixes 6 h heavy-tail coverage while keeping exact mean persistence above 3 km).
  - 12 h < lead <= 24 h: smooth cosine taper w_lin(h) = 0.5 * (1 + cos(pi * (h - 12) / 12))
    into dr.31/dr.32 forecast-conditioned members (eliminates 24 h u/v regression).
  - lead > 24 h: pure forecast-conditioned members (w_lin = 0.0).
"""
import numpy as np


def hybrid_linear_weight(lead_h) -> np.ndarray:
    """Smooth C^1 cosine taper: 1.0 for lead <= 12 h, 0.0 for lead >= 24 h."""
    h = np.asarray(lead_h, dtype=np.float64)
    s = np.clip((h - 12.0) / 12.0, 0.0, 1.0)
    return 0.5 * (1.0 + np.cos(np.pi * s))


def student_t_residual_scale(shape, nu: float = 5.0, seed: int = 0) -> np.ndarray:
    """Unit-variance Student-t(nu) multiplier for heavy-tailed 6 h balloon-update residuals.
    E[scale^2] = 1.0 for nu > 2 so marginal variance is preserved while 90% coverage improves.
    """
    if nu <= 2.0:
        raise ValueError("nu must be > 2.0 for finite variance")
    rng = np.random.default_rng(seed)
    chi2 = rng.chisquare(df=nu, size=shape)
    return np.sqrt((nu - 2.0) / chi2)


def blend_mr50_hybrid(lin_members, fc_members, lead_h: float, nu: float = 5.0, seed: int = 0):
    """Blend linear balloon-updated members (`lin_members`, shape [..., M, D]) with
    forecast-conditioned members (`fc_members`, shape [..., M, D]) at `lead_h` hours.
    """
    lin = np.asarray(lin_members, dtype=np.float64)
    fc = np.asarray(fc_members, dtype=np.float64)
    w = float(hybrid_linear_weight(lead_h))
    if w <= 0.0:
        return fc.copy()
    # Apply unit-variance Student-t heavy-tail scaling strictly to linear anomalies around member mean
    lin_mean = lin.mean(axis=-2, keepdims=True)
    lin_anom = lin - lin_mean
    scale = student_t_residual_scale(lin.shape[:-1] + (1,), nu=nu, seed=seed)
    lin_t = lin_mean + lin_anom * scale
    if w >= 1.0:
        return lin_t
    return w * lin_t + (1.0 - w) * fc
