"""GX24: opt-in WGS84 latitude-aware heights (to_heights.geometric_height lat=, wgs84_regrid, profiles_from_levels lat=)."""
import numpy as np

from tempest.profiles.thermo import gravity_wgs84
from tempest.profiles.to_heights import G0, HEIGHTS, R_EARTH, geometric_height, wgs84_regrid


def _phi(h, lat, n=20000):  # numeric integral of WGS84 gravity from 0 to h
    s = np.linspace(0, h, n)
    return np.trapezoid(gravity_wgs84(lat, s), s)


def test_default_unchanged():
    z = np.array([0.0, 9.80665e4, 1.7e5])
    assert np.array_equal(geometric_height(z), R_EARTH * (z / G0) / (R_EARTH - z / G0))


def test_lat_aware_inverts_wgs84_integral():
    for lat in (0.0, 45.0, 80.0, -70.0):
        for h in (0.0, 1000.0, 10000.0, 20000.0):
            assert abs(geometric_height(_phi(h, lat), lat) - h) < 1e-3


def test_lat_sign_of_g0_error():  # GX24: g0 heights too low in the tropics, too high at the poles
    phi = _phi(10000.0, 0.0)
    assert geometric_height(phi) < 10000.0 - 20
    phi = _phi(10000.0, 80.0)
    assert geometric_height(phi) > 10000.0 + 15


def test_regrid_matches_exact():
    rng = np.random.default_rng(0)   # ERA5-like: 13 pressure levels (kinks every 0.7-3 km), smooth-ish lapse + noise
    raw_h = np.array([110, 760, 1460, 3010, 4200, 5570, 7180, 9160, 10360, 11780, 13600, 16200, 18500.0])
    raw_x = -6.5e-3 * raw_h + rng.normal(0, 1, 13)
    for lat, elev in ((1.0, 15.0), (79.0, 10.0), (28.0, 2370.0)):
        phis = G0 * elev  # ground geopotential ~ g0 * elev (any value: only differences matter)
        # exact: raw levels whose geopotential above ground is the WGS84 integral of their true AGL height
        phi_lv = np.array([_phi(elev + h, lat, 4000) - _phi(elev, lat, 4000) for h in raw_h]) + phis
        g0_agl = geometric_height(phi_lv) - geometric_height(np.float64(phis))
        stored = np.interp(HEIGHTS, g0_agl, raw_x)                  # what the built (g0-frame) store holds
        exact = np.interp(HEIGHTS, raw_h, raw_x)                   # what a WGS84-frame rebuild would hold
        got = wgs84_regrid(stored, lat, geometric_height(np.float64(phis)))
        inside = (HEIGHTS > raw_h[0] + 60) & (HEIGHTS < raw_h[-1] - 60)
        rms = lambda d: np.sqrt(np.mean(d[inside] ** 2))
        assert rms(got - exact) < 0.5 * rms(stored - exact), (lat, rms(got - exact), rms(stored - exact))


def test_regrid_nan_and_shapes():
    x = np.tile(np.arange(len(HEIGHTS), dtype=float), (3, 1)); x[1, 20] = np.nan
    out = wgs84_regrid(x, np.array([0.0, 0.0, 60.0]), np.array([0.0, 0.0, 300.0]))
    assert out.shape == x.shape and np.isnan(out[1]).sum() <= 2 and np.isfinite(out[[0, 2]]).all()
    assert np.allclose(out[0, :2], x[0, :2], atol=0.01)
