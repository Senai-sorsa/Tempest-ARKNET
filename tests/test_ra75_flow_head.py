"""RA75 opt-in flow / noise-aware terrain head: zero effect at init, per-member offsets once trained, cumulative mode works."""
import torch

from tempest.generator.model import Generator


def _pair(**th):
    torch.manual_seed(0)
    a = Generator(10, 12, noise_dim=8, width=32, depth=2)
    torch.manual_seed(0)
    b = Generator(10, 12, noise_dim=8, width=32, depth=2, terrain_head=dict(cols=[1, 2], height=[0.0] * 6 + [3000.0] * 6, flow=True, **th))
    return a, b


def test_flow_head_starts_with_no_effect_and_varies_per_member():
    a, b = _pair()
    b.load_state_dict(a.state_dict(), strict=False)
    x, eps = torch.randn(5, 10), torch.randn(5 * 3, 8)
    assert torch.allclose(a(x, m=3, eps=eps), b(x, m=3, eps=eps), atol=1e-6)
    torch.nn.init.normal_(b.th_net[-1].weight)
    d = b(x, m=3, eps=eps) - a(x, m=3, eps=eps)
    assert d.shape == (5, 3, 12) and float((d[:, 0] - d[:, 1]).abs().max()) > 1e-4   # offsets differ between members
    d.sum().backward()


def test_flow_head_cumulative():
    _, b = _pair(cum=dict(n_prof=12, nh=6, ts=[1.0] * 12))
    torch.nn.init.normal_(b.th_net[-1].weight)
    assert b(torch.randn(4, 10), m=2).shape == (4, 2, 12)


def test_flow_head_without_trunk_state():   # RA75c
    a, b = _pair(flow_state=False)
    assert not hasattr(b, "th_flow") and b.th_net[0].in_features == 2 + 8
    b.load_state_dict(a.state_dict(), strict=False)
    x, eps = torch.randn(5, 10), torch.randn(5 * 3, 8)
    assert torch.allclose(a(x, m=3, eps=eps), b(x, m=3, eps=eps), atol=1e-6)
    torch.nn.init.normal_(b.th_net[-1].weight)
    d = b(x, m=3, eps=eps) - a(x, m=3, eps=eps)
    assert float((d[:, 0] - d[:, 1]).abs().max()) > 1e-4   # still per member (noise)
