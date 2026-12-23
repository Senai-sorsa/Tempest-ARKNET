"""V3 C5 partner rows (build_global --pair-share, opt-in): pair_rows / remap_pairs."""
import numpy as np

from tempest.generator.build_global import pair_rows, remap_pairs


def test_pair_rows_partners_are_next_time_same_point():
    rng = np.random.default_rng(0)
    t = np.array([0, 1, 2, 4, 4]); p = np.array([3, 1, 0, 2, 5])
    t2, p2, pair = pair_rows(t, p, 5, 1.0, rng)
    assert np.array_equal(t2[:5], t) and np.array_equal(p2[:5], p)          # originals kept in place
    has = pair[:5] >= 0
    assert np.array_equal(has, t + 1 < 5)                                    # no partner past the month
    for i in np.nonzero(has)[0]:
        j = pair[i]
        assert t2[j] == t2[i] + 1 and p2[j] == p2[i] and pair[j] == i         # symmetric link
    assert len(t2) == 5 + has.sum()


def test_pair_share_zero_adds_nothing():
    t, p, pair = pair_rows(np.arange(4), np.arange(4), 10, 0.0, np.random.default_rng(1))
    assert len(t) == 4 and (pair == -1).all()


def test_remap_pairs_after_filter():
    pair = np.array([3, -1, 4, 0, 2])
    ok = np.array([True, True, False, True, True])
    out = remap_pairs(pair, ok)
    assert out.tolist() == [2, -1, 0, -1]                                    # kept rows 0 1 3 4 -> 0 1 2 3; row 4 lost row 2
