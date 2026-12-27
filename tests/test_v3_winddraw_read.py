"""Reader for the wind draw of the fine-tune: known answers on made-up cases"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global"))
import v3_winddraw_read as W  # noqa: E402


def cases(rng, n, m, f):
    """balloons and members from one law around a shared mean; member spread times f"""
    c = {v: rng.normal(size=(n, 44)).cumsum(1) for v in "uv"}
    y = {v: c[v] + rng.normal(size=(n, 44)) for v in "uv"}; x = {v: c[v][:, None] + f * rng.normal(size=(n, m, 44)) for v in "uv"}
    return x, y


def test_right_members_pass_and_rough_ones_fail():
    r = np.random.default_rng(0); st = np.repeat(np.arange(40), 25); x, y = cases(r, 1000, 40, 1.); z = {v: x[v] - x[v].mean(1, keepdims=True) for v in "uv"}
    good, rough = W.parts(x, y), W.parts({v: x[v] + .5 * z[v] for v in "uv"}, y); rep = W.read(rough, good, st)
    for n, q in rep.items():
        if n.startswith(("rough", "eos")):
            assert abs(q["arm"] - 1) < .06, (n, q)
    assert rep["line1"] and rep["line2"] and rep["line3"]
    back = W.read(good, rough, st); assert not back["line1"] and not back["line2"]


def test_too_narrow_and_too_little_shear_fail():
    r = np.random.default_rng(1); st = np.repeat(np.arange(40), 25); x, y = cases(r, 1000, 40, 1.)
    z = {v: x[v].mean(1, keepdims=True) + .6 * (x[v] - x[v].mean(1, keepdims=True)) for v in "uv"}
    rep = W.read(W.parts(x, y), W.parts(z, y), st); assert not rep["line3"] and not rep["line4"]


def test_gaps_in_the_balloon_do_not_count():
    r = np.random.default_rng(2); x, y = cases(r, 60, 10, 1.); y["u"][5:9, 12:20] = np.nan; y["v"][:4] = np.nan
    assert all(np.isfinite(p).all() for p in W.parts(x, y).values())
    assert W.parts(x, y)["shear"][:4].sum() == 0
