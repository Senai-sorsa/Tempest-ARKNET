"""Barometric altimeter bias and radio refractivity (stage 6, module 5, without the gaseous-attenuation part).

* Barometric altitude: what a flight computer that inverts the static pressure with the 1976 International Standard Atmosphere reads, in the troposphere
  z = (T0 / L) (1 - (p / p0)^(R L / g)) and above 11 km z = 11000 - (R T11 / g) ln(p / p11); referenced to the pad (pressure at the first level), which is how dual-deploy altimeters zero
  their AGL altitude. The bias is z_baro_agl - z_true_agl: negative on a warm day (warm air keeps the pressure higher at a given height, so the computer reads too low) and positive on a cold day; it is
  what moves the drogue / main deployment away from the setting.
* Radio refractivity N = 77.6 p / T + 3.73e5 e / T^2 (p, e in hPa, T in K; ITU-R P.453), its vertical gradient, the effective Earth radius factor k = 1 / (1 + R_E dN/dz 1e-6) and the radio
  horizon sqrt(2 k R_E h).
Not implemented: the ITU-R P.676 gaseous attenuation (needs the line tables; it is small below 10 GHz and would be a guess without them).
"""
import numpy as np

T0, P0, L = 288.15, 101325.0, 0.0065
RD, G0, RE = 287.05287, 9.80665, 6371000.0
P11, T11 = 22632.06, 216.65
P20 = P11 * np.exp(-G0 * 9000.0 / (RD * T11))   # audit #39: 20-32 km layer (lapse -1 K/km)
EXP = RD * L / G0


def _isa_high():
    """(base H m, base T K, lapse K/m, base p Pa) of the ISA 1976 layers from 32 km, base pressures chained up from P20."""
    out, h, t, pb = [], 20000.0, T11, P20
    for top, lb in ((32000.0, 0.001), (47000.0, 0.0028), (51000.0, 0.0), (71000.0, -0.0028), (84852.0, -0.002)):
        out.append((h, t, lb, pb)) if h >= 32000.0 else None
        t2 = t + lb * (top - h)
        pb = pb * np.exp(-G0 * (top - h) / (RD * t)) if lb == 0 else pb * (t2 / t) ** (-G0 / (RD * lb))
        h, t = top, t2
    return out


_ISA_HIGH = _isa_high()


def baro_altitude_msl(p, geometric=False):
    """ISA altitude (m) of the static pressure p (Pa). The ISA formulas give GEOPOTENTIAL height; geometric=True (IL-131, opt-in) converts to geometric height z = Re H / (Re - H)
    (the two differ by 51 m at 18 km)."""
    p = np.asarray(p, float)
    tropo = (T0 / L) * (1.0 - (np.clip(p, 1.0, None) / P0) ** EXP)
    strato = 11000.0 - (RD * T11 / G0) * np.log(np.clip(p, 1.0, None) / P11)
    upper = 20000.0 + (T11 / -0.001) * (1.0 - (np.clip(p, 1.0, None) / P20) ** (RD * -0.001 / G0))
    h = np.where(p >= P11, tropo, np.where(p >= P20, strato, upper))
    for hb, tb, lb, pb in _ISA_HIGH:                                   # blueprint item 6: the 32-84.852 km ISA layers (p >= P32 unchanged)
        pc = np.clip(p, 1e-3, None)
        hl = hb - (RD * tb / G0) * np.log(pc / pb) if lb == 0 else hb + (tb / lb) * ((pc / pb) ** (-RD * lb / G0) - 1.0)
        h = np.where(p < pb, hl, h)
    return RE * h / (RE - h) if geometric else h


def saturation_vapour_hpa(T):
    t = np.asarray(T, float) - 273.15
    return 6.1121 * np.exp((18.678 - t / 234.5) * (t / (257.14 + t)))


def compute(z_true_m, pressure_Pa, temp_K, rh_pct=None, geometric=True):
    """Profiles (nz,) or (N, nz) from the first level up (the first level is the pad). -> dict: z_true_agl_m, z_baro_msl_m, z_baro_agl_m, altimeter_bias_m, refractivity_N, dN_dz_per_km,
    k_factor, radio_horizon_km."""
    z = np.asarray(z_true_m, float)
    if z.ndim != 1 or z.size < 2:                                                                            # audit S1-11: gradient needs two levels
        raise ValueError("compute needs a 1-D height grid with at least two levels")
    p = np.atleast_2d(np.asarray(pressure_Pa, float))
    T = np.atleast_2d(np.asarray(temp_K, float))
    z_agl = z - z[0]
    zb = baro_altitude_msl(p, geometric)
    zb_agl = zb - zb[:, :1]
    e = np.zeros_like(T) if rh_pct is None else np.clip(np.atleast_2d(np.asarray(rh_pct, float)), 0, 100) / 100.0 * saturation_vapour_hpa(T)
    N = 77.6 * (p / 100.0) / T + 3.73e5 * e / T ** 2
    dN = np.gradient(N, z, axis=1)                                                                           # per metre
    den = 1.0 + RE * dN * 1e-6
    with np.errstate(divide="ignore"):
        k = 1.0 / den
    kh = np.where(den > 0.05, np.clip(k, 0.2, 20.0), 20.0)                                                   # Gemini 2026-11-20: ducting (dN/dz <= -157 /km) -> long horizon, not the 0.2 floor
    horizon = np.sqrt(2.0 * kh * RE * np.maximum(z_agl, 0.0)[None, :]) / 1000.0
    return dict(z_true_agl_m=z_agl, z_baro_msl_m=zb, z_baro_agl_m=zb_agl, altimeter_bias_m=zb_agl - z_agl[None, :], refractivity_N=N, dN_dz_per_km=dN * 1000.0, k_factor=k, radio_horizon_km=horizon,
                trapping=den <= 0.0)                                                                         # audit S1-11: k <= 0 / inf means ducting, flag it
