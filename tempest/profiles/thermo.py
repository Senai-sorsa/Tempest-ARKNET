"""Pressure, density and speed of sound along a profile, derived (not learned) from T, RH and surface pressure.

    from tempest.profiles.thermo import column
    out = column(HEIGHTS, T, RH, sp, t2m, rh2m, z_sfc)   # dict of p (Pa), rho (kg/m3), a (m/s), q (kg/kg), tv (K)

Decision (docs/plans/PLAN.md): pressure is derived by hypsometric integration of the sampled T and RH, so a sampled
profile is hydrostatically consistent by construction. The generator does not learn pressure aloft.
Layer by layer from the surface: ln p_top = ln p_bottom - g dz / (Rd Tv), with Tv the mean virtual temperature of the
layer and g(z) = g0 (R/(R+z))^2 at the layer mid-height above sea level. Humidity needs p, and p needs Tv, so
q is computed twice (one fixed-point pass; the second pass changes p by under 0.01 %).
RH is over liquid water, the same convention as the profiles (to_heights.liquid_rh). All arrays broadcast over leading
dimensions; heights are metres above ground.
"""
import numpy as np

RD, RV, G0, R_EARTH, GAMMA = 287.05, 461.5, 9.80665, 6371000.0, 1.4
EPS = RD / RV
CP = 1004.0   # V3 s1.14: dry-air cp of the fitted pieces (N^2, subgrid FR4, thermals); derived.CPD 1004.68 is the precise value of the derived extras and gram theta


def es_liquid(t):
    """Saturation vapour pressure over liquid water (Pa), T in K (same formula as to_heights.liquid_rh)."""
    return 611.21 * np.exp(17.502 * (t - 273.16) / (t - 32.19))


def mixing_q(t, rh, p):
    """Specific humidity (kg/kg) from T (K), RH over liquid water (%), p (Pa)."""
    e = np.minimum(np.clip(rh, 0, 100) / 100.0 * es_liquid(t), 0.99 * p)   # blueprint A-2: es > p at low p (>45 km) made q < 0
    return EPS * e / (p - (1 - EPS) * e)


def virtual_t(t, q):
    return t * (1 + (RV / RD - 1) * q)


def gravity(z_asl):
    """Gravity (m/s2) at geometric height above sea level (m)."""
    return G0 * (R_EARTH / (R_EARTH + z_asl)) ** 2


WGS84_A, WGS84_F = 6378137.0, 1 / 298.257223563
WGS84_E2, WGS84_GE, WGS84_K, WGS84_M = WGS84_F * (2 - WGS84_F), 9.7803253359, 0.00193185265241, 0.00344978650684


def gravity_wgs84(lat_deg, h):
    """I23 (opt-in output; column() keeps gravity()): WGS84 normal gravity (m/s2) at geodetic latitude and height h (m)
    above the ellipsoid. Somigliana on the ellipsoid, then the second-order height series (NIMA TR8350.2 eq. 4-1, 4-3)."""
    s2 = np.sin(np.radians(lat_deg)) ** 2; h = np.asarray(h, float)
    g0 = WGS84_GE * (1 + WGS84_K * s2) / np.sqrt(1 - WGS84_E2 * s2)
    return g0 * (1 - 2 / WGS84_A * (1 + WGS84_F + WGS84_M - 2 * WGS84_F * s2) * h + 3 * h ** 2 / WGS84_A ** 2)


def geocentric(lat_deg):
    """I23: geodetic latitude (deg) -> (geocentric latitude in deg, geocentric radius of the WGS84 ellipsoid in m)."""
    phi = np.radians(lat_deg); b = WGS84_A * (1 - WGS84_F)
    c, s = np.cos(phi), np.sin(phi)
    r = np.sqrt(((WGS84_A ** 2 * c) ** 2 + (b ** 2 * s) ** 2) / ((WGS84_A * c) ** 2 + (b * s) ** 2))
    return np.degrees(np.arctan((1 - WGS84_E2) * np.tan(phi))), r


def viscosity(t):
    """GX13: dynamic viscosity of dry air (Pa s), Sutherland's law with the US Standard Atmosphere 1976 constants."""
    t = np.asarray(t, float)
    return 1.458e-6 * t ** 1.5 / (t + 110.4)


def conductivity(t):
    """GX13: thermal conductivity of dry air (W/(m K)), US Standard Atmosphere 1976 eq. 53."""
    t = np.asarray(t, float)
    return 2.64638e-3 * t ** 1.5 / (t + 245.4 * 10.0 ** (-12.0 / t))


def freezing_levels(z, T, t0=273.15):
    """GX12: every 0 C crossing of a profile, linear between levels. z (L,) m, T (..., L) K ->
    (lowest, highest, count): heights of the lowest / highest crossing (NaN when there is none) and the number of crossings.
    A surface below 0 C with no crossing gives count 0 and NaN; an inversion gives up to 3 crossings."""
    z = np.asarray(z, float); d = np.asarray(T, float) - t0
    a, b = d[..., :-1], d[..., 1:]
    x = ((a > 0) != (b > 0)) & np.isfinite(a) & np.isfinite(b)    # sign change between levels k and k+1 (AUD-036: NaN levels never cross)
    zc = np.where(x, z[:-1] + (z[1:] - z[:-1]) * a / np.where(x, a - b, 1.0), np.nan)
    n = x.sum(-1)
    lo = np.where(n > 0, np.take_along_axis(zc, np.argmax(x, -1)[..., None], -1)[..., 0], np.nan)
    hi = np.where(n > 0, np.take_along_axis(zc, (x.shape[-1] - 1 - np.argmax(x[..., ::-1], -1))[..., None], -1)[..., 0], np.nan)
    return lo, hi, n


def icing_flags(T, rh, rh_sat=98.0, rh_ice=85.0, tdd_max=None):
    """GX12: per level (saturated, icing_risk). saturated = RH over liquid >= rh_sat; icing_risk = -20 C <= T <= 0 C and
    RH over liquid >= rh_ice (supercooled-cloud proxy, not a forecast of icing).
    tdd_max (opt-in, GX12b): icing_risk uses dew-point depression T - Td <= tdd_max K instead of rh_ice; 4 K beat the
    T-only flag against PIREPs 2022-23 (Peirce +0.33 vs +0.27) where rh_ice 85 did not (+0.24); MASTER_PLAN 0fd."""
    T = np.asarray(T, float); rh = np.asarray(rh, float); cold = (T >= 253.15) & (T <= 273.15)
    if tdd_max is None:
        return rh >= rh_sat, cold & (rh >= rh_ice)
    g = np.log(np.maximum(rh, 1e-3) / 100 * es_liquid(T) / 611.21)   # invert es_liquid at e = rh * es(T)
    return rh >= rh_sat, cold & (T - (17.502 * 273.16 - 32.19 * g) / (17.502 - g) <= tdd_max)


def column(z_agl, T, rh, ps, t_sfc=None, rh_sfc=None, z_sfc=0.0, lat=None, tol=None, max_pass=8):
    """Heights above ground (n,), T (..., n) K, RH (..., n) %, surface pressure ps (...) Pa ->
    dict(p, rho, a, q, tv), each (..., n). The first layer runs from the surface (t_sfc, rh_sfc; default the first
    level's values) to z_agl[0]. z_sfc (m, scalar or (...)) is the site elevation, used only for gravity.
    V3 s2.10 (opt-in): lat (deg) -> WGS84 normal gravity (gravity_wgs84, z_sfc + z taken as the ellipsoid height) instead
    of gravity(); tol (Pa) -> Tv / p fixed-point passes until max |dp| < tol (RuntimeError after max_pass passes)
    instead of the fixed 2 passes. Defaults: the 2-pass gravity() result, unchanged."""
    z_agl = np.asarray(z_agl, np.float64)
    T, rh, ps = (np.asarray(x, np.float64) for x in (T, rh, ps))
    t0 = T[..., 0] if t_sfc is None else np.asarray(t_sfc, np.float64)
    r0 = rh[..., 0] if rh_sfc is None else np.asarray(rh_sfc, np.float64)
    zs = np.asarray(z_sfc, np.float64)
    z_edges = np.concatenate([[0.0], z_agl])                       # (n+1,)
    dz = np.diff(z_edges)
    zmid = zs[..., None] + 0.5 * (z_edges[1:] + z_edges[:-1])
    g = gravity(zmid) if lat is None else gravity_wgs84(np.asarray(lat, np.float64)[..., None], zmid)  # (..., n) mid-layer gravity
    t_all = np.concatenate([t0[..., None], T], -1)                 # (..., n+1) layer edges
    r_all = np.concatenate([r0[..., None], rh], -1)
    # pass 1: dry-virtual guess (Tv = T) with the pressure it gives; pass 2: the humidity from that pressure
    p = None
    tv = t_all
    for i in range(2 if tol is None else max_pass + 1):
        inc = g * dz / (RD * 0.5 * (tv[..., 1:] + tv[..., :-1]))
        p_new = ps[..., None] * np.exp(-np.concatenate([np.zeros_like(inc[..., :1]), np.cumsum(inc, -1)], -1))
        if tol is not None and p is not None and np.nanmax(np.abs(p_new - p), initial=0.0) < tol:
            break                                                  # Tv from the last pass's p is consistent with p
        if tol is not None and i == max_pass:
            raise RuntimeError(f"column: hydrostatic passes not converged to {tol} Pa in {max_pass}")
        p = p_all = p_new
        q_all = mixing_q(t_all, r_all, p_all)
        tv = virtual_t(t_all, q_all)
    column.passes = i + 1                                          # diagnostic: integrations done in the last call
    p, q, tvl = p_all[..., 1:], q_all[..., 1:], tv[..., 1:]
    return dict(p=p, rho=p / (RD * tvl), a=np.sqrt(GAMMA * RD * tvl), q=q, tv=tvl)
