"""Belt guards: known profiles give a known inversion share, gaps in the balloon count for the net too, and the two lines act at their limits."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "global"))
import v3_beltguard_read as B  # noqa: E402

H = np.array([10.0, 100, 500, 1000, 2000])


def test_inversion_share_and_gap():
    flat, inv = np.array([290.0, 289, 286, 283, 276]), np.array([280.0, 281, 285, 279, 272])
    x = dict(T=np.stack([np.stack([flat, inv])] * 3)); y = dict(T=np.stack([inv, flat, inv]))
    net, obs, n = B.inversion_share(x, y, H); assert n == 3 and np.isclose(net, .5) and np.isclose(obs, 2 / 3)
    y["T"][0, 1:3] = np.nan; y["T"][2, 0] = np.nan      # the warm heights are unseen in case 0, case 2 has no T at 10 m
    net, obs, n = B.inversion_share(x, y, H); assert n == 2 and np.isclose(net, .25) and obs == 0


def test_lines():
    g = lambda s, i: {b: {"shear u 3-6 km": s, "shear v 3-6 km": 1.0, "inversion": i} for b in B.BELTS}
    assert all(B.lines(g(1, .3), g(.96, .295)).values())
    assert B.lines(g(1, .3), g(.94, .28)) == {"shear 3-6 km": False, "inversion": False}
