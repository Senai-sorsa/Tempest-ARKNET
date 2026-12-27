"""dr.40 ss_link_weight (train.py, opt-in): off = the same weights; shear and N2 as computed by hand; finite gradients; blind to scaling."""
import numpy as np
import torch

from tempest.generator import train as T
from tempest.generator.build_dataset import target_names
from tempest.generator.features import FEATURES
from tempest.generator.s25_losses import cross_corr_loss
from tempest.profiles.thermo import CP
from test_v3_resume import data

CFG = dict(width=16, depth=2, noise_dim=12, noise_t_dims=4, noise_t_nu=4.0, batch=128, steps=6, eval_every=3, val_years=2, lr=2e-3, val_rows=500, m=4)
H = [1000.0, 2000.0, 3000.0]


def fit(**extra):
    torch.manual_seed(0)
    c, base, year = data()
    return T.train(c, base, year, dict(CFG, **extra), out=None, device="cpu", log=lambda *_: None, members=1,
                   meta=dict(cond_names=list(FEATURES), target_names=target_names()))


def state(ck):
    return ck.get("members", [ck])[0]["state"]


def same(a, b):
    return all(torch.equal(state(a)[k], state(b)[k]) for k in state(a))


def prof(u, v, t):
    p = torch.zeros(len(T.PROFILE), 3, dtype=torch.float64)
    for name, x in (("u", u), ("v", v), ("T", t)):
        p[T.PROFILE.index(name)] = torch.tensor(x, dtype=torch.float64)
    return p


def test_off_is_bit_for_bit_and_on_changes():
    ref = fit()
    assert same(ref, fit(ss_link_weight=0.0))
    on = fit(ss_link_weight=0.1)
    assert not same(ref, on)
    assert all(torch.isfinite(x).all() for x in state(on).values() if x.is_floating_point())


def test_shear_and_n2_by_hand():
    f = T.shear_n2(prof([0, 3, 3], [0, 4, 4], [280, 270, 270]), H)          # shear 5 m/s per km, then 0; lapse 10 K/km, then 0
    n2 = [9.80665 / 275 * (-0.01 + 9.80665 / CP), 9.80665 / 270 * (9.80665 / CP)]
    np.testing.assert_allclose(f, [1e2 * np.sqrt(25e-6 + 1e-6), 1e2 * 1e-3, 1e4 * n2[0], 1e4 * n2[1]], rtol=1e-9)
    assert f[2] < 0                                                          # 10 K/km is unstable


def test_gradient_is_finite_at_zero_shear_and_unstable_layers():
    g = torch.Generator().manual_seed(0)
    p = prof([5, 5, 5], [0, 0, 0], [280, 268, 256]).expand(6, 4, -1, -1).clone()       # zero shear, 12 K/km
    y = p[:, 0] + torch.randn(p[:, 0].shape, generator=g, dtype=p.dtype)
    p[:, 1:] += torch.randn(p[:, 1:].shape, generator=g, dtype=p.dtype)               # member 0 keeps exactly zero shear
    p.requires_grad_()
    k = torch.arange(2)
    cross_corr_loss(T.shear_n2(p, H), T.shear_n2(y, H), k, k + 2).backward()
    assert torch.isfinite(p.grad).all() and p.grad.abs().sum() > 0


def test_scaling_earns_nothing_and_pairing_does():
    g = torch.Generator().manual_seed(0)
    a = torch.randn(4000, 4, 2, generator=g)
    y = torch.randn(4000, 1, generator=g).expand(-1, 2)
    loss = lambda s: float(cross_corr_loss(s, y, torch.tensor([0]), torch.tensor([1])))
    mu = a.mean(1, keepdim=True)
    np.testing.assert_allclose(loss(mu + (a - mu) * torch.tensor([0.6, 1.4])), loss(a), rtol=1e-3)
    assert loss(torch.stack([a[..., 0], a[..., 0] + a[..., 1]], -1)) < loss(a) - 0.1
