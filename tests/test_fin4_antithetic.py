"""FIN-4 antithetic (opt-in): the cross-pair spread matches a hand computation, the default (no mask) is unchanged, the mask is
reset after use, and a tiny training run works with the key on (and with Student-t noise)."""
import itertools

import numpy as np
import torch

from tempest.generator import model as M
from tempest.generator.s25_losses import energy_score_beta


def _ref(s, y, pairs, beta=1.0):
    fit = (s - y[:, None]).norm(dim=-1).pow(beta).mean(1)
    sp = sum((s[:, i] - s[:, j]).norm(dim=-1).pow(beta) for i, j in pairs) / len(pairs)
    return (fit - sp / 2).mean()


def test_cross_pairs_and_default():
    g = torch.Generator().manual_seed(0)
    s, y = torch.randn(3, 4, 5, generator=g), torch.randn(3, 5, generator=g)
    allp = list(itertools.combinations(range(4), 2))
    base_es, base_af = M.energy_score(s, y), M.afcrps(s, y, 1.0)
    assert torch.allclose(base_es, _ref(s, y, allp))
    try:
        M.set_pair_mask(4)
        cross = [(0, 2), (0, 3), (1, 2), (1, 3)]
        assert M.pair_list(4) == cross and M.pair_list(6) == list(itertools.combinations(range(6), 2))   # other m: all pairs
        assert torch.allclose(M.energy_score(s, y), _ref(s, y, cross))
        assert torch.allclose(energy_score_beta(s, y, 0.75), _ref(s, y, cross, 0.75))
        af = ((s - y[:, None]).abs().mean(1) - sum((s[:, i] - s[:, j]).abs() for i, j in cross) / len(cross) / 2).mean()
        assert torch.allclose(M.afcrps(s, y, 1.0), af)
    finally:
        M.set_pair_mask(None)
    assert torch.equal(M.energy_score(s, y), base_es) and torch.equal(M.afcrps(s, y, 1.0), base_af)


def test_cross_pair_unbiased():
    # +/- pairs of N(0, 1): the cross-pair afcrps has the same mean as with independent draws (within-pair |e - (-e)| would not)
    torch.manual_seed(1)
    y = torch.zeros(200000, 1)
    e = torch.randn(200000, 2, 1)
    s = torch.stack([e[:, 0], -e[:, 0], e[:, 1], -e[:, 1]], 1)
    iid = torch.randn(200000, 4, 1)
    try:
        M.set_pair_mask(4)
        a = float(M.afcrps(s, y, 1.0))
    finally:
        M.set_pair_mask(None)
    b = float(M.afcrps(iid, y, 1.0))
    assert abs(a - b) < 0.01 and abs(b - (2 / np.pi) ** .5 * (1 - 1 / 2 ** .5)) < 0.01   # CRPS of N(0,1) at 0


def test_training_runs_with_key():
    from test_flags_off import run
    on = run({"antithetic": True})
    off = run()
    assert on["member0"]["sha"] != off["member0"]["sha"]
    assert all(np.isfinite(on["member0"]["val"]))
    assert M._PAIR["mask"] is None
    t = run({"antithetic": True, "noise_t_dims": 4, "noise_t_nu": 4.0})
    assert all(np.isfinite(t["member0"]["val"]))
