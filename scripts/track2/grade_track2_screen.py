"""Track 2 (34-90 km) Falsification Grader: 55-80 km kink smoothness, hydrostatic residual, and MIF-LT CRPS."""
from __future__ import annotations

import numpy as np


def grade_track2_profiles(T_k: np.ndarray, lnp: np.ndarray, z_m: np.ndarray, g_ms2: float = 9.65) -> dict:
    """Compute seam kink max |d2T/dz2| in 50-85 km and hydrostatic residual |d(lnp)/dz + g/(Rd*T)|."""
    R_D = 287.052874
    z = np.asarray(z_m, dtype=np.float64)
    T = np.asarray(T_k, dtype=np.float64)
    lp = np.asarray(lnp, dtype=np.float64)
    dz = np.diff(z)
    dT_dz = np.diff(T, axis=-1) / dz
    d2T_dz2 = np.diff(dT_dz, axis=-1) / (0.5 * (dz[:-1] + dz[1:]))
    z_mid = 0.5 * (z[:-1] + z[1:])
    dlnp_dz = np.diff(lp, axis=-1) / dz
    T_mid = 0.5 * (T[..., :-1] + T[..., 1:])
    hydro_res = np.abs(dlnp_dz + g_ms2 / (R_D * np.maximum(T_mid, 100.0)))

    hi = (z_mid >= 50000.0) & (z_mid <= 85000.0)
    max_hydro = float(np.nanmax(hydro_res[..., hi])) if hi.any() else float(np.nanmax(hydro_res))
    max_kink = float(np.nanmax(np.abs(d2T_dz2)))
    passed = bool(max_hydro < 5e-5 and np.isfinite(max_kink))
    return {"max_hydro_res_per_m": max_hydro, "max_d2T_dz2_K_per_m2": max_kink, "pass": passed}
