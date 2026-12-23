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


def test_per_variable_factors():                                   # T-1 (A9): dict scale= per variable, float path unchanged
    import pytest
    from tempest.output.global_atmosphere import scale_factors
    assert scale_factors(1.3) == 1.3 and isinstance(scale_factors(2), float)
    f = scale_factors({"wind": 1.5, "v": 0.5, "T": 2.0, "sp": 0.0})
    assert f.shape == (4 * NH + 3,)
    assert np.all(f[:NH] == 1.5) and np.all(f[NH:2 * NH] == 0.5) and np.all(f[2 * NH:3 * NH] == 2.0)
    assert np.all(f[3 * NH:4 * NH] == 1.0) and list(f[4 * NH:]) == [1.0, 0.0, 1.0]
    assert np.all(scale_factors({}) == 1.0)
    for bad in ({"w": 1.0}, {"T": -1.0}, {"u": np.nan}, 11.0):
        with pytest.raises(ValueError):
            scale_factors(bad)
    x = _members()
    y = scale_members(x, f)
    assert np.allclose(y[:, :NH].std(0), 1.5 * x[:, :NH].std(0), rtol=1e-4, atol=1e-4)
    assert np.allclose(y[:, NH:2 * NH].std(0), 0.5 * x[:, NH:2 * NH].std(0), rtol=1e-4, atol=1e-4)
    assert np.allclose(y[:, 4 * NH + 1], x[:, 4 * NH + 1].mean(), atol=1e-2)
    assert np.array_equal(scale_members(x, scale_factors({"T": 1.7})), scale_members(x, np.where(np.arange(4 * NH + 3) // NH == 2, 1.7, 1.0)))
    assert np.array_equal(scale_members(x, 1.4), scale_members(x, scale_factors(1.4)))


def test_sample_dict_scale_matches_float_and_ones_is_default():
    import pytest
    try:
        atm = GlobalAtmosphere(threads=4)
    except Exception as e:                                         # no bundle on this machine
        pytest.skip(f"bundle_v3 not available: {e}")
    a, _ = atm.sample(28.5, -80.6, "2023-02-10 12:00", n=40, seed=3)
    b, _ = atm.sample(28.5, -80.6, "2023-02-10 12:00", n=40, seed=3, scale={})
    assert np.array_equal(a, b)
    c, _ = atm.sample(28.5, -80.6, "2023-02-10 12:00", n=40, seed=3, scale=1.6)
    d, _ = atm.sample(28.5, -80.6, "2023-02-10 12:00", n=40, seed=3, scale={k: 1.6 for k in ("wind", "T", "RH", "t2m", "sp", "rh2m")})
    assert np.allclose(c, d, atol=1e-3)
    e, _ = atm.sample(28.5, -80.6, "2023-02-10 12:00", n=40, seed=3, scale={"wind": 2.0})
    assert np.array_equal(e[:, 2 * NH:], a[:, 2 * NH:]) or np.allclose(e[:, 2 * NH:], a[:, 2 * NH:], atol=1e-3)
    assert e[:, :NH].std(0).mean() > 1.5 * a[:, :NH].std(0).mean()
