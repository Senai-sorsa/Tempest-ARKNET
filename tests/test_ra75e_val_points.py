"""RA75e opt-in --val-points: held-out-station rows leave training and become the whole validation set; off = unchanged."""
import numpy as np
import pytest

from tempest.generator.train import apply_val_only


def test_val_only_masks():
    tr = np.array([1, 1, 0, 1, 1], bool); val = ~tr
    a, b = apply_val_only(tr, val, None)
    assert a is tr and b is val
    vo = np.array([0, 1, 0, 0, 1], bool)
    a, b = apply_val_only(tr, val, vo)
    assert a.tolist() == [1, 0, 0, 1, 0] and b.tolist() == vo.tolist() and not (a & b).any()


def test_val_only_rejects_empty_or_all():
    tr = np.ones(3, bool)
    with pytest.raises(ValueError):
        apply_val_only(tr, ~tr, np.zeros(3, bool))
    with pytest.raises(ValueError):
        apply_val_only(tr, ~tr, np.ones(3, bool))
