"""Full Earth-GRAM OUTPUT.csv mirror (V3, row 0p8): every one of the 180 columns Earth-GRAM 2.x writes, in its order,
from a Tempest MonteCarlo. New and opt-in; rocketry.gram_table (the 18-column subset) is unchanged.

    from tempest_arknet import api, gram_output as go
    mc = api.monte_carlo(site, "2026-06-15 13:00", tz="America/Chicago", n=200)
    df = go.gram_output(mc)                   # one row per altitude, columns == go.GRAM_COLUMNS
    go.write_csv(df, "OUTPUT.csv")            # code that reads GRAM's OUTPUT.csv reads this unchanged

Sources per column group (each a Tempest quantity, never a GRAM number):
  position / gravity    WGS84 geocentric radius and latitude, normal gravity (thermo; rocketry.derived)
  mean state, SDs       the MonteCarlo mean and the spread of its runs
  Perturbed*, *Pert*    run `run` (default 0) minus the mean: one coherent sampled atmosphere, as GRAM's perturbed path
  Small / Large scale   each run's deviation split by height: Large = Gaussian smooth (sigma `large_scale_m`, 1 km),
                        Small = the rest. SDs over the runs. Tempest has no separate small-scale model: a split, flagged
  Reference*, PressureAltitude   US 1976 standard atmosphere (geopotential layers); NaN above 86 km
  solar                 NOAA / Spencer low-precision series (geo.solar_declination_eot, local_solar_time, solar_angles)
  composition           below 85 km: dry-air N2 / O2 / Ar with CO2 / CH4 / N2O trends and H2O (derived.composition),
                        He at the US76 fraction; atomic O / H / N from NRLMSIS 2.1 (pymsis) at all heights; above 85 km
                        all species from NRLMSIS 2.1 (trace gases NaN there). O3 and CO: NaN (no climatology yet, stage 2)
  CompressibilityFactor CIPM-2007 moist-air virial formula below 85 km, 1 above
  humidity              each run's rh -> q -> vapour pressure, dewpoint, vapour density; SD over the runs
  boundary layer        Turner net-radiation index (clear sky) and Pasquill class from the solar elevation and the
                        surface wind, Golder (1972) 1/L from the class and roughness z0, u* from the stability-corrected
                        log law (Businger-Dyer), neutral depth C_NEUTRAL u*/|f|, stable depth 0.4 sqrt(u* L/|f|), unstable
                        depth by the parcel method on the mean theta (+0.5 K excess), sigma_w = neutral 1.25 u* term
                        plus the Lenschow convective term (w* = u* (h / (k |L|))^(1/3)). zi= overrides the depth.
                        0r6 (vs ERA5 blh): over sea (land-sea mask < 0.5) the class is neutral, the estimated depth is
                        capped at BL_H_MAX_M 2000 m and C_NEUTRAL is 0.20 (old scheme: BL_SEA_NEUTRAL False, cap None, 0.25).
  constants             ProfileWeight 0, RRAWeight 0 (no auxiliary profile / RRA), RelativeStepSize 0,
                        OneWayLightTime 0, SecondsPerSol 86400, UnstableBLFactor 1, SeverityLevel 0 (no patchy
                        turbulence model), LandCode NaN unless land_code= is given.
Units follow what Earth-GRAM 2.x actually writes (checked on a local reference run): several columns named *_pct hold
absolute values there and do here too: WindSpeedStandardDeviation (m/s), WindSpeedSDAtSurface / EW / NS WindSDAtSurface
(m/s), TemperatureSDAtSurface (K), DewPointSD (K), VaporPressureSD (Pa), VaporDensitySD (kg/m3), RelativeHumiditySD
(percentage points), WindCorrelationAtSurface (a correlation, not %).
shortcut: Latitude_deg is the geocentric latitude of the site's geodetic latitude (GRAM's input latitude); heights are
MSL used as heights above the ellipsoid (geoid < ~100 m).
"""
import numpy as np
import pandas as pd

from tempest.output import thermals as _th
from tempest.profiles import derived as _dv
from tempest.profiles import geo, thermo

from . import api, rocketry

GRAM_COLUMNS = ('ElapsedTime_s', 'Height_km', 'Latitude_deg', 'LongitudeE_deg', 'TotalRadius_km', 'LatitudeRadius_km',
    'Gravity_ms2', 'Temperature_K', 'Pressure_Pa', 'Density_kgm3', 'PressureScaleHeight_km', 'DensityScaleHeight_km',
    'SpeedOfSound_ms', 'PressureAtSurface_Pa', 'SigmaLevel', 'PressureAltitude_km', 'ReferenceTemperature_K',
    'ReferencePressure_Pa', 'ReferenceDensity_kgm3', 'ProfileWeight', 'LowDensity_kgm3', 'HighDensity_kgm3',
    'PerturbedDensity_kgm3', 'DensityPerturbation_pct', 'DensityStandardDeviation_pct', 'PerturbedSpeedOfSound_ms',
    'RelativeStepSize', 'DensityDeviation_pct', 'LowDensityDeviation_pct', 'HighDensityDeviation_pct',
    'PerturbedDensityDeviation_pct', 'EWWind_ms', 'NSWind_ms', 'VerticalWind_ms', 'EWWindPerturbation_ms',
    'NSWindPerturbation_ms', 'VerticalWindPerturbation_ms', 'PerturbedEWWind_ms', 'PerturbedNSWind_ms',
    'PerturbedVerticalWind_ms', 'EWStandardDeviation_ms', 'NSStandardDeviation_ms', 'VerticalStandardDeviation_ms',
    'LongitudeOfTheSun_deg', 'SubsolarLatitude_deg', 'SubsolarLongitudeE_deg', 'LocalSolarTime_hr',
    'SolarZenithAngle_deg', 'OneWayLightTime_min', 'OrbitalRadius_AU', 'SecondsPerSol', 'TotalNumberDensity_m3',
    'SpecificGasConstant_JkgK', 'SpecificHeatRatio', 'AverageMolecularWeight', 'CompressibilityFactor', 'Arnd_m3',
    'Armass_pct', 'Armole_pct', 'Aramw', 'CO2nd_m3', 'CO2mass_pct', 'CO2mole_pct', 'CO2amw', 'COnd_m3', 'COmass_pct',
    'COmole_pct', 'COamw', 'N2nd_m3', 'N2mass_pct', 'N2mole_pct', 'N2amw', 'O2nd_m3', 'O2mass_pct', 'O2mole_pct',
    'O2amw', 'Hend_m3', 'Hemass_pct', 'Hemole_pct', 'Heamw', 'Hnd_m3', 'Hmass_pct', 'Hmole_pct', 'Hamw', 'CH4nd_m3',
    'CH4mass_pct', 'CH4mole_pct', 'CH4amw', 'Nnd_m3', 'Nmass_pct', 'Nmole_pct', 'Namw', 'Ond_m3', 'Omass_pct',
    'Omole_pct', 'Oamw', 'O3nd_m3', 'O3mass_pct', 'O3mole_pct', 'O3amw', 'N2Ond_m3', 'N2Omass_pct', 'N2Omole_pct',
    'N2Oamw', 'H2Ond_m3', 'H2Omass_pct', 'H2Omole_pct', 'H2Oamw', 'TemperaturePerturbation_pct',
    'TemperatureStandardDeviation_pct', 'PerturbedTemperature_K', 'PressurePerturbation_pct',
    'PressureStandardDeviation_pct', 'PerturbedPressure_Pa', 'PresPertSmall_pct', 'DensPertSmall_pct',
    'TempPertSmall_pct', 'EWWindPertSmall_ms', 'NSWindPertSmall_ms', 'PresSDSmall_pct', 'DensSDSmall_pct',
    'TempSDSmall_pct', 'EWWindSDSmall_ms', 'NSWindSDSmall_ms', 'PresPertLarge_pct', 'DensPertLarge_pct',
    'TempPertLarge_pct', 'EWWindPertLarge_ms', 'NSWindPertLarge_ms', 'PresSDLarge_pct', 'DensSDLarge_pct',
    'TempSDLarge_pct', 'EWWindSDLarge_ms', 'NSWindSDLarge_ms', 'DewPoint_K', 'DewPointSD_pct', 'VaporPressure_Pa',
    'VaporPressureSD_pct', 'VaporDensity_kgm3', 'VaporDensitySD_pct', 'RelativeHumidity_pct',
    'RelativeHumiditySD_pct', 'WindSpeed_ms', 'WindSpeedStandardDeviation_pct', 'WindCorrelation',
    'WindSpeedAtSurface_ms', 'WindSpeedSDAtSurface_pct', 'TemperatureAtSurface_K', 'TemperatureSDAtSurface_pct',
    'PressureSDAtSurface_Pa', 'DensitySDAtSurface_pct', 'DensityAtSurface_kgm3', 'EWWindAtSurface_ms',
    'NSWindAtSurface_ms', 'EWWindSDAtSurface_pct', 'NSWindSDAtSurface_pct', 'WindCorrelationAtSurface_pct',
    'SurfaceHeight_km', 'GeodeticLatitude_deg', 'RRAWeight', 'SurfaceRoughness_m', 'NetRadiationIndex', 'Stability',
    'InverseLength_m', 'FrictionVelocity_ms', 'BVFrequencySquare_s2', 'MetersAboveSurface_m', 'SigmaRatio',
    'SigmaW_ms', 'BoundaryLayerDepth_m', 'NeutralBoundaryLayerDepth_m', 'PerturbedWindSpeedAtSurface_ms',
    'UnstableBLFactor', 'SolarDays', 'SolarHourAngle_deg', 'SolarElevation_deg', 'ElevationAtMidnight_deg',
    'ElevationAtNoon_deg', 'LandCode', 'SeverityLevel')
assert len(GRAM_COLUMNS) == 180 and len(set(GRAM_COLUMNS)) == 180

R_STAR, M0, G0, R0_US76 = 8.31432, 28.9644e-3, 9.80665, 6356766.0      # US76 constants
US76_TOP_H = 84_852.0                                                    # geopotential m (86 km geometric)
K_VK, OMEGA, K_B = 0.4, 7.2921159e-5, 1.380649e-23
SPECIES = ("Ar", "CO2", "CO", "N2", "O2", "He", "H", "CH4", "N", "O", "O3", "N2O", "H2O")     # GRAM column order
MOLAR = {"Ar": 39.948, "CO2": 44.0095, "CO": 28.0101, "N2": 28.0134, "O2": 31.9988, "He": 4.002602, "H": 1.00794,
         "CH4": 16.0425, "N": 14.0067, "O": 15.9994, "O3": 47.9982, "N2O": 44.0128, "H2O": 18.01528}   # g/mol
HE_VMR, Z_HOMO = 5.24e-6, 85_000.0                                       # US76 helium fraction; homosphere top (m)
# Turner (1964) Pasquill class (1 = A .. 7 = G) by 10 m wind (knots, rows) and net radiation index 4 .. -2 (columns)
TURNER_KT = np.array([2, 4, 6, 7, 8, 10, 11, 12])                        # row edges: 0-1, 2-3, 4-5, 6, 7, 8-9, 10, 11, >= 12
TURNER = np.array([[1, 1, 2, 3, 4, 6, 7], [1, 2, 2, 3, 4, 6, 7], [1, 2, 3, 4, 4, 5, 6], [2, 2, 3, 4, 4, 5, 6],
                   [2, 2, 3, 4, 4, 4, 5], [2, 3, 3, 4, 4, 4, 5], [3, 3, 4, 4, 4, 4, 5], [3, 3, 4, 4, 4, 4, 4],
                   [3, 4, 4, 4, 4, 4, 4]])
# Golder (1972) 1 / L = a + b log10(z0) per class A..F (Seinfeld & Pandis); G: F x 1.5 (extrapolated, Golder stops at F)
GOLDER = {1: (-0.096, 0.029), 2: (-0.037, 0.029), 3: (-0.002, 0.018), 4: (0.0, 0.0), 5: (0.004, -0.018),
          6: (0.035, -0.036), 7: (0.0525, -0.054)}
C_NEUTRAL = 0.15         # h_n = c u* / |f| (Garratt 1992: c 0.2-0.3); 0r6 PASS vs ERA5 blh: 0.25 -> 0.20; 0r7 PASS: -> 0.15
C_STABLE = 0.8                                                           # 0r7 PASS: 0.4 -> 0.8; stable depth c sqrt(u* L / |f|) (Zilitinkevich)
BL_SEA_NEUTRAL = True    # 0r6 PASS (default): over sea (land-sea mask < 0.5) the class is neutral (Turner's solar classes are a land scheme)
BL_SCALAR_SPEED = True   # V3 s1.18 (B3) PASS both seeds (d -0.059 / -0.043 log err vs ERA5 blh) -> default: the BL scheme takes the
                         # ensemble-mean wind speed, not |mean wind vector| (which shrinks when members disagree); False = old behaviour
BL_H_MAX_M = 1500.0      # 0r7 PASS: 2000 -> 1500; 0r6 PASS (default): cap on the estimated BL depth (m; zi= is not capped); None = old behaviour
BL_UNCAPPED = False      # B5-01, opt-in: True drops the BL_H_MAX_M cap (the 5000 m limit of the parcel depth stays); h_max= still wins
BL_H_MIN_M = 50.0        # floor on the BL depth (m); 0r7 PASS: 10 -> 50
BL_CLIM_TABLE = None     # 0r8 opt-in: path of a scripts/global/build_d22_clim.py table -> BL depth = ERA5 FIT median blh
                         # (nearest store point, month, UTC hour) instead of the scheme (0r7: clim log err 0.18 vs 0.37)
BL_HEATFLUX_W = 0.3      # 0r8 PASS (oracle ERA5 flux): with gram_output(bl_heat_j_m2=S) the clim depth x (S / S_clim)^(w/2)
BL_S_MIN = 36e3          # J/m2: below this accumulated heat (actual or clim) no flux anomaly is applied
_CLIM_CACHE = {}


def us76(z_m):
    """US 1976 standard atmosphere at geometric heights z (m) -> (T K, p Pa, rho kg/m3); NaN above 86 km."""
    z = np.atleast_1d(np.asarray(z_m, float))
    H = R0_US76 * z / (R0_US76 + z)
    T, p = np.full(z.shape, np.nan), np.full(z.shape, np.nan)
    pb, k = 101325.0, G0 * M0 / R_STAR
    for i, (hb, tb, lap) in enumerate(api.STD76):
        top = api.STD76[i + 1][0] if i + 1 < len(api.STD76) else US76_TOP_H
        m = (H <= top) if i == 0 else ((H >= hb) & (H <= top))           # below 0 m: the first layer extended
        dh = H[m] - hb
        if lap == 0:
            T[m], p[m] = tb, pb * np.exp(-k * dh / tb)
            pb = pb * np.exp(-k * (top - hb) / tb)
        else:
            T[m], p[m] = tb + lap * dh, pb * (tb / (tb + lap * dh)) ** (k / lap)
            pb = pb * (tb / (tb + lap * (top - hb))) ** (k / lap)
    return T, p, p * M0 / (R_STAR * T)


def pressure_altitude(p):
    """Geometric height (m) at which the US76 pressure equals p; NaN outside -2 .. 86 km."""
    zg = np.arange(-2000.0, 86_000.0 + 1.0, 10.0)
    lg = np.log(us76(zg)[1])
    lp = np.log(np.asarray(p, float))
    out = np.interp(-lp, -lg, zg)
    return np.where((lp > lg[0]) | (lp < lg[-1]), np.nan, out)


def compressibility(T, p, xv):
    """CIPM-2007 moist-air compressibility factor Z (Picard et al. 2008, Metrologia 45, 149); xv vapour mole fraction."""
    t = np.asarray(T, float) - 273.15
    pt = np.asarray(p, float) / np.asarray(T, float)
    a0, a1, a2, b0, b1, c0, c1, d, e = 1.58123e-6, -2.9331e-8, 1.1043e-10, 5.707e-6, -2.051e-8, 1.9898e-4, -2.376e-6, 1.83e-11, -0.765e-8
    return 1 - pt * (a0 + a1 * t + a2 * t * t + (b0 + b1 * t) * xv + (c0 + c1 * t) * xv * xv) + pt * pt * (d + e * xv * xv)


def _utc64(t):
    ts = pd.Timestamp(t)
    ts = ts.tz_convert("UTC").tz_localize(None) if ts.tzinfo is not None else ts
    return np.datetime64(ts.to_datetime64(), "s"), ts


def solar(t, lat, lon):
    """Scalar solar columns at UTC time t over geodetic lat / lon (deg E)."""
    t64, ts = _utc64(t)
    dec, eot = (float(x) for x in geo.solar_declination_eot(t64))
    lst = float(geo.local_solar_time(t64, lon))
    zen = float(geo.solar_angles(t64, lat, lon)[0])
    n = (t64 - np.datetime64("2000-01-01T12:00:00")) / np.timedelta64(1, "s") / 86400.0
    g = np.radians(357.528 + 0.9856003 * n)
    ls = (280.460 + 0.9856474 * n + 1.915 * np.sin(g) + 0.020 * np.sin(2 * g)) % 360.0
    hr = (ts - ts.normalize()).total_seconds() / 3600.0
    return {"LongitudeOfTheSun_deg": ls, "SubsolarLatitude_deg": dec, "SubsolarLongitudeE_deg": ((12.0 - hr - eot / 60.0) * 15.0) % 360.0,
            "LocalSolarTime_hr": lst, "SolarZenithAngle_deg": zen, "OneWayLightTime_min": 0.0,
            "OrbitalRadius_AU": 1.00014 - 0.01671 * np.cos(g) - 0.00014 * np.cos(2 * g), "SecondsPerSol": 86400.0,
            "SolarHourAngle_deg": 15.0 * (lst - 12.0), "SolarElevation_deg": 90.0 - zen,
            "ElevationAtMidnight_deg": abs(lat + dec) - 90.0, "ElevationAtNoon_deg": 90.0 - abs(lat - dec)}


def composition(T, p, q, z, lat, lon, t, year, space_weather=None):
    """Number densities (m^-3) of the 13 GRAM species, molecular weight (g/mol) and gamma, per height; see the module doc."""
    T, p, q, z = (np.asarray(x, float) for x in (T, p, q, z))
    c = _dv.composition(T, p, q, year)
    nd = {s: np.full(z.shape, np.nan) for s in SPECIES}
    for s in ("N2", "O2", "Ar", "CO2", "CH4", "N2O", "H2O"):
        nd[s] = c[f"n_{s}"].copy()
    nd["He"] = (p / (K_B * T) - c["n_H2O"]) * HE_VMR
    pr = _dv.properties(T, p, q)
    mw, gamma = pr["mw"] * 1e3, pr["gamma"]
    flags = []
    try:
        from tempest.output import upper_msis as um
        ms = um.column(z, lat, lon, _utc64(t)[0], space_weather)
        for s in ("O", "H", "N"):
            nd[s] = ms[f"n_{s}"]
        hi = z > Z_HOMO
        if hi.any():
            for s in ("N2", "O2", "Ar", "He"):
                nd[s][hi] = ms[f"n_{s}"][hi]
            for s in ("CO2", "CH4", "N2O", "H2O"):
                nd[s][hi] = np.nan
            mw, gamma = np.where(hi, ms["mw"] * 1e3, mw), np.where(hi, ms["gamma"], gamma)
    except ImportError:
        flags.append("no-pymsis-atomic-species-and-above-85km-composition-nan")
    return nd, mw, gamma, flags


def _split(dev, z, s):
    """dev (n, k) on heights z -> (large, small): Gaussian smooth in height with sigma s (m), and the rest."""
    large = np.empty_like(dev)
    for i0 in range(0, len(z), 512):
        w = np.exp(-0.5 * ((z[i0:i0 + 512, None] - z[None, :]) / s) ** 2)
        large[:, i0:i0 + 512] = dev @ (w / w.sum(1, keepdims=True)).T
    return large, dev - large


def _psi_m(zeta):
    """Businger-Dyer stability correction for momentum."""
    zeta = float(zeta)
    if zeta < 0:
        x = (1 - 16 * zeta) ** 0.25
        return 2 * np.log((1 + x) / 2) + np.log((1 + x * x) / 2) - 2 * np.arctan(x) + np.pi / 2
    return -5.0 * min(zeta, 1.0)


def boundary_layer(u10, elev_deg, lat, z_agl, theta, z0=0.1, zi=None, sea=False, c_neutral=None, c_stable=None,
                   h_max=None, h_min=None):
    """Scalar BL columns and the per-height sigma_w (m/s); see the module doc. sea=True -> neutral class (0r6 opt-in);
    c_neutral / c_stable / h_max / h_min default to the module values C_NEUTRAL, C_STABLE, BL_H_MAX_M, BL_H_MIN_M."""
    c_neutral = C_NEUTRAL if c_neutral is None else c_neutral
    c_stable = C_STABLE if c_stable is None else c_stable
    h_max = (None if BL_UNCAPPED else BL_H_MAX_M) if h_max is None else h_max
    h_min = BL_H_MIN_M if h_min is None else h_min
    nri = -2 if elev_deg <= 0 else (4 if elev_deg > 60 else 3 if elev_deg > 35 else 2 if elev_deg > 15 else 1)
    kt = int(round(max(float(u10), 0.0) / 0.514444))
    cls = 4 if sea else int(TURNER[np.searchsorted(TURNER_KT, kt, side="right"), 4 - nri])
    a, b = GOLDER[cls]
    inv_l = a + b * np.log10(z0)
    ustar = max(K_VK * max(float(u10), 0.1) / (np.log(10.0 / z0) - _psi_m(10.0 * inv_l)), 0.01)
    f = max(abs(2 * OMEGA * np.sin(np.radians(lat))), 2 * OMEGA * np.sin(np.radians(5.0)))
    h_n = c_neutral * ustar / f
    if zi is not None:
        h = float(zi)
    elif inv_l > 0:
        h = min(c_stable * np.sqrt(ustar / (inv_l * f)), h_n)
    elif inv_l < 0:
        above = np.nonzero(theta > theta[0] + 0.5)[0]
        h_p = np.interp(theta[0] + 0.5, theta[above[0] - 1:above[0] + 1], z_agl[above[0] - 1:above[0] + 1]) if len(above) and above[0] > 0 else h_n
        h = min(max(h_p, h_n), 5000.0)
    else:
        h = h_n
    if h_max is not None and zi is None:
        h = min(h, float(h_max))
    h = max(h, h_min)
    ze = np.minimum(np.maximum(z_agl, 0.0), h)
    r = ze / h
    sw = 1.25 * ustar * np.clip(1 - r, 0, 1) ** 0.75
    if inv_l < 0:
        wstar = ustar * (h / (K_VK * abs(1.0 / inv_l))) ** (1 / 3)
        sw = np.sqrt(sw ** 2 + _th.sigma_w(ze, h, wstar) ** 2)
    return {"SurfaceRoughness_m": z0, "NetRadiationIndex": nri, "Stability": cls, "InverseLength_m": inv_l,
            "FrictionVelocity_ms": ustar, "BoundaryLayerDepth_m": h, "NeutralBoundaryLayerDepth_m": h_n,
            "UnstableBLFactor": 1.0}, ze, sw


def bl_clim_depth(lat, lon, t, heat_j_m2=None, table=None, w=None):
    """(BL depth m, distance km to the table point) from a build_d22_clim.py table (0r8, opt-in): the FIT 2012-2021
    median ERA5 blh at the nearest store point, the calendar month and the nearest UTC hour of t. heat_j_m2: the
    accumulated upward sensible heat (J/m2) since the last hour with H <= 0 on the day (e.g. from a flux forecast);
    then depth x clip(S / S_clim, 0.1, 10)^(w/2) (encroachment h ~ sqrt(S); w default BL_HEATFLUX_W), S_clim the same
    sum on the table's mean-H day. NaN depth if the table cell is empty."""
    path = BL_CLIM_TABLE if table is None else table
    if path is None:
        raise ValueError("no BL climatology table: set gram_output.BL_CLIM_TABLE or pass table=")
    if path not in _CLIM_CACHE:
        with np.load(path) as d:
            la, lo = np.radians(d["lat"].astype(float)), np.radians(d["lon"].astype(float))
            _CLIM_CACHE[path] = {"xyz": np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], 1),
                                 "blh": d["blh_med"].astype(float), "h": d["h_up_mean"].astype(float)}
    c = _CLIM_CACHE[path]
    la, lo = np.radians(float(lat)), np.radians(float(lon))
    dot = c["xyz"] @ np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
    i = int(np.argmax(dot))
    km = float(np.degrees(np.arccos(np.clip(dot[i], -1.0, 1.0))) * 111.195)
    t64 = (_utc64(t)[0] + np.timedelta64(1800, "s")).astype("datetime64[h]")
    mo = int(t64.astype("datetime64[M]").astype(int) % 12)
    hr = int((t64 - t64.astype("datetime64[D]")).astype(int))
    h = float(c["blh"][i, mo, hr])
    if heat_j_m2 is not None and np.isfinite(h):
        s_clim = 0.0
        for j in range(24):
            v = c["h"][i, mo, (hr - j) % 24]
            if not v > 0:
                break
            s_clim += float(v) * 3600.0
        if float(heat_j_m2) >= BL_S_MIN and s_clim >= BL_S_MIN:
            h *= float(np.clip(float(heat_j_m2) / s_clim, 0.1, 10.0)) ** ((BL_HEATFLUX_W if w is None else w) / 2.0)
    return h, km


def gram_output(mc: "api.MonteCarlo", *, run=0, elapsed_s=0.0, large_scale_m=1000.0, z0=0.1, zi=None, land_code=None,
                space_weather=None, year=None, bl_heat_j_m2=None) -> pd.DataFrame:
    """MonteCarlo -> one row per altitude with every Earth-GRAM OUTPUT.csv column (GRAM_COLUMNS, GRAM's order).
    run: which run is the "perturbed" atmosphere; z0: surface roughness (m, 0.1 = grass / crops); zi: BL depth (m)
    instead of the estimate; space_weather: NRLMSIS indices (upper_msis.indices); year: trace-gas year (default the
    profile's). bl_heat_j_m2: the day's accumulated surface heat (J/m2, needs BL_CLIM_TABLE; see bl_clim_depth).
    attrs["flags"] lists every shortcut taken."""
    if bl_heat_j_m2 is not None and BL_CLIM_TABLE is None:
        raise ValueError("bl_heat_j_m2 needs gram_output.BL_CLIM_TABLE (a build_d22_clim.py table)")
    if mc.n < 2:
        raise ValueError("gram_output needs a MonteCarlo with >= 2 runs (standard deviations)")
    if not 0 <= run < mc.n:
        raise IndexError(f"run {run} of {mc.n}")
    s, m = mc.site, mc.mean
    lat, lon, elev = float(s.lat), float(s.lon), float(s.elev_m)
    z = m["alt_m"].to_numpy(float)
    k = len(z)
    t64, ts = _utc64(mc.time_utc)
    yr = ts.year + (ts.dayofyear - 0.5) / 365.25 if year is None else float(year)
    V = {c: mc.values(c).astype(float) for c in ("temp", "p", "rho", "u", "v", "w", "sos", "rh")}
    mean = {c: m[c].to_numpy(float) for c in ("temp", "p", "rho", "u", "v", "w", "sos", "rh", "speed")}
    sd = {c: m[f"{c}_sd"].to_numpy(float) for c in ("temp", "p", "rho", "u", "v", "rh", "speed")}
    sd["w"] = m["w_sd"].to_numpy(float)
    d = rocketry.derived(m, lat)
    glat, r_lat = thermo.geocentric(lat)
    out = {"ElapsedTime_s": float(elapsed_s), "Height_km": z / 1e3, "Latitude_deg": float(glat), "LongitudeE_deg": lon % 360.0,
           "TotalRadius_km": (r_lat + z) / 1e3, "LatitudeRadius_km": r_lat / 1e3, "Gravity_ms2": d["gravity"].to_numpy(),
           "Temperature_K": mean["temp"], "Pressure_Pa": mean["p"], "Density_kgm3": mean["rho"],
           "PressureScaleHeight_km": d["p_scale_height_m"].to_numpy() / 1e3,
           "DensityScaleHeight_km": d["rho_scale_height_m"].to_numpy() / 1e3, "SpeedOfSound_ms": mean["sos"]}
    out["PressureAtSurface_Pa"] = mean["p"][0]
    out["SigmaLevel"] = mean["p"] / mean["p"][0]
    out["PressureAltitude_km"] = pressure_altitude(mean["p"]) / 1e3
    t_ref, p_ref, rho_ref = us76(z)
    out.update(ReferenceTemperature_K=t_ref, ReferencePressure_Pa=p_ref, ReferenceDensity_kgm3=rho_ref, ProfileWeight=0.0)
    rho, rsd = mean["rho"], sd["rho"]
    pr = {c: V[c][run] for c in V}
    out.update(LowDensity_kgm3=rho - rsd, HighDensity_kgm3=rho + rsd, PerturbedDensity_kgm3=pr["rho"],
               DensityPerturbation_pct=100 * (pr["rho"] - rho) / rho, DensityStandardDeviation_pct=100 * rsd / rho,
               PerturbedSpeedOfSound_ms=pr["sos"], RelativeStepSize=0.0)
    dev_ref = lambda x: 100 * (x - rho_ref) / rho_ref  # noqa: E731
    out.update(DensityDeviation_pct=dev_ref(rho), LowDensityDeviation_pct=dev_ref(rho - rsd),
               HighDensityDeviation_pct=dev_ref(rho + rsd), PerturbedDensityDeviation_pct=dev_ref(pr["rho"]))
    out.update(EWWind_ms=mean["u"], NSWind_ms=mean["v"], VerticalWind_ms=mean["w"],
               EWWindPerturbation_ms=pr["u"] - mean["u"], NSWindPerturbation_ms=pr["v"] - mean["v"],
               VerticalWindPerturbation_ms=pr["w"] - mean["w"], PerturbedEWWind_ms=pr["u"], PerturbedNSWind_ms=pr["v"],
               PerturbedVerticalWind_ms=pr["w"], EWStandardDeviation_ms=sd["u"], NSStandardDeviation_ms=sd["v"],
               VerticalStandardDeviation_ms=sd["w"])
    sol = solar(mc.time_utc, lat, lon)
    out.update({c: sol[c] for c in ("LongitudeOfTheSun_deg", "SubsolarLatitude_deg", "SubsolarLongitudeE_deg", "LocalSolarTime_hr",
                                    "SolarZenithAngle_deg", "OneWayLightTime_min", "OrbitalRadius_AU", "SecondsPerSol")})
    # humidity, per run then over the runs
    q_r = thermo.mixing_q(V["temp"], V["rh"], V["p"])
    e_r = _dv.vapour_pressure(V["p"], q_r)
    # cold trap: from the cold-point tropopause (coldest mean level below 25 km) up, the vapour mole fraction is the
    # running minimum of the column (never wetter than below; stratospheric ~2-6 ppmv): the extensions above the model
    # top hold RH, which at the warm stratopause gave percent-level water. RH there is recomputed from the held vapour.
    low = np.nonzero(z <= 25_000.0)[0]
    icp = int(low[np.argmin(mean["temp"][low])]) if len(low) else 0
    rh_r = V["rh"].copy()
    if icp + 1 < k:
        xv_r = e_r / V["p"]
        xv_r[:, icp:] = np.minimum.accumulate(xv_r[:, icp:], axis=1)       # hygropause: never wetter than below
        e_r = xv_r * V["p"]
        q_r = thermo.EPS * e_r / (V["p"] - (1 - thermo.EPS) * e_r)
        rh_r[:, icp + 1:] = np.minimum(100.0 * e_r[:, icp + 1:] / thermo.es_liquid(V["temp"][:, icp + 1:]), 100.0)
    td_r, vd_r = _dv.dewpoint(e_r), e_r / (thermo.RV * V["temp"])
    q_m = q_r.mean(0)
    nd, mw, gamma, flags = composition(mean["temp"], mean["p"], q_m, z, lat, lon, mc.time_utc, yr, space_weather)
    ntot = mean["p"] / (K_B * mean["temp"])
    out.update(TotalNumberDensity_m3=ntot, SpecificGasConstant_JkgK=_dv.R_UNIV / (mw * 1e-3), SpecificHeatRatio=gamma,
               AverageMolecularWeight=mw)
    xv = _dv.vapour_pressure(mean["p"], q_m) / mean["p"]
    out["CompressibilityFactor"] = np.where(z > Z_HOMO, 1.0, compressibility(mean["temp"], mean["p"], xv))
    stack_n = np.vstack([nd[sp] for sp in SPECIES])
    stack_m = stack_n * np.array([MOLAR[sp] for sp in SPECIES])[:, None]
    tn, tm = np.nansum(stack_n, 0), np.nansum(stack_m, 0)
    for i, sp in enumerate(SPECIES):
        out[f"{sp}nd_m3"], out[f"{sp}mass_pct"] = nd[sp], 100 * stack_m[i] / tm
        out[f"{sp}mole_pct"], out[f"{sp}amw"] = 100 * stack_n[i] / tn, MOLAR[sp]
    # temperature / pressure perturbations and SDs
    for c, name in (("temp", "Temperature"), ("p", "Pressure")):
        out[f"{name}Perturbation_pct"] = 100 * (pr[c] - mean[c]) / mean[c]
        out[f"{name}StandardDeviation_pct"] = 100 * sd[c] / mean[c]
        out[f"Perturbed{name}_{'K' if c == 'temp' else 'Pa'}"] = pr[c]
    # small / large scale split of every run's deviation
    parts = {}
    for c, key in (("p", "Pres"), ("rho", "Dens"), ("temp", "Temp")):
        parts[key] = _split(100 * (V[c] - mean[c]) / mean[c], z, large_scale_m)
    for c, key in (("u", "EWWind"), ("v", "NSWind")):
        parts[key] = _split(V[c] - mean[c], z, large_scale_m)
    for j, scale in ((1, "Small"), (0, "Large")):
        for key in ("Pres", "Dens", "Temp", "EWWind", "NSWind"):
            out[f"{key}Pert{scale}_{'ms' if 'Wind' in key else 'pct'}"] = parts[key][j][run]
        for key in ("Pres", "Dens", "Temp", "EWWind", "NSWind"):
            out[f"{key}SD{scale}_{'ms' if 'Wind' in key else 'pct'}"] = parts[key][j].std(0, ddof=1)
    out.update(DewPoint_K=td_r.mean(0), DewPointSD_pct=td_r.std(0, ddof=1), VaporPressure_Pa=e_r.mean(0),
               VaporPressureSD_pct=e_r.std(0, ddof=1), VaporDensity_kgm3=vd_r.mean(0), VaporDensitySD_pct=vd_r.std(0, ddof=1),
               RelativeHumidity_pct=rh_r.mean(0), RelativeHumiditySD_pct=rh_r.std(0, ddof=1))
    du, dv_ = V["u"] - mean["u"], V["v"] - mean["v"]
    cov = (du * dv_).sum(0) / (mc.n - 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        corr = np.where(sd["u"] * sd["v"] > 0, cov / (sd["u"] * sd["v"]), 0.0)
    out.update(WindSpeed_ms=mean["speed"], WindSpeedStandardDeviation_pct=sd["speed"], WindCorrelation=corr)
    out.update(WindSpeedAtSurface_ms=mean["speed"][0], WindSpeedSDAtSurface_pct=sd["speed"][0],
               TemperatureAtSurface_K=mean["temp"][0], TemperatureSDAtSurface_pct=sd["temp"][0],
               PressureSDAtSurface_Pa=sd["p"][0], DensitySDAtSurface_pct=100 * rsd[0] / rho[0], DensityAtSurface_kgm3=rho[0],
               EWWindAtSurface_ms=mean["u"][0], NSWindAtSurface_ms=mean["v"][0], EWWindSDAtSurface_pct=sd["u"][0],
               NSWindSDAtSurface_pct=sd["v"][0], WindCorrelationAtSurface_pct=corr[0], SurfaceHeight_km=elev / 1e3,
               GeodeticLatitude_deg=lat, RRAWeight=0.0)
    theta = mean["temp"] * (1e5 / mean["p"]) ** (thermo.RD / _dv.CPD)
    z_agl = z - elev
    sea = False
    if BL_SEA_NEUTRAL:
        from tempest.geo.statics import statics
        sea = float(statics([lat], [lon])["lsm"][0]) < 0.5
    bl_flags = []
    if zi is None and BL_CLIM_TABLE is not None:
        h_c, km = bl_clim_depth(lat, lon, mc.time_utc, bl_heat_j_m2)
        if np.isfinite(h_c):
            zi = max(h_c, BL_H_MIN_M)
            bl_flags = [f"bl-depth-era5-fit-clim-table-{km:.0f}km" + ("-heatflux" if bl_heat_j_m2 is not None else "")]
    u_bl = mean["speed"][0] if BL_SCALAR_SPEED else np.hypot(mean["u"][0], mean["v"][0])
    bl, ze, sw = boundary_layer(u_bl, sol["SolarElevation_deg"], lat, z_agl, theta, z0, zi,
                                sea=sea)
    out.update(bl)
    out.update(BVFrequencySquare_s2=G0 / theta * np.gradient(theta, z), MetersAboveSurface_m=ze,
               SigmaRatio=sw / bl["FrictionVelocity_ms"], SigmaW_ms=sw,
               PerturbedWindSpeedAtSurface_ms=float(np.hypot(pr["u"][0], pr["v"][0])))
    out.update({c: sol[c] for c in ("SolarHourAngle_deg", "SolarElevation_deg", "ElevationAtMidnight_deg", "ElevationAtNoon_deg")})
    out["SolarDays"] = float(elapsed_s) / 86400.0
    out["LandCode"] = np.nan if land_code is None else float(land_code)
    out["SeverityLevel"] = 0.0
    missing = set(GRAM_COLUMNS) - set(out)
    assert not missing, missing
    df = pd.DataFrame({c: np.broadcast_to(np.asarray(out[c], float), (k,)) for c in GRAM_COLUMNS})
    if not np.isfinite(mean["w"]).any():
        flags.append("no-vertical-wind-in-source")
    df.attrs["flags"] = flags + bl_flags + [f"h2o-held-at-cold-point-above-{z[icp]:.0f}m", "small-large-split-is-a-height-filter", "O3-CO-nan-no-climatology",
                                 "boundary-layer-turner-golder-clear-sky", "reference-is-us76"]
    return df


def gram_trajectory(cor, *, run=0, launch=0, **kw) -> pd.DataFrame:
    """Earth-GRAM trajectory mode (V3-20, opt-in): a tempest_arknet.corridor.Corridor -> one OUTPUT.csv row per track
    point, at that point's place, altitude and passage time (ElapsedTime_s = its t_s). Each row comes from gram_output on
    the corridor column at the point (Corridor.monte_carlo_at, the point's altitude is a level of it, so the row is not
    interpolated). Run `run` is one coherent perturbed atmosphere along the whole path, as GRAM's perturbed trajectory.
    `launch` picks one of the corridor's launch_s offsets (launch window); ElapsedTime_s stays the time since that launch.
    Other keywords go to gram_output (z0, zi, land_code, space_weather, year, large_scale_m)."""
    if not 0 <= run < cor.n:
        raise IndexError(f"run {run} of {cor.n}")
    rows, flags = [], []
    for k in range(len(cor.s)):
        mc = cor.monte_carlo_at(k, launch)
        df = gram_output(mc, run=run, elapsed_s=float(cor.ts[k]), **kw)
        i = int(np.argmin(np.abs(mc.mean["alt_m"].to_numpy() - float(cor.alt[k]))))
        rows.append(df.iloc[[i]])
        flags += [f for f in list(df.attrs["flags"]) + mc.info["flags"] if f not in flags]
    out = pd.concat(rows, ignore_index=True)
    out.attrs["flags"] = flags + ["trajectory-columns-vp-blended-between-anchors"]
    return out


def write_csv(df: pd.DataFrame, path) -> None:
    """Write a gram_output frame as Earth-GRAM's OUTPUT.csv (same header, same column order)."""
    if tuple(df.columns) != GRAM_COLUMNS:
        raise ValueError("columns are not Earth-GRAM's OUTPUT.csv columns; build the frame with gram_output()")
    df.to_csv(path, index=False)
