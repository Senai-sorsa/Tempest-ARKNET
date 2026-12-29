"""Unit tests for Track 1 (0-30 m): Guarded Kadantsev EFB closure, unfloored h_bl, solar-inertia fallback, and LSO firewall."""
import importlib
import numpy as np
import pytest

from tempest.output.efb_closure import (
    h_bl_unfloored,
    efb_safe_0_50m_closure,
    analytic_solar_inertia_features,
)

_lso = importlib.import_module("scripts.global.check_lso_buffer")
haversine_km = _lso.haversine_km
filter_lso_clean = _lso.filter_lso_clean
assert_max_year_le2018 = _lso.assert_max_year_le2018
assert_pretrained_cutoff = _lso.assert_pretrained_cutoff


def test_h_bl_unfloored_allows_shallow_nocturnal_bl():
    raw = np.array([-20.0, -2.0, 0.0, 5.0])
    h, delta = h_bl_unfloored(raw, h_min=15.0, h_scale=250.0)
    assert np.all(h >= 15.0)
    assert h[0] < 30.0  # can reach nocturnal shallow boundary layer < 30 m
    assert np.all(np.diff(h) > 0)
    assert np.all((delta >= 15.0) & (delta <= 150.0))


def test_efb_closure_stable_and_unstable_finite_monotonic():
    z = np.array([2.0, 10.0, 30.0, 50.0])
    u_st, t_st = efb_safe_0_50m_closure(z, z0=0.05, ustar=0.25, L=20.0, theta0=285.0, thstar=0.08)
    u_un, t_un = efb_safe_0_50m_closure(z, z0=0.05, ustar=0.35, L=-30.0, theta0=295.0, thstar=-0.12)
    for u, t in ((u_st, t_st), (u_un, t_un)):
        assert np.isfinite(u).all() and np.isfinite(t).all()
        assert np.all(np.diff(u) >= -1e-6)  # wind speed increases with height
    # Stable BL has warmer aloft than unstable BL relative to surface
    assert (t_st[-1] - t_st[0]) > (t_un[-1] - t_un[0])


def test_analytic_solar_inertia_fallback_zero_auth():
    feats = analytic_solar_inertia_features(
        lat=np.array([30.6, 64.8]),
        doy_sin=np.array([0.0, 1.0]),
        doy_cos=np.array([1.0, 0.0]),
        hour_sin=np.array([1.0, -1.0]),
        hour_cos=np.array([0.0, 0.0]),
        heat_cap_class=np.array([0, 2]),
    )
    arr = np.asarray(feats)
    assert arr.shape[0] == 2 and arr.shape[1] >= 4
    assert np.isfinite(arr).all()


def test_lso_and_temporal_firewall():
    d = haversine_km(np.array([30.0]), np.array([-96.0]), np.array([30.0]), np.array([-96.0]))
    assert float(d[0, 0]) == pytest.approx(0.0, abs=1e-6)
    mask = filter_lso_clean(
        lats=np.array([30.0, 30.1, 35.0]),
        lons=np.array([-96.0, -96.0, -96.0]),
        anchor_lats=np.array([30.0]),
        anchor_lons=np.array([-96.0]),
        min_km=50.0,
    )
    assert list(mask) == [False, False, True]
    assert_max_year_le2018(["2015-01-01", "2018-12-31"], max_year=2018)
    with pytest.raises(ValueError):
        assert_max_year_le2018(["2018-06-01", "2019-01-01"], max_year=2018)
    assert_pretrained_cutoff(2018, max_year=2018)
    with pytest.raises(ValueError):
        assert_pretrained_cutoff(2024, max_year=2018)
