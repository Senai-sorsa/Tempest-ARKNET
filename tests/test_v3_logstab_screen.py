"""iss.12 / dr.25 log-stability screen: the target formula keeps ERA5 where nothing is added, stays stable aloft, keeps the column mean."""
import sys

import numpy as np

sys.path[:0] = [".", "scripts/global"]
import v3_logstab_screen as L


def columns(n=200, seed=0):
    r = np.random.default_rng(seed)
    era = 290.0 - 6.5e-3 * np.minimum(L.H, 11000.0) + r.normal(0, 3, (n, 1))
    dep = np.cumsum(r.normal(0, 0.8, (n, len(L.H))), 1)
    q = np.log(np.maximum(L.stability(era + dep), L.FLOOR) / np.maximum(L.stability(era), L.FLOOR))
    return era, dep, q


def test_zero_departure_returns_era5():
    era, dep, q = columns()
    # also with an unstable ground layer: the floor must not touch it where the weight is 0
    era[:, 0] += 5.0
    assert L.stability(era)[:, 0].max() < 0 and L.W[0] == 0
    np.testing.assert_allclose(L.log_target(era, 0 * dep, 0 * q), era, atol=1e-6)


def test_no_unstable_layer_where_the_weight_is_one():
    era, dep, q = columns()
    full = L.W == 1
    assert (L.stability(era + dep)[:, full] < 0).any()          # the sum in kelvin does make them
    assert (L.stability(L.log_target(era, dep, q))[:, full] > 0).all()


def test_column_mean_is_era5_plus_departure():
    era, dep, q = columns()
    np.testing.assert_allclose(L.col_mean(L.log_target(era, dep, q)), L.col_mean(era) + L.col_mean(dep), atol=1e-6)


def test_same_day_departure_is_the_plain_sum_when_all_stable():
    era, dep, q = columns()
    dep, q = dep * 0.02, None
    g0, g1 = L.stability(era), L.stability(era + dep)
    assert g0.min() > L.FLOOR and g1.min() > L.FLOOR
    t = L.log_target(era, dep, np.log(g1 / g0))
    full = L.W == 1
    np.testing.assert_allclose(L.stability(t)[:, full], g1[:, full], atol=1e-9)


def test_w1_of_a_shift():
    h = np.zeros((1, len(L.EDGES) - 1))
    g = h.copy()
    h[0, 100], g[0, 108] = 50, 50
    assert abs(L.w1(h, g) - 2.0) < 1e-9
