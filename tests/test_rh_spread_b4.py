"""B4: opt-in RH spread factor below 5 km (tempest.output.global_atmosphere.rh_spread_members)."""
import numpy as np

from tempest.output.global_atmosphere import rh_spread_members
from tempest.output.site_shift import H, NH


def test_rh_spread_members():
    rng = np.random.default_rng(0)
    x = rng.uniform(0, 100, (64, 179)).astype(np.float32)
    assert np.array_equal(rh_spread_members(x, 1.0), x)                 # factor 1: same numbers
    y = rh_spread_members(x, 1.35)
    low = 3 * NH + np.flatnonzero(H < 5000)
    other = np.setdiff1d(np.arange(179), low)
    assert np.array_equal(y[:, other], x[:, other])                     # only RH below 5 km moves
    assert y[:, low].min() >= 0 and y[:, low].max() <= 100
    assert np.allclose(y[:, low].mean(0), x[:, low].mean(0), atol=8)    # mean kept up to the 0..100 clip
    z = rh_spread_members(np.full((4, 179), 50, np.float32), 1.35)
    assert np.array_equal(z, np.full((4, 179), 50, np.float32))          # no spread: unchanged


def test_rh_spread_default_is_fitted_value():
    """0oa: the shipped default is the <= 2021 fit (1.30); rh_spread=1.0 gives the old output."""
    import inspect
    from tempest.output import global_atmosphere as ga
    assert ga.RH_SPREAD == 1.30 and inspect.signature(ga.GlobalAtmosphere.sample).parameters["rh_spread"].default is None

