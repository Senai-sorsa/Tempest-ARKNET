import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.getcwd(), "scripts", "global"))
from v3_p18_pair import pair  # noqa: E402


def test_pair_sees_a_small_shift_that_shared_case_noise_would_hide():
    r = np.random.default_rng(0); n = 800; c = r.normal(size=n) * 3; o = c + r.normal(size=n); o[:20] = np.nan
    f = c[:, None] + r.normal(size=(n, 40)); wide = f.mean(1, keepdims=True) + 1.1 * (f - f.mean(1, keepdims=True)); st = np.arange(n) % 40
    v, d = pair([f, f, wide], o, st)
    assert abs(v[0] - 1) < .1 and d[0] == [0, 0, 0]
    assert abs(d[1][0] - v[0] * (1 / 1.1 - 1)) < 1e-6 and d[1][1] < d[1][0] < d[1][2] < 0
    assert d[1][2] - d[1][1] < .03        # both nets share the case noise
