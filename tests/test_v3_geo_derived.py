"""0ov (V3-01 / V3-02): geodesy, frames, solar geometry and derived-property utilities against closed-form values."""
import numpy as np

from tempest.profiles import derived, geo
from tempest.profiles.thermo import es_liquid, gravity_wgs84


def test_ecef_round_trip_and_enu_orthonormal():
    rng = np.random.default_rng(0)
    lat, lon, h = rng.uniform(-89, 89, 200), rng.uniform(-180, 180, 200), rng.uniform(-400, 90000, 200)
    la, lo, hh = geo.ecef_to_geodetic(*geo.geodetic_to_ecef(lat, lon, h))
    assert np.abs(la - lat).max() < 1e-9 and np.abs(lo - lon).max() < 1e-9 and np.abs(hh - h).max() < 1e-3
    x, y, z = geo.geodetic_to_ecef(0.0, 0.0, 0.0)
    assert abs(x - 6378137.0) < 1e-6 and abs(y) < 1e-6 and abs(z) < 1e-6
    v = rng.normal(size=(3, 50))
    e, n, u = geo.ecef_to_enu(*v, 37.0, -80.0)
    assert np.allclose(np.sqrt(e**2 + n**2 + u**2), np.linalg.norm(v, axis=0))
    assert np.allclose(np.array(geo.enu_to_ecef(e, n, u, 37.0, -80.0)), v)
    # local up at (lat0, lon0) is the ellipsoid normal: ENU of the normal is (0, 0, 1)
    p, l = np.radians(37.0), np.radians(-80.0)
    up = np.array([np.cos(p) * np.cos(l), np.cos(p) * np.sin(l), np.sin(p)])
    assert np.allclose(geo.ecef_to_enu(*up, 37.0, -80.0), (0, 0, 1))
    assert np.allclose(geo.enu_to_ned(1.0, 2.0, 3.0), (2.0, 1.0, -3.0))


def test_gravity_and_geopotential():
    assert abs(gravity_wgs84(0.0, 0.0) - 9.7803253) < 1e-6 and abs(gravity_wgs84(90.0, 0.0) - 9.8321849) < 1e-6
    assert geo.geopotential_height(0.0, 45.0) == 0.0
    z = np.array([1000.0, 11000.0, 50000.0, 86000.0])
    H = geo.geopotential_height(z, 45.0)
    assert np.all(H < z) and np.all(np.diff(H) > 0)
    # mid-latitude g(45, 0) ~ g0, so H ~ z * (1 - z / R) to within 0.1 %
    assert np.allclose(H, z * (1 - z / 6.367e6), rtol=1e-3)
    assert np.abs(geo.geometric_height(H, 45.0) - z).max() < 1e-4


def test_solar_angles():
    # 2024 June solstice, lat 40 N, lon 0, ~apparent noon: zenith = lat - decl = 16.56 deg, sun due south
    zen, az = geo.solar_angles(np.datetime64("2024-06-21T12:02"), 40.0, 0.0)
    assert abs(zen - 16.56) < 0.5 and abs(az - 180) < 3
    zen, _ = geo.solar_angles(np.datetime64("2024-03-20T12:07"), 0.0, 0.0)
    assert zen < 1.5
    zen, _ = geo.solar_angles(np.datetime64("2024-06-21T00:00"), 40.0, 0.0)   # local midnight
    assert abs(zen - (180 - 40 - 23.44)) < 0.6
    assert abs(geo.local_solar_time(np.datetime64("2024-01-01T00:00"), 90.0) - 6.0) < 0.1   # eot ~ -3 min


def test_derived_us76_sea_level_and_moist_consistency():
    d = derived.properties(288.15, 101325.0, 0.0)
    assert abs(d["rho"] - 1.2250) < 5e-4 and abs(d["a"] - 340.29) < 0.05 and abs(d["gamma"] - 1.4) < 1e-3
    assert abs(d["mu"] - 1.7894e-5) < 1e-8 and abs(d["k"] - 0.025326) < 5e-6
    assert abs(d["theta"] - 288.15 * (1e5 / 101325.0) ** (287.05 / 1004.68)) < 1e-9
    assert abs(d["scale_height"] - 8434.5) < 5 and abs(d["n_radio"] - 272.9) < 0.3 and abs(d["mw"] - 0.0289644) < 1e-9
    T, p = 300.0, 1e5
    es = es_liquid(T)
    qs = derived.EPS * es / (p - (1 - derived.EPS) * es)
    s = derived.properties(T, p, qs)                                        # saturated parcel
    assert abs(s["rh_liquid"] - 100) < 1e-6 and abs(s["td"] - T) < 1e-6 and abs(s["t_lcl"] - T) < 0.2
    assert s["mw"] < d["mw"] and s["theta_e"] > s["theta"] + 50 and s["n_radio"] > 350
    dry = derived.properties(np.array([250.0, 300.0]), np.array([5e4, 1e5]), np.array([0.0, 0.0]))
    assert np.allclose(dry["theta_e"], dry["theta"], rtol=2e-3)


def test_composition_sums_to_total():
    T, p, q = np.array([288.15, 220.0]), np.array([101325.0, 2e4]), np.array([0.01, 1e-5])
    c = derived.composition(T, p, q, 2023)
    tot = sum(c.values())
    assert np.allclose(tot, p / (derived.K_BOLTZ * T), rtol=1e-12)
    assert np.allclose(c["n_CO2"] / (tot - c["n_H2O"]), 369.7e-6 + 23 * 2.2125e-6)
    assert np.allclose(c["n_O2"] / (tot - c["n_H2O"]), 0.209476)
