"""V3 0s5 (blueprint P0-4): dryden.NYQUIST_EXACT on by default; the von Karman field keeps unit variance even on tiny grids."""
import numpy as np

from tempest_weather.flight import dryden


def test_nyquist_exact_default_and_variance(monkeypatch):
    assert dryden.NYQUIST_EXACT is True
    n, nz = 40000, 8
    x = dryden._karman_field(n, nz, 2.0, np.full(n, 2.5), np.random.default_rng(1), "trans")
    assert abs(x.var() - 1.0) < 0.012, x.var()
    monkeypatch.setattr(dryden, "NYQUIST_EXACT", False)                      # old normaliser still reachable
    y = dryden._karman_field(n, nz, 2.0, np.full(n, 2.5), np.random.default_rng(1), "trans")
    assert y.var() < x.var() and np.allclose(x / y, x[0, 0] / y[0, 0])       # same field, only the scale moves
