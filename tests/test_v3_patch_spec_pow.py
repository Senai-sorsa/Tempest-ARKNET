"""V3 s1.102c: spectral-power CRPS (spec_pow_weight) and local patch energy score (patch_es_weight); both off by default."""
import numpy as np

from tempest.generator.train import DEFAULTS, train
from tests.test_spec_loss import _data


def test_default_off():
    assert DEFAULTS["spec_pow_weight"] == 0.0 and DEFAULTS["patch_es_weight"] == 0.0


def test_defaults_bit_for_bit_and_new_terms_change_loss():
    cond, target, year, meta = _data()
    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=20, eval_every=10, val_years=2)
    run = lambda c: np.asarray(train(cond, target, year, c, device="cpu", log=lambda s: None, meta=meta)["history"][-1], float)
    a = run(cfg)
    assert np.array_equal(a, run({**cfg, "spec_pow_weight": 0.0, "patch_es_weight": 0.0, "patch_es_len": 7}))   # zero weights = old path
    for extra in ({"spec_pow_weight": 0.5}, {"patch_es_weight": 0.5}, {"patch_es_weight": 0.5, "patch_es_len": 2}):
        b = run({**cfg, **extra})
        assert np.isfinite(b).all() and not np.allclose(a, b), extra


def test_lr_warmup_off_bit_for_bit_and_on_changes():
    """V3 s1.95d: lr_warmup_frac 0 = old schedule; > 0 changes training."""
    assert DEFAULTS["lr_warmup_frac"] == 0.0
    cond, target, year, meta = _data()
    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=20, eval_every=10, val_years=2)
    run = lambda c: np.asarray(train(cond, target, year, c, device="cpu", log=lambda s: None, meta=meta)["history"][-1], float)
    a = run(cfg)
    assert np.array_equal(a, run({**cfg, "lr_warmup_frac": 0.0}))
    b = run({**cfg, "lr_warmup_frac": 0.1})
    assert np.isfinite(b).all() and not np.allclose(a, b)
