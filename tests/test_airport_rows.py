"""mr.44 airport rows: row picking, bank match and which base rows give up their 10 m wind target"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global"))
import build_airport_rows as B  # noqa: E402


def test_solar_bin():
    t = np.array(["2010-01-01T00", "2010-01-01T12", "2010-01-01T23", "2010-01-01T01"], "datetime64[h]")
    assert B.solar_bin(t, [0, 0, 15, -30]).tolist() == [0, 4, 0, 7]


def test_pick_rows_caps_every_station_and_bin():
    rng = np.random.default_rng(0)
    st, b = rng.integers(0, 3, 4000), rng.integers(0, 8, 4000)
    st[st == 2] = np.where(rng.random((st == 2).sum()) < .02, 2, 1)      # one station with few reports keeps them all
    i = B.pick_rows(st, b, 50, np.random.default_rng(1))
    assert (np.diff(i) > 0).all()
    have, got = (np.bincount(st[x] * 8 + b[x], minlength=24) for x in (np.arange(4000), i))
    assert (got == np.minimum(have, 50)).all()


def test_match_bank_stays_in_the_key_and_near():
    rng = np.random.default_rng(0)
    bank, bk = rng.normal(0, 2, (5000, 2)), rng.integers(0, 4, 5000)
    d, k = rng.normal(0, 1, (300, 2)), rng.integers(0, 5, 300)            # key 4 has no bank rows
    j, dist = B.match_bank(d, k, bank, bk, rng)
    ok = k < 4
    assert (j[~ok] == -1).all() and np.isnan(dist[~ok]).all()
    assert (bk[j[ok]] == k[ok]).all() and np.allclose(np.linalg.norm(bank[j[ok]] - d[ok], axis=1), dist[ok])
    for a in np.flatnonzero(ok)[:20]:
        assert dist[a] <= np.sort(np.linalg.norm(bank[bk == k[a]] - d[a], axis=1))[7] + 1e-12


def test_swap_of_base_only_land_inside_the_range():
    names = ["lsm", *B.RANGE_COLS]
    air = np.tile(np.linspace(0, 1, 101)[:, None], (1, len(names)))
    c = np.full((4, len(names)), .5); c[0, 0] = 1; c[1, 0] = 0; c[2, 0] = 1; c[2, 3] = 2; c[3, 0] = .5
    sw, land = B.swap_of_base(c, names, air)
    assert sw.tolist() == [1, 0, 0, 1] and land.tolist() == [True, False, True, True] and sw.dtype == np.int8
