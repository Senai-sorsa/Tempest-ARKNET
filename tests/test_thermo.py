"""thermo.py: isothermal column exact, US Standard Atmosphere 1976 within 0.1 %, humidity effect, shapes."""
import numpy as np

from tempest.profiles import thermo
from tempest.profiles.to_heights import HEIGHTS


def _std_atm(z):
    """US Standard Atmosphere 1976 T (K) and p (Pa) at geometric height z (m), up to 20 km."""
    r0 = 6356766.0
    h = r0 * z / (r0 + z)  # geopotential height (m)
    t = np.where(h <= 11000, 288.15 - 0.0065 * h, 216.65)
    p11 = 101325 * (216.65 / 288.15) ** (9.80665 / (287.053 * 0.0065))
    p = np.where(h <= 11000, 101325 * (288.15 / np.maximum(t, 1)) ** (-9.80665 / (287.053 * 0.0065)),
                 p11 * np.exp(-9.80665 * (h - 11000) / (287.053 * 216.65)))
    return t, p


def test_isothermal_dry_column_matches_closed_form():
    z = HEIGHTS.astype(float)
    T = np.full(len(z), 250.0)
    out = thermo.column(z, T, np.zeros(len(z)), 100000.0, t_sfc=250.0, rh_sfc=0.0)
    # ln(p/ps) = -(g0 R^2 / (Rd T)) (1/R - 1/(R+z)), exact for g falling with height
    R = thermo.R_EARTH
    exact = 100000.0 * np.exp(-(thermo.G0 * R ** 2 / (thermo.RD * 250.0)) * (1 / R - 1 / (R + z)))
    assert np.allclose(out["p"], exact, rtol=1e-5)


def test_standard_atmosphere_within_a_tenth_of_a_percent():
    z = HEIGHTS.astype(float)
    t, p = _std_atm(z)
    t0, p0 = _std_atm(np.array([0.0]))
    out = thermo.column(z, t, np.zeros(len(z)), float(p0[0]), t_sfc=float(t0[0]), rh_sfc=0.0)
    rel = np.abs(out["p"] / p - 1)
    assert rel.max() < 1e-3, rel.max()
    # density from the ideal gas law at the standard values
    assert np.allclose(out["rho"], p / (287.05 * t), rtol=2e-3)


def test_speed_of_sound_at_sea_level_standard():
    out = thermo.column(np.array([10.0]), np.array([288.15]), np.array([0.0]), 101325.0, t_sfc=288.15, rh_sfc=0.0)
    assert abs(out["a"][0] - 340.3) < 0.5


def test_moist_air_is_lighter_and_virtual_t_is_warmer():
    z = HEIGHTS.astype(float)
    T = np.linspace(300, 220, len(z))
    dry = thermo.column(z, T, np.zeros(len(z)), 90000.0)
    wet = thermo.column(z, T, np.full(len(z), 90.0), 90000.0)
    assert (wet["tv"] > dry["tv"]).all()
    assert (wet["rho"][:5] < dry["rho"][:5]).all()
    assert (np.diff(wet["p"]) < 0).all()  # pressure falls with height


def test_batch_shapes_and_site_elevation():
    z = HEIGHTS.astype(float)
    T = np.tile(np.linspace(290, 215, len(z)), (5, 3, 1))
    out = thermo.column(z, T, np.full(T.shape, 40.0), np.full((5, 3), 87000.0), z_sfc=1400.0)
    assert out["p"].shape == T.shape and np.isfinite(out["rho"]).all()


def test_viscosity_conductivity_us1976():
    """GX13: US Standard Atmosphere 1976 table values at sea level and the tropopause, within 0.1 %."""
    from tempest.profiles.thermo import viscosity, conductivity
    for t, mu, k in ((288.15, 1.7894e-5, 2.5326e-2), (216.65, 1.4216e-5, 1.9518e-2)):
        assert abs(viscosity(t) / mu - 1) < 1e-3 and abs(conductivity(t) / k - 1) < 1e-3


def test_freezing_levels_and_icing():
    """GX12: plain lapse, inversion (3 crossings), no crossing (cold and warm), batch shape; icing flags."""
    from tempest.profiles.thermo import freezing_levels, icing_flags
    z = np.array([0.0, 1000.0, 2000.0, 3000.0, 4000.0])
    lo, hi, n = freezing_levels(z, np.array([283.15, 276.65, 270.15, 263.65, 257.15]))      # 0 C at 1538 m
    assert n == 1 and np.isclose(lo, 1538.4615, atol=1e-3) and lo == hi
    inv = np.array([275.15, 271.15, 275.15, 271.15, 265.15])                              # warm nose aloft
    lo, hi, n = freezing_levels(z, inv)
    assert n == 3 and np.isclose(lo, 500.0) and np.isclose(hi, 2500.0)
    for t in (np.full(5, 260.0), np.full(5, 290.0)):
        lo, hi, n = freezing_levels(z, t)
        assert n == 0 and np.isnan(lo) and np.isnan(hi)
    lo, hi, n = freezing_levels(z, np.stack([inv, np.full(5, 260.0)]))
    assert n.tolist() == [3, 0] and lo.shape == (2,)
    sat, ice = icing_flags(np.array([280.0, 270.0, 260.0, 250.0]), np.array([99.0, 90.0, 80.0, 99.0]))
    assert sat.tolist() == [True, False, False, True] and ice.tolist() == [False, True, False, False]
    # GX12b opt-in: dew-point depression; RH 100 % -> Td = T; 270 K at 60 % RH is ~5.7 K depression (out), 80 % ~2.6 K (in)
    _, ice2 = icing_flags(np.array([270.0, 270.0, 270.0, 280.0]), np.array([100.0, 60.0, 80.0, 100.0]), tdd_max=4.0)
    assert ice2.tolist() == [True, False, True, False]
    assert icing_flags(np.array([270.0]), np.array([90.0]), tdd_max=None)[1].tolist() == [True]   # default path unchanged


def test_wgs84_gravity_and_geocentric_i23():
    # Somigliana must give the WGS84 equator / pole gravity (NIMA TR8350.2 table 3.4)
    assert abs(thermo.gravity_wgs84(0.0, 0.0) / 9.7803253359 - 1) < 1e-9
    assert abs(thermo.gravity_wgs84(90.0, 0.0) / 9.8321849378 - 1) < 1e-9
    # height series vs the standard free-air gradient (0.3086 mGal/m) at 45 deg, 10 km: within 0.05 %
    g45 = thermo.gravity_wgs84(45.0, 0.0)
    assert abs(thermo.gravity_wgs84(45.0, 10000.0) / (g45 - 3.086e-6 * 10000) - 1) < 5e-4
    lat_c, r = thermo.geocentric(np.array([0.0, 45.0, 90.0 - 1e-9]))
    assert abs(r[0] - 6378137.0) < 1e-6 and abs(r[2] - 6356752.314245) < 1e-3
    assert abs(lat_c[1] - 44.80757) < 1e-4 and lat_c[0] == 0
    # default gravity() untouched: still the spherical inverse-square law with g0 = 9.80665
    assert thermo.gravity(0.0) == 9.80665 and thermo.gravity(10000.0) == 9.80665 * (6371000.0 / 6381000.0) ** 2
