"""GX9: opt-in perturbation-scale knob (GlobalAtmosphere.sample scale=, Earth-GRAM rpscale analogue)."""
import inspect

import numpy as np

from tempest.output.global_atmosphere import GlobalAtmosphere, scale_members
from tempest.output.site_shift import NH


def _members(n=64, seed=0):
    rng = np.random.default_rng(seed)
    x = rng.normal(280.0, 5.0, (n, 4 * NH + 3))
    x[:, 3 * NH:4 * NH] = rng.uniform(0, 100, (n, NH)); x[:, 4 * NH + 2] = rng.uniform(0, 100, n)
    return x.astype(np.float32)


def test_default_is_one():
    assert inspect.signature(GlobalAtmosphere.sample).parameters["scale"].default == 1.0


def test_scale_sd_mean_and_rh_clip():
    x = _members()
    other = np.r_[0:3 * NH, 4 * NH:4 * NH + 2]
    for s in (0.0, 0.5, 2.0):
        y = scale_members(x, s)
        assert np.allclose(y[:, other].mean(0), x[:, other].mean(0), atol=1e-3)
        assert np.allclose(y[:, other].std(0), s * x[:, other].std(0), rtol=1e-4, atol=1e-4)
        rh = y[:, np.r_[3 * NH:4 * NH, 4 * NH + 2]]
        assert rh.min() >= 0 and rh.max() <= 100
    assert np.allclose(scale_members(x, 1.0), x, atol=1e-4)
