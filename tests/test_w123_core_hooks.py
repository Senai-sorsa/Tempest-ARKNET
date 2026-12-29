"""W1-3 core hooks (docs: data/kit/v3/agent_bridge/outbox/w12_ready_receipt.md): solar_inertia, ground_swap kind 5, the UPPER_V5_TRACK2 key. CPU only."""
import numpy as np
import torch

from tempest.generator import model as M
from tempest.generator import train as T
from tempest.output.efb_closure import analytic_solar_inertia_features

NH = len(T.HEIGHTS)


def test_off_by_default():
    assert T.DEFAULTS["UPPER_V5_TRACK2"] is False and T.DEFAULTS["solar_inertia"] is False


def test_solar_inputs_match_numpy_and_lat_stays_hidden():
    torch.manual_seed(0); r = np.random.default_rng(0); n = 64
    d, h = r.uniform(0, 2 * np.pi, (2, n))
    raw = np.c_[r.uniform(-80, 80, n), np.sin(d), np.cos(d), np.sin(h), np.cos(h), r.normal(size=n)].astype(np.float32)
    mu, sd = raw.mean(0), raw.std(0); x = torch.tensor((raw - mu) / sd)
    net = M.Generator(6, 176, width=32, depth=1, solar_inertia=dict(cols=[0, 1, 2, 3, 4], mu=mu[:5].tolist(), sd=sd[:5].tolist()))
    want = analytic_solar_inertia_features(raw[:, 0], *raw[:, 1:5].T)
    np.testing.assert_allclose(net._solar(x)[:, [0, 1, 3]].numpy(), want[:, :3], atol=1e-4)
    eps = torch.randn(n * 2, 32); y = net(x, 2, eps=eps)
    assert y.shape == (n, 2, 176) and torch.isfinite(y).all()
    raw2 = torch.tensor(raw[:, 0] * 0 + 60); x2 = x.clone(); x2[:, 0] = (raw2 - mu[0]) / sd[0]
    net._solar = lambda c, s=net._solar(x): s          # same solar inputs, other latitude: nothing else may see it
    assert torch.equal(net(x2, 2, eps=eps), net(x, 2, eps=eps))


def _case(kind):
    torch.manual_seed(1); D = 4 * NH; tm, ts = torch.zeros(D), torch.ones(D)
    s, t = torch.randn(3, 4, D), torch.randn(3, D)
    u, v = (T.PROFILE.index(k) * NH for k in "uv")
    t[:, u] = 0.5; t[:, v] = 0.0
    s[..., u] = torch.tensor([0.2, 1.0, 5.0, -4.0]); s[..., v] = 0.1
    return s, t, T.ground_swap_apply(s, t, torch.full((3,), kind), tm, ts), u


def test_kind5_only_calm_members_are_free():
    s, t, out, u = _case(5)
    assert torch.allclose(out[:, :2, u], t[:, None, u].expand(-1, 2)) and torch.allclose(out[:, 2:, u], s[:, 2:, u])
    assert T.ground_swap_mixed(torch.tensor([5]))[0, 0] and not T.ground_swap_mixed(torch.tensor([3]))[0, 0]


def test_kind5_equals_kind3_when_target_is_windy():
    s, t, _, u = _case(3)
    t[:, u] = 6.0; D = t.shape[1]
    f = lambda k: T.ground_swap_apply(s, t, torch.full((3,), k), torch.zeros(D), torch.ones(D))
    assert torch.equal(f(5), f(3))
