"""mr.50 --sized: the left-over's size is fitted per case; Law itself stays as judged."""
import os, sys

import numpy as np
import pytest

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "scripts", "global")]
import v3_mr50_launch as L


def pairs(n, seed, m=100):
    """the prior's spread varies threefold between days, the errors do not"""
    q = np.random.default_rng(seed); smooth = lambda x: np.apply_along_axis(lambda a: np.convolve(a, np.ones(9) / 3, "same"), -1, x.reshape(*x.shape[:-1], 3, 44)).reshape(x.shape) + .1 * q.standard_normal(x.shape)
    f = np.exp(q.uniform(-.55, .55, n)); y = smooth(q.standard_normal((n, 132))); X = smooth(q.standard_normal((n, m, 132))) * f[:, None, None]
    d = dict(st=q.integers(0, 40, n), lat=np.full(n, 45.), y=y, X=X, m0=np.zeros((n, 132)), old=.5 * y + smooth(q.standard_normal((n, 132))))
    return d, f


@pytest.mark.parametrize("low", [False, True])
def test_size_follows_the_errors_not_the_prior(low):
    d, _ = pairs(600, 1); j, f = pairs(300, 2); k = ~L.LOW if low else np.ones(132, bool); gap = {}
    for C in (L.Law, L.Sized):
        x = C(d, d["X"], low).on(j, j["X"]); lo, hi = np.percentile(x, [5, 95], 1); I = ((j["y"] >= lo) & (j["y"] <= hi))[:, k].mean(1); gap[C] = I[f > 1.3].mean() - I[f < .77].mean()
        if low:
            assert np.array_equal(x[:, :, L.LOW], np.repeat(j["y"][:, None, L.LOW], x.shape[1], 1))
        else:
            mean = x.mean(1)
            gap.setdefault("mean", mean); assert np.allclose(mean, gap["mean"])   # same centre, only the size differs
    assert gap[L.Law] > .1 and abs(gap[L.Sized]) < .04


def test_needs_exactly_one_of_fields_and_sized(tmp_path, monkeypatch):
    for more in ([], ["--sized", "--fields", "x"]):
        monkeypatch.setattr(sys, "argv", ["x", "--out", str(tmp_path / "o.json")] + more)
        with pytest.raises(SystemExit):
            L.main()
