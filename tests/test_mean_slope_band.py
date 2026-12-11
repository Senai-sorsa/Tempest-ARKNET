"""RV1m-f': mean_slope_penalty band pooling and the small-variance mask (default path unchanged)."""
import torch
from tempest.generator.train import mean_slope_penalty
from tempest.profiles.to_heights import HEIGHTS


def _data(B=4096, M=4, D=6, sig=0.6, noise=1.0, seed=0):
    g = torch.Generator().manual_seed(seed)
    y = torch.randn(B, D, generator=g)
    return (sig * y)[:, None] + noise * torch.randn(B, M, D, generator=g), y


def test_default_unchanged():
    s, y = _data()
    m = s.mean(1); mc, yc = m - m.mean(0), y - y.mean(0)
    ref = (((mc * yc).mean(0) / (mc * mc).mean(0) - 1) ** 2).mean()
    assert torch.allclose(mean_slope_penalty(s, y), ref)
    assert torch.equal(mean_slope_penalty(s, y, True, 0.05), mean_slope_penalty(s, y, True, 0.05, None, 0.0))


def test_groups_and_mask():
    s, y = _data(sig=1.0, noise=0.5)
    p = mean_slope_penalty(s, y, True, 0.0, [[0, 1], [2, 3], [4, 5]], 0.1)
    assert p < 0.01                                   # truth = mean + noise -> fair band slope ~ 1
    s2 = s.clone(); s2[..., :2] = 0.01 * torch.randn_like(s2[..., :2])   # group 0: no signal, ~0 mean variance -> left out
    p2 = mean_slope_penalty(s2, y, True, 0.0, [[0, 1], [2, 3], [4, 5]], 0.1)
    assert torch.isfinite(p2) and p2 < 0.01


def test_mask_gradient_points_right_way():
    s, y = _data(sig=0.5, noise=1.0)                  # mean anomaly too small -> slope > 1 -> step must grow the mean
    a = s.mean(1, keepdim=True).detach().requires_grad_(True)
    p = mean_slope_penalty(a + (s - s.mean(1, keepdim=True)), y, True, 0.0, None, 0.1); p.backward()
    assert float(((-a.grad[:, 0]) * a[:, 0].detach()).sum()) > 0


def test_band_layout():
    assert HEIGHTS[0] < 1000 <= max(HEIGHTS) and max(HEIGHTS) <= 18001
