"""I4 (INNOVATIVE_IDEAS F6): rh_censor is off by default, a no-op on non-dpd data, and changes training on dpd data."""
import numpy as np
import torch

from tempest.generator.train import train
from tempest.profiles.to_heights import HEIGHTS, PROFILE


def _run(cfg_extra, rh_target):
    rng = np.random.default_rng(0)
    nh, n = len(HEIGHTS), 1500
    y = np.zeros((n, 4 * nh + 3), np.float32)
    first = {"u": 5.0, "v": 0.0, "T": 285.0, "RH": 0.3}     # RH = ln(dpd + 1): near saturation, so the censoring binds
    for i, v in enumerate(PROFILE):
        y[:, i * nh] = first[v] + rng.normal(0, 1 if v != "RH" else 0.3, n)
        y[:, i * nh + 1:(i + 1) * nh] = rng.normal(0, 0.05, (n, nh - 1))
    r = slice(PROFILE.index("RH") * nh, (PROFILE.index("RH") + 1) * nh)
    y[:, r] = np.maximum(np.cumsum(y[:, r], 1), 0.0) - np.concatenate([np.zeros((n, 1)), np.maximum(np.cumsum(y[:, r], 1), 0)[:, :-1]], 1)  # dpd >= 0
    y[:, 4 * nh:] = [285.0, 85000.0, 40.0]
    cond = rng.normal(size=(n, 2)).astype(np.float32)
    cfg = dict(width=16, depth=2, noise_dim=2, batch=256, steps=30, eval_every=15, val_years=1, lr=1e-3, linear_features=[], **cfg_extra)
    torch.manual_seed(0)
    ck = train(cond, y, np.repeat(np.arange(3), n // 3), cfg, device="cpu", log=lambda *_: None,
               meta=dict(cond_names=["a", "b"], target_names=[f"{v}_{h:g}" for v in PROFILE for h in HEIGHTS] + ["t2m", "sp", "rh2m"],
                         rh_target=rh_target))
    return [h[1] for h in ck["history"]]


def test_rh_censor_noop_without_dpd_and_active_with_dpd():
    assert _run({}, "rh") == _run({"rh_censor": True}, "rh")       # non-dpd data: the flag does nothing
    off, on = _run({}, "dpd"), _run({"rh_censor": True}, "dpd")
    assert off != on                                                # dpd data: the censored score is a different loss
    assert all(np.isfinite(on))
