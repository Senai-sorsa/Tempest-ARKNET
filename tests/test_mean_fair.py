"""RV1m-c: the fair ensemble-mean terms do not reward a smaller spread; the plain form is unchanged."""
import torch
from tempest.generator.train import mean_mse, mean_slope_penalty


def test_mean_fair():
    torch.manual_seed(0)
    B, M, D = 4000, 4, 3
    mu = torch.randn(B, D); y = mu + torch.randn(B, D); z = torch.randn(B, M, D)
    assert torch.allclose(mean_mse(mu[:, None] + z, y), ((mu[:, None] + z).mean(1) - y).pow(2).mean())
    lo, hi = (mean_mse(mu[:, None] + k * z, y, True) for k in (0.5, 2.0))
    assert abs(float(hi - lo)) < 0.1                       # plain form changes by ~0.9 here
    p = [mean_slope_penalty(mu[:, None] + k * z, y, f) for k in (0.5, 2.0) for f in (False, True)]
    assert p[2] > 0.1 and p[3] < 0.01                      # plain slope penalty grows with spread, fair does not


def test_mean_slope_clim():
    """RV1m-e: a shared climatology hides an anomaly overshoot from the raw slope; the anomaly slope sees it."""
    torch.manual_seed(1)
    B, M, D = 4000, 8, 2
    cl = 3.0 * torch.randn(B, D); a = torch.randn(B, D)
    y = cl + a + 0.5 * torch.randn(B, D)
    s = (cl + 1.6 * a)[:, None] + 0.1 * torch.randn(B, M, D)     # anomaly slope 1 / 1.6
    assert mean_slope_penalty(s, y, True) < 0.02
    assert mean_slope_penalty(s - cl[:, None], y - cl, True) > 0.1
