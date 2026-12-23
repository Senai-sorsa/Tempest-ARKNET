"""D5: opt-in Mode F mixture draw (mix_draw) self-check."""
import numpy as np
import pytest

from tempest.forecast.modeF_global import mix_draw


def _arms(n=400, d=3):
    return [(np.full((n, d), c), np.full((n, d), 0.1)) for c in (-5.0, 0.0, 5.0)]


def test_single_arm_weight_is_that_arm():
    x = mix_draw(_arms(), [0, 1, 0], m=20)
    assert x.shape == (400, 20, 3) and abs(x.mean()) < 0.01 and abs(x.std() - 0.1) < 0.01


def test_weights_give_member_shares_per_column():
    w = np.array([[0.5, 0.0, 0.2], [0.0, 1.0, 0.3], [0.5, 0.0, 0.5]])
    x = mix_draw(_arms(), w, m=50)
    for j in range(3):
        share = [(np.abs(x[..., j] - c) < 1).mean() for c in (-5, 0, 5)]
        assert np.allclose(share, w[:, j], atol=0.02)


def test_bad_weights_rejected():
    with pytest.raises(ValueError):
        mix_draw(_arms(), [0.5, 0.2, 0.2])
    with pytest.raises(ValueError):
        mix_draw(_arms(), [1.5, -0.5, 0.0])


def test_d1_coupled_keeps_weights_and_one_arm_per_member():
    w = np.array([[0.3, 0.3, 0.3], [0.4, 0.4, 0.4], [0.3, 0.3, 0.3]])
    a = mix_draw(_arms(), w, m=50, seed=2)
    b = mix_draw(_arms(), w, m=50, seed=2, coupled=False, z=None)
    assert np.array_equal(a, b)                                            # off = bit-for-bit
    x = mix_draw(_arms(), w, m=50, coupled=True)
    arm = np.rint(x / 5)                                                   # -1, 0, 1 per draw
    assert (arm == arm[..., :1]).all()                                     # equal weights: one arm across the profile
    for j in range(3):
        assert np.allclose([(arm[..., j] == c).mean() for c in (-1, 0, 1)], w[:, j], atol=0.02)
    z = np.zeros((400, 50, 3))
    assert np.allclose(np.abs(mix_draw(_arms(), w, m=50, coupled=True, z=z)) % 5, 0)   # z used as given
    with pytest.raises(ValueError):
        mix_draw(_arms(), w, m=50, z=z[:, :10])
