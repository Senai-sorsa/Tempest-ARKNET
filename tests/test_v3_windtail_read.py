"""iss.51 reader: excess above a limit, threshold-weighted CRPS, block ratio."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts" / "global"))
import v3_windtail_read as R  # noqa: E402


def test_excess_counts_only_what_is_above_the_limit():
    s = np.array([[[10., 30.], [20., 50.]]])               # one case, two members, two levels
    assert np.allclose(R.excess(s, np.array([[15., 40.]])), [[2.5, 5.]])


def test_tw_crps_is_the_fair_crps_above_the_limit_and_zero_below():
    x, y = np.random.default_rng(0).normal(size=(5, 8)), np.zeros(5)
    pair = np.abs(x[:, :, None] - x[:, None]).sum((1, 2)) / (2 * 8 * 7)
    assert np.allclose(R.tw_crps(x, y, np.full(5, -99.)), np.abs(x).mean(1) - pair)
    assert np.allclose(R.tw_crps(x, y, np.full(5, 99.)), 0)


def test_ratio_boot_same_data_gives_no_change_and_known_ratio():
    d, b = np.ones(40), np.repeat(np.arange(10), 4)
    assert R.ratio_boot(0 * d, d, b) == [0, 0, 0]
    assert R.ratio_boot(.02 * d, d, b) == [2, 2, 2]


def test_layers_start_at_12_km_and_do_not_overlap():
    a, b = R.LAYERS.values()
    assert R.H[R.HI].min() >= 12000 and (a ^ b).all()


def test_wind_step_is_the_vector_change_between_levels():
    w = np.array([[[0., 3., 3.], [0., 4., 4.]]])            # u, v at three levels
    assert np.allclose(R.wind_step(w), [[5., 0.]])
    assert np.allclose(R.speed(np.ones((1, 2, R.NH)) * np.array([3., 4.])[None, :, None]), 5)
