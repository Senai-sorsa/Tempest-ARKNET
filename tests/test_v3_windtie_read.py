import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global"))
import v3_windtie_read as W  # noqa: E402


def test_tie_is_the_correlation_of_departures():
    r = np.random.default_rng(0); a = r.normal(size=(60, 40)); b = .5 * a + np.sqrt(.75) * r.normal(size=a.shape); i = np.arange(60) % 7
    m = W.moments(a, b, i, 7); assert m.shape == (3, 7)
    assert np.isclose(W.tie(m.sum(1)), (a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum())) and abs(W.tie(m.sum(1)) - .5) < .05


def test_rule_needs_both_hemispheres_and_a_clear_range():
    ok = {"both": [.12, .02, .2], "N": [.1, 0, .2], "S": [.06, -.1, .2]}
    assert W.rule(ok)
    for h, v in (("both", [.09, .02, .2]), ("both", [.12, -.01, .2]), ("N", [-.01, -.1, .1]), ("S", [.04, 0, .1])):
        assert not W.rule({**ok, h: v})
