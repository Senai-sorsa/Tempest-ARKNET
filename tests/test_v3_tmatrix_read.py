import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "global"))
import v3_tmatrix_read as TM


def test_ratio_is_the_pooled_error_over_spread_and_skips_missing_balloons():
    g = np.random.default_rng(0); i = np.repeat(np.arange(10), 60); f = g.normal(size=(600, 40)); o = 2 * g.normal(size=600); o[::7] = np.nan
    k = g.integers(0, 10, (300, 10)); v, lo, hi = TM.ratio(f, o, i, k); q = np.isfinite(o)
    assert np.isclose(v, np.sqrt(((f.mean(1) - o)[q] ** 2).mean() / f[q].var(1, ddof=1).mean())) and lo < v < hi and 1.8 < v < 2.2
