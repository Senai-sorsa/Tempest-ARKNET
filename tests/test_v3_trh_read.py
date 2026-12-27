import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global"))
import v3_trh_read as R


def test_contrast_is_upper_minus_lower_and_leaves_the_middle_out():
    h = np.array([1000., 1500, 2000, 2500, 3000])
    assert R.contrast(np.array([[1., 3, 99, 5, 7]]), h, (1000, 3000))[0] == 4


def test_tie_from_moments_is_the_correlation():
    a, b = np.random.default_rng(0).normal(size=(2, 500)); b = b - .5 * a; a, b = a - a.mean(), b - b.mean()
    assert np.isclose(R.tie(np.array([a @ a, b @ b, a @ b])), np.corrcoef(a, b)[0, 1])


def test_wet_needs_one_piece_of_500_m():
    h = np.arange(0., 1600, 250)
    x = np.array([[95, 95, 95, 50, 50, 50, 50], [95, 95, 50, 95, 95, 50, 95], [50, 50, 50, 50, 95, 95, 95], [90, 90, 90, 90, 90, 90, 90]], float)
    assert R.wet(x, h).tolist() == [True, False, True, False]


def test_crps_is_fair_and_matches_pairs():
    rng = np.random.default_rng(1); X, y = rng.normal(size=(3, 7, 2)), rng.normal(size=(3, 2))
    want = np.abs(X - y[:, None]).mean(1) - np.abs(X[:, :, None] - X[:, None]).sum((1, 2)) / (2 * 7 * 6)
    assert np.allclose(R.crps(X, y), want)
