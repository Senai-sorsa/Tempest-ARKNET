"""REBUILD T1c: CRPS on the vertical DCT coefficients of each standardised profile (train.py spec_weight; off by default)."""
import numpy as np

from tempest.generator.train import DEFAULTS, train
from tempest.profiles.to_heights import HEIGHTS

NH = len(HEIGHTS)


def _data(n=4000, seed=1):
    rng = np.random.default_rng(seed)
    year = np.repeat(np.arange(2000, 2010), n // 10)
    doy = rng.uniform(0, 365, n)
    cond = np.stack([rng.uniform(-60, 60, n), np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), year], 1).astype(np.float32)
    target = rng.normal(size=(n, 4 * NH + 3)).astype(np.float32)
    meta = dict(cond_names=["lat", "doy_sin", "doy_cos", "year"], target_names=[f"c{i}" for i in range(4 * NH + 3)])
    return cond, target, year, meta


def test_default_off():
    assert DEFAULTS["spec_weight"] == 0.0


def test_train_with_spec_runs_and_changes_loss():
    cond, target, year, meta = _data()
    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=20, eval_every=10, val_years=2)
    a = train(cond, target, year, cfg, device="cpu", log=lambda s: None, meta=meta)
    b = train(cond, target, year, {**cfg, "spec_weight": 0.5}, device="cpu", log=lambda s: None, meta=meta)
    ha, hb = np.asarray(a["history"][-1], float), np.asarray(b["history"][-1], float)
    assert np.isfinite(hb).all() and not np.allclose(ha, hb)
