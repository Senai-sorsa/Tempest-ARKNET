"""scripts/global/v3_dircount_read.py: the count of fine directions with too little (or too much) variance (mr.84)."""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "global"))
import v3_dircount_read as DR  # noqa: E402
from tempest.generator import train as TR  # noqa: E402


def cov(n=12, seed=0):
    Q = np.linalg.qr(np.random.default_rng(seed).normal(size=(n, n)))[0]
    return Q, np.linspace(4, 1, n)


def test_equal_covariance_counts_nothing():
    Q, e = cov(); C = Q @ np.diag(e) @ Q.T
    r = DR.ratios(C, C, C, C, keep=1 - 1e-9)
    assert np.allclose(r, 1) and DR.counts(r).tolist() == [0, 0, 0, len(r)]


def test_one_narrow_and_one_wide_direction_are_found():
    Q, e = cov(); C = Q @ np.diag(e) @ Q.T; f = np.ones(12); f[4], f[7] = .3, 3
    s = 1 / np.sqrt(np.diag(C)); W = (Q * s[:, None]) @ np.diag(e * f) @ (Q * s[:, None]).T / np.outer(s, s)
    c = DR.counts(DR.ratios(W, C, W, C, keep=1 - 1e-9))
    assert c[0] == 1 and c[1] == 1 and c[2] == 1


def test_read_is_blind_to_block_size_and_uses_both_halves():
    Q, e = cov(); C = Q @ np.diag(e) @ Q.T; n = np.array([5., 9., 2., 7.]); S = n[:, None, None] * C; half = np.array([True, False, True, False])
    assert DR.read(.3 * S, S, n, n, half, np.ones(4))[0] == DR.read(.3 * S, S, n, n, half, np.ones(4))[3] > 0
    assert DR.read(S, S, n, n, half, np.ones(4))[0] == 0


def test_refused_options_exist_in_the_trainer():
    """a renamed option would slip past the refusal without a word"""
    assert [k for k in DR.REFUSE if k not in TR.DEFAULTS] == []
