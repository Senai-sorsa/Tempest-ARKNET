"""V3 E5 / C4: opt-in cold-point height loss (train.trop_z_weight, soft_coldpoint_z). Off by default."""
import torch

from tempest.generator import train


def test_default_off():
    assert train.DEFAULTS["trop_z_weight"] == 0.0
    assert train.DEFAULTS["trop_z_tau"] == 1.0


def test_soft_argmin_small_tau():
    z = torch.tensor([5.0, 8.0, 11.0, 14.0, 17.0])
    T = torch.tensor([[250.0, 230.0, 215.0, 220.0, 225.0], [240.0, 235.0, 232.0, 226.0, 210.0]])
    got = train.soft_coldpoint_z(T, z, tau=0.05)
    assert torch.allclose(got[:, 0], torch.tensor([11.0, 17.0]), atol=1e-4)


def test_soft_argmin_smooth_and_differentiable():
    z = torch.tensor([5.0, 8.0, 11.0])
    T = torch.tensor([[220.0, 219.0, 220.0]], requires_grad=True)
    got = train.soft_coldpoint_z(T, z, tau=1.0)
    assert 7.0 < float(got) < 9.0           # two near-equal cold levels pull the height toward the middle
    got.sum().backward()
    assert torch.isfinite(T.grad).all() and T.grad.abs().sum() > 0


def test_offset_invariant():
    z = torch.tensor([5.0, 8.0, 11.0, 14.0])
    T = torch.tensor([[230.0, 221.0, 220.0, 224.0]])
    assert torch.allclose(train.soft_coldpoint_z(T, z), train.soft_coldpoint_z(T - 273.15, z), atol=1e-5)
