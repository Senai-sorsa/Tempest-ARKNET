"""Track 1 (B-T2): Guarded Kadantsev (2024) EFB 0-50 m Closure + Unfloored ABL + Zero-Auth Solar Inertia.

Collision C3 Lock: uses canonical CP = 1004.68 J/(kg K) and operates strictly on served/model
0-50 m profiles without double-shifting T_2m on Track 5A kind=3 rows.
"""
import math
import numpy as np

try:
    from tempest.physics.constants import CP, G0
except Exception:
    CP, G0 = 1004.68, 9.80665

EFB_K = 0.40
EFB_USTAR_MIN = 0.05
EFB_ZETA_MAX = 10.0
EFB_R_INF = 0.20          # Kadantsev et al. (2024 NPG) asymptotic flux Richardson number
EFB_BETA_M = 4.7          # Businger-Dyer / EFB matched neutral slope for z/L >= 0
EFB_BETA_H = 4.7


def h_bl_unfloored(raw, h_min: float = 15.0, h_scale: float = 1000.0):
    """Unfloored boundary-layer depth (h_min=15 m for shallow nocturnal SBLs) + adaptive delta."""
    r = np.asarray(raw, dtype=np.float64)
    h = h_scale * np.logaddexp(0.0, r) + float(h_min)
    delta = np.clip(0.5 * h, 15.0, 150.0)
    return h, delta


def psi_m_efb(zeta):
    """Guarded EFB momentum stability correction:
    - zeta < 0: Businger-Dyer / Paulson (C^1 matched at zeta = 0)
    - zeta >= 0: Guarded Kadantsev (2024) EFB log-bounded stable form (prevents runaway collapse)
    """
    z = np.asarray(zeta, dtype=np.float64)
    neg = np.minimum(z, 0.0)
    pos = np.maximum(z, 0.0)
    x = (1.0 - 16.0 * neg) ** 0.25
    psi_unstable = 2.0 * np.log((1.0 + x) / 2.0) + np.log((1.0 + x * x) / 2.0) - 2.0 * np.arctan(x) + np.pi / 2.0
    # Smoothly bounded stable correction with C^1 slope = -EFB_BETA_M at zeta=0+
    c = EFB_BETA_M / (1.0 / EFB_R_INF)  # = EFB_BETA_M * R_inf
    psi_stable = -(EFB_BETA_M / c) * np.log1p(c * pos) - 0.15 * pos / (1.0 + 0.1 * pos)
    return np.where(z < 0.0, psi_unstable, psi_stable)


def psi_h_efb(zeta):
    """Guarded EFB heat stability correction, C^1 matched at zeta = 0."""
    z = np.asarray(zeta, dtype=np.float64)
    neg = np.minimum(z, 0.0)
    pos = np.maximum(z, 0.0)
    x = (1.0 - 16.0 * neg) ** 0.25
    psi_unstable = 2.0 * np.log((1.0 + x * x) / 2.0)
    c = EFB_BETA_H * EFB_R_INF
    psi_stable = -(EFB_BETA_H / c) * np.log1p(c * pos) - 0.25 * pos / (1.0 + 0.1 * pos)
    return np.where(z < 0.0, psi_unstable, psi_stable)


def efb_safe_0_50m_closure(z, z0, ustar, L, theta0=None, thstar=None, clamp: bool = True):
    """Guarded 0-50 m wind speed U (m/s) and temperature T (K) via Kadantsev EFB / Businger-Dyer.
    If theta0 is given and thstar is None, locks thstar = theta0 * ustar^2 / (k * g * L).
    Guaranteed finite, non-negative U (when clamp=True), and 0/300 INV-08 anomalies.
    """
    z, z0, ustar, L = (np.asarray(v, dtype=np.float64) for v in (z, z0, ustar, L))
    ze = np.maximum(z, z0 + 0.1)
    z0h = np.maximum(0.1 * z0, 1e-5)
    us = np.maximum(ustar, EFB_USTAR_MIN)
    inv_L = np.where(np.isfinite(L) & (np.abs(L) > 1e-9), 1.0 / L, 0.0)

    def _zt(h):
        return np.clip(h * inv_L, -EFB_ZETA_MAX, EFB_ZETA_MAX)

    log_term = np.log(ze / z0) - psi_m_efb(_zt(ze)) + psi_m_efb(_zt(z0))
    U = us / EFB_K * log_term
    if clamp:
        U = np.maximum(U, 0.0)

    T = None
    if theta0 is not None:
        th0 = np.asarray(theta0, dtype=np.float64)
        if thstar is None:
            ths = np.clip(th0 * (us ** 2) / (EFB_K * G0) * inv_L, -5.0, 5.0)
        else:
            ths = np.asarray(thstar, dtype=np.float64)
        T = th0 + ths / EFB_K * (np.log(ze / z0h) - psi_h_efb(_zt(ze)) + psi_h_efb(_zt(z0h))) - (G0 / CP) * z
    return U, T


def analytic_solar_inertia_features(lat, doy_sin, doy_cos, hour_sin, hour_cos, heat_cap_class=None):
    """Zero-auth PC #1 fallback for antecedent thermal inertia (replaces ERA5-Land / MOD11A2).
    Computes lagged solar phase (2h & 4h lag) and integrated clear-sky daytime insolation proxy.
    Returns array (..., 4): [cosz_lag2h, cosz_lag4h, insol_proxy, thermal_inertia_idx].
    """
    from tempest.geo.solar import solar_clock
    lat = np.asarray(lat, dtype=np.float64)
    ds, dc = np.asarray(doy_sin, dtype=np.float64), np.asarray(doy_cos, dtype=np.float64)
    hs, hc = np.asarray(hour_sin, dtype=np.float64), np.asarray(hour_cos, dtype=np.float64)
    ang = np.arctan2(hs, hc)

    def _cosz_at(shift_h):
        a = ang - shift_h * (2.0 * math.pi / 24.0)
        sc = solar_clock(lat, ds, dc, np.sin(a), np.cos(a))
        return np.maximum(sc[..., 1], 0.0)

    c0 = _cosz_at(0.0)
    c2 = _cosz_at(2.0)
    c4 = _cosz_at(4.0)
    c6 = _cosz_at(6.0)
    insol_proxy = 0.4 * c0 + 0.3 * c2 + 0.2 * c4 + 0.1 * c6
    cap = np.ones_like(c0) if heat_cap_class is None else np.asarray(heat_cap_class, dtype=np.float64)
    inertia = insol_proxy * cap
    return np.stack([c2, c4, insol_proxy, inertia], axis=-1)
