"""V3-02 (row 0ov): derived thermodynamic, gas, transport and optical properties from T, p, q (opt-in; pure functions).

    from tempest.profiles.derived import properties
    out = properties(T, p, q)          # dict of arrays, same shape as T (K, Pa, kg/kg)

Moist air is treated as an ideal mixture of dry air (Md = 28.9644 g/mol, US76) and water vapour (18.01528 g/mol).
Below ~85 km composition is fixed, so gamma, cp and Mw vary only through moisture (and the weak T dependence of the
dry-air cp, ignored: < 0.3 % below 1000 K). Upper-atmosphere dissociation belongs to the V3-04 MSIS splice.
Transport: Sutherland viscosity and US76 conductivity (tempest.profiles.thermo). Refractivity: Smith-Weintraub
radio form (N = 77.6 p_d / T + 64.8 e / T + 3.776e5 e / T^2, p in hPa, Rueger 2002 "best average" constants) and
the optical (dry, no water term) N_opt = 77.6 p / T * (1 + 7.52e-3 / lambda^2), lambda = 0.633 um.
"""
import numpy as np

from tempest.profiles.thermo import EPS, RD, RV, conductivity, es_liquid, viscosity

MD, MV, R_UNIV, CPD, CPV, K_BOLTZ = 28.9644e-3, 18.01528e-3, 8.314462618, 1004.68, 1846.1, 1.380649e-23
G0 = 9.80665


def vapour_pressure(p, q):
    """e (Pa) from p (Pa) and specific humidity q (kg/kg)."""
    q = np.asarray(q, float)
    return q * np.asarray(p, float) / (EPS + (1 - EPS) * q)


def dewpoint(e):
    """Dewpoint (K) over liquid water: inverse of thermo.es_liquid (same Magnus constants)."""
    lnr = np.log(np.maximum(np.asarray(e, float), 1e-6) / 611.21)
    return (273.16 * 17.502 - 32.19 * lnr) / (17.502 - lnr)


def lcl_temperature(T, Td):
    """Bolton (1980) eq. 15: temperature at the lifting condensation level (K)."""
    return 1.0 / (1.0 / (Td - 56.0) + np.log(T / Td) / 800.0) + 56.0


def properties(T, p, q, wavelength_um=0.633):
    T, p = np.asarray(T, float), np.asarray(p, float)
    q = np.clip(np.asarray(q, float), 0.0, 0.5)
    e = vapour_pressure(p, q)
    r = q / (1 - q)                                                     # mixing ratio
    tv = T * (1 + (RV / RD - 1) * q)
    rho = p / (RD * tv)
    xv = e / p                                                          # vapour mole fraction
    mw = (1 - xv) * MD + xv * MV
    r_spec = R_UNIV / mw
    cp = (1 - q) * CPD + q * CPV
    cv = cp - r_spec
    gamma = cp / cv
    a = np.sqrt(gamma * r_spec * T)
    kappa = RD / CPD
    theta = T * (1e5 / p) ** kappa
    td = dewpoint(e)
    tl = lcl_temperature(T, np.minimum(td, T))
    # Bolton (1980) eq. 43 equivalent potential temperature (r in kg/kg)
    theta_e = (T * (1e5 / p) ** (0.2854 * (1 - 0.28 * r))
               * np.exp((3.376 / tl - 0.00254) * 1e3 * r * (1 + 0.81 * r)))
    mu = viscosity(T)
    nu = mu / rho
    k = conductivity(T)
    a_unit_re = rho * a / mu                                            # unit Reynolds number per Mach (1/m)
    ph, eh = p / 100.0, e / 100.0
    n_radio = 77.6 * (ph - eh) / T + 64.8 * eh / T + 3.776e5 * eh / T ** 2
    n_opt = 77.6 * ph / T * (1 + 7.52e-3 / wavelength_um ** 2)
    return {"tv": tv, "rho": rho, "theta": theta, "theta_e": theta_e, "scale_height": r_spec * T / G0,
            "mw": mw, "r_specific": r_spec, "cp": cp, "cv": cv, "gamma": gamma, "a": a,
            "mu": mu, "nu": nu, "k": k, "re_per_m_per_mach": a_unit_re,
            "e": e, "q": q, "r": r, "td": td, "rh_liquid": 100 * e / es_liquid(T), "t_lcl": tl,
            "z_lcl_above_parcel": (T - tl) / (G0 / cp),                  # dry-adiabatic ascent to the LCL (m)
            "n_radio": n_radio, "n_optical": n_opt, "number_density": p / (K_BOLTZ * T)}


# V3-03 (row 0ov): dry-air volume fractions (US76 N2 / O2 / Ar) and trace gases with a linear global-mean trend
# (NOAA GML annual means, 2000 -> 2024: CO2 369.7 -> 422.8 ppm, CH4 1.773 -> 1.930 ppm, N2O 0.316 -> 0.337 ppm).
# Fine below the homopause (~85 km); above it use tempest.output.upper_msis.column (diffusive separation).
# O3 and CO need a (lat, month, z) climatology table: Stage 2.
DRY_VMR = {"N2": 0.78084, "O2": 0.209476, "Ar": 0.00934}
TRACE_2000 = {"CO2": (369.7e-6, 2.2125e-6), "CH4": (1.773e-6, 6.54e-9), "N2O": (0.316e-6, 8.75e-10)}   # (2000 value, per year)


def composition(T, p, q, year=2024.0):
    """Number densities (m^-3) of N2, O2, Ar, CO2, CH4, N2O and H2O; they sum to p / (k T) (trace gases displace N2)."""
    T, p = np.asarray(T, float), np.asarray(p, float)
    n = p / (K_BOLTZ * T)
    xv = vapour_pressure(p, q) / p
    trace = {k: v0 + dv * (float(year) - 2000.0) for k, (v0, dv) in TRACE_2000.items()}
    dry = dict(DRY_VMR)
    dry["N2"] = 1.0 - sum(v for k, v in dry.items() if k != "N2") - sum(trace.values())
    out = {f"n_{k}": n * (1 - xv) * v for k, v in {**dry, **trace}.items()}
    out["n_H2O"] = n * xv
    return out
