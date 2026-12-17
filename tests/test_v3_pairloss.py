"""V3 C5 (opt-in train.pair_weight): paired-time energy score with learned per-dimension code memory."""
import numpy as np
import torch

from tempest.generator import train as T
from tempest.generator.build_dataset import target_names
from tempest.generator.features import FEATURES


def test_default_off():
    assert T.DEFAULTS["pair_weight"] == 0.0


def test_pair_codes_correlation_follows_tau():
    g = torch.Generator().manual_seed(0)
    e0, fr = torch.randn(4000, 1, 3, generator=g), torch.randn(4000, 1, 3, generator=g)
    log_tau = torch.log(torch.tensor([10.0, 57.0, 1e6]))
    e1 = T.pair_codes(e0, fr, torch.full((4000,), 24.0), log_tau)
    r = [float(np.corrcoef(e0[:, 0, d], e1[:, 0, d])[0, 1]) for d in range(3)]
    want = np.exp(-24.0 / np.array([10.0, 57.0, 1e6]))
    assert np.allclose(r, want, atol=0.04)
    assert torch.allclose(e1.std(0), torch.ones(1, 3), atol=0.05)          # marginal stays N(0, 1)
    assert torch.allclose(T.pair_codes(e0, fr, torch.zeros(4000), log_tau), e0, atol=1e-3)   # dt 0: same code


def test_pair_index_keeps_training_pairs_once():
    pairs = np.array([1, 0, 3, 2, -1, 6, 5])
    dt = np.array([25, -25, 1, -1, 0, 25, -25])
    tr = np.array([0, 1, 2, 5, 6])                        # row 3 is not a training row -> pair (2, 3) dropped
    a, b, d = T.pair_index(tr, pairs, dt)
    assert list(zip(a, b)) == [(0, 1), (3, 4)] and d.tolist() == [25, 25]


def test_kept_pairs_renumbers():
    d = dict(row_pair=np.array([2, -1, 0, 4, 3]), pair_dt_h=np.array([25, 0, -25, 1, -1]))
    m = np.array([True, True, True, False, True])
    rp, dt = T.kept_pairs(d, m)
    assert rp.tolist() == [2, -1, 0, -1] and dt.tolist() == [25, 0, -25, -1]


def test_pair_loss_trains_and_learns_tau():
    rng = np.random.default_rng(3)
    n = 4000
    cond = rng.normal(size=(n, len(FEATURES))).astype(np.float32)
    cond[:, FEATURES.index("year")] = np.repeat(np.arange(2000, 2010), n // 10)
    base = rng.normal(size=(n, 4 * 44 + 3)).astype(np.float32) * 0.3
    base[1::2] = base[0::2] + rng.normal(size=base[1::2].shape).astype(np.float32) * 0.05   # partners nearly equal: strong memory
    base[:, 2 * 44] += 280
    year = cond[:, FEATURES.index("year")].astype(np.int16)
    pairs = np.arange(n) ^ 1                                  # rows (0, 1), (2, 3), ...
    dt = np.where(np.arange(n) % 2 == 0, 25, -25)
    cfg = dict(width=32, depth=2, noise_dim=4, batch=256, steps=30, eval_every=15, val_years=2, lr=2e-3, val_rows=500,
               pair_weight=1.0, pair_batch=128, pair_tau_lr=0.05)
    torch.manual_seed(0)
    ck = T.train(cond, base, year, cfg, device="cpu", log=lambda *_: None, members=1, pairs=pairs, pair_dt=dt,
                 meta=dict(cond_names=list(FEATURES), target_names=target_names()))
    tau = np.array(ck["pair_tau_h"])
    assert tau.shape == (4,) and np.isfinite(tau).all() and not np.allclose(tau, 57.0)
    assert np.isfinite([x[2] for x in ck["history"]]).all()
