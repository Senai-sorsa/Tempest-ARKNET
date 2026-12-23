"""V3 s1.17: opt-in vario_eps. Default 1e-8 unchanged; 1e-4 keeps half-precision gradients finite where 1e-8 underflows."""
import torch

from tempest.generator.s25_losses import cross_variogram_score, variogram_score


def _toy(dtype):
    torch.manual_seed(0)
    s = torch.randn(2, 4, 3 * 5).to(dtype)
    s[:, :, 5:10] = s[:, :1, 5:10]                     # one variable flat in height: zero pair differences
    s[:, :, 6:10] = s[:, :, 5:6]
    return s.requires_grad_(), torch.randn(2, 15).to(dtype)


def test_default_is_1e8():
    s, y = _toy(torch.float32)
    assert torch.equal(variogram_score(s, y, 3, 5), variogram_score(s, y, 3, 5, eps=1e-8))
    ci, cj = torch.tensor([0, 1]), torch.tensor([4, 9])
    assert torch.equal(cross_variogram_score(s, y, ci, cj), cross_variogram_score(s, y, ci, cj, eps=1e-8))


def test_half_precision_finite_with_1e4():
    for dt in (torch.float16, torch.bfloat16):
        s, y = _toy(dt)
        variogram_score(s, y, 3, 5, eps=1e-4).backward()
        assert torch.isfinite(s.grad.float()).all(), dt
    s, y = _toy(torch.float16)                          # the failure 1e-4 fixes: 1e-8 underflows to 0 in fp16
    variogram_score(s, y, 3, 5, eps=1e-8).backward()
    assert not torch.isfinite(s.grad.float()).all()
