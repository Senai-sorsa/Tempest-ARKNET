"""R4-S1 balloon_ranks (opt-in): reorder keeps every node marginal exactly, fill interpolates gaps, smooth_template is a
normalised height smoother."""
import numpy as np

from tempest.calibrate import balloon_ranks as br
from tempest.profiles.to_heights import HEIGHTS

NH = br.NH


def test_reorder_keeps_marginals_and_nan_falls_back():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(5, 20, 4 * NH))
    tm = rng.normal(size=x.shape)
    tm[0, :, 3] = np.nan                                       # one column without a template keeps x's order
    y = br.reorder(x, tm, 1.0)
    assert np.array_equal(np.sort(y, 1), np.sort(x, 1))
    assert np.array_equal(y[0, :, 3], x[0, :, 3])


def test_fill_interpolates_and_blanks_short_blocks():
    h = np.asarray(HEIGHTS, float)[:NH]
    t = np.tile(h, 4)[None].copy()
    t[0, 5] = np.nan                                           # gap inside u: linear in height -> exact
    t[0, NH:2 * NH] = np.nan; t[0, NH + 3] = 1.0               # v with one level only -> all NaN
    f = br.fill(t)
    assert np.isclose(f[0, 5], h[5])
    assert np.isnan(f[0, NH:2 * NH]).all()


def test_smooth_template_constant_and_shape():
    x = np.ones((2, 3, 4 * NH))
    s = br.smooth_template(x, HEIGHTS, 1000.0)
    assert s.shape == x.shape and np.allclose(s, 1.0)          # rows of the kernel sum to 1
