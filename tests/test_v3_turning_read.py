import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global"))
import v3_turning_read as W  # noqa: E402


def test_turning_is_the_sine_of_the_angle():
    r = np.random.default_rng(0); u, v = r.normal(size=(2, 60, 40)); i = np.arange(60) % 7; c, s = np.cos(.3), np.sin(.3)
    m = W.moments(u, v, 2 * (c * u - s * v), 2 * (s * u + c * v), i, 7); assert m.shape == (3, 7)     # upper wind turned by .3 rad anticlockwise and doubled
    assert np.isclose(W.turning(m.sum(1)), s)
    assert np.isclose(W.turning(W.moments(u, v, c * u + s * v, c * v - s * u, i, 7).sum(1)), -s)


def test_rule_needs_both_hemispheres():
    v, d = {"N": -.08, "S": .11}, {"N": [-.06, -.09, -.01], "S": [.06, .01, .1]}
    assert W.rule(v, d)
    for vv, dd in (({**v, "N": -.07}, d), ({**v, "S": .1}, d), (v, {**d, "N": [-.06, -.1, .01]}), (v, {**d, "S": [.06, -.01, .1]})):
        assert not W.rule(vv, dd)
