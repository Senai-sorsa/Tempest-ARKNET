"""Track 1 (0-30 m): Anemometer Dead-Band Censoring Mask (<1.543 m/s) & Detached Seasonal-EMA Mundlak Offsets.

Enforces Forensic Law #2 (task_086: apparent static site bias is mostly ASOS 3-kt = 1.543 m/s dead-band censoring)
and Collision C2 (no-overinflation guard <= 1.35x on 10 m high winds > 8 m/s).
"""
from __future__ import annotations

import numpy as np

DEADBAND_MS = 1.543333  # 3 knots ASOS/METAR reporting threshold


def deadband_censor_mask(obs_speed_ms: np.ndarray, threshold_ms: float = DEADBAND_MS) -> np.ndarray:
    """Return bool mask: True where observation is left-censored at/below anemometer dead-band."""
    s = np.asarray(obs_speed_ms, dtype=np.float64)
    return np.isfinite(s) & (s <= float(threshold_ms))


def detached_seasonal_ema_mundlak(
    obs: np.ndarray,
    site_id: np.ndarray,
    doy: np.ndarray,
    alpha: float = 0.08,
    uncensored_mask: np.ndarray | None = None,
) -> np.ndarray:
    """Causal, detached per-site seasonal EMA site offset (strictly uses prior observations only -> zero leakage)."""
    y = np.asarray(obs, dtype=np.float64)
    sid = np.asarray(site_id)
    d = np.asarray(doy, dtype=np.float64)
    use = np.isfinite(y) if uncensored_mask is None else (np.isfinite(y) & np.asarray(uncensored_mask, dtype=bool))
    out = np.zeros_like(y, dtype=np.float64)
    state: dict[tuple, float] = {}
    for i in range(len(y)):
        season = int((d[i] % 366.0) // 91.5)  # 0..3 meteorological quarter
        key = (sid[i].item() if hasattr(sid[i], "item") else sid[i], season)
        out[i] = state.get(key, 0.0)
        if use[i]:
            prev = state.get(key, y[i])
            state[key] = (1.0 - alpha) * prev + alpha * y[i]
    return out


def check_c2_high_wind_guard(pred_10m_ms: np.ndarray, obs_10m_ms: np.ndarray, thr_ms: float = 8.0, cap: float = 1.35) -> dict:
    """Collision C2 guard: verify 10 m wind >8 m/s exceedance rate ratio stays <= 1.35x observed."""
    p = np.asarray(pred_10m_ms, dtype=np.float64)
    o = np.asarray(obs_10m_ms, dtype=np.float64)
    ok = np.isfinite(o)
    p = p[ok]
    o = o[ok]
    p_rate = float((p > thr_ms).mean()) if p.size else 0.0
    o_rate = float((o > thr_ms).mean()) if o.size else 0.0
    ratio = (p_rate / o_rate) if o_rate > 1e-9 else float("nan")
    passed = bool(np.isfinite(ratio) and ratio <= cap)
    return {"pred_gt8_rate": p_rate, "obs_gt8_rate": o_rate, "ratio": ratio, "cap": cap, "pass": passed}
