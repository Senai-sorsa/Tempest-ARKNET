import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "global"))
import balloon_wind_gaps as bg   # noqa: E402
import wind_gap_fill as gf       # noqa: E402

H = np.array([10, 50, 100, 150, 200, 300, 500, 750, 1000.0])


def test_a_balloon_that_bends_like_era5_is_recovered_and_the_rest_stays():
    era = np.stack([np.log(H / 0.1), np.log(H / 0.1)])
    truth = 1.3 * era                                     # the balloon: same shape, 30 % stronger
    obs = truth.copy()
    line = np.interp(H, [10, 500], truth[0][[0, 6]])
    obs[:, 1:6] = line[1:6]                               # no wind reported between 10 and 500 m
    lo, hi = np.full((2, 5), 10.0), np.full((2, 5), 500.0)
    gap = np.array([[1] * 5, [0] * 5], np.uint8)          # row 1: reported there, must not change
    out, n = gf.fill(obs, era, lo, hi, gap, H, bg.HB)
    assert n == 4 and (out[1] == obs[1]).all()
    assert (out[0, [0, 1, 6, 7, 8]] == obs[0, [0, 1, 6, 7, 8]]).all()   # 50 m and all other heights untouched
    left = 1 - np.array(list(gf.Q.values())) / 1.3        # what the 30 % stronger balloon bend leaves open
    assert np.allclose((out - truth)[0, 2:6], left * (obs - truth)[0, 2:6])


def test_unknown_gaps_and_missing_values_are_left_alone():
    era = np.log(H / 0.1)[None]
    obs = 1.2 * era
    obs[0, 3] = np.nan
    nan = np.full((1, 5), np.nan)
    out, n = gf.fill(obs, era, nan, nan, np.full((1, 5), 255, np.uint8), H, bg.HB)
    assert n == 0 and np.array_equal(out, obs, equal_nan=True)
    out, n = gf.fill(obs, era, np.full((1, 5), 10.0), np.full((1, 5), 500.0), np.ones((1, 5), np.uint8), H, bg.HB)
    assert n == 3 and np.isnan(out[0, 3])


def test_brackets_and_flags():
    lo, hi, gap = bg.brackets(np.array([0.0, 95.0, 400.0]))
    assert gap.tolist() == [1, 0, 1, 1, 1] and lo[1] == 95 and hi[1] == 400     # HB 50, 100, 150, 200, 300
    lo, hi, gap = bg.brackets(np.array([120.0, 130.0]))
    assert (gap == 255).all() and np.isnan(lo).all()                             # nothing on one side: not known


def test_file_must_belong_to_the_pairs(tmp_path):
    p, t = np.array([1, 2], np.int32), np.array(["2001-01-01T00", "2001-01-01T12"], "datetime64[h]")
    f = tmp_path / "g.npz"
    np.savez(f, lo=0, hi=0, gap=0, heights=bg.HB, point=p, time=t)
    gf.load(f, p, t)
    with pytest.raises(SystemExit):
        gf.load(f, p[::-1], t)


def test_step_change_is_the_change_of_the_layout():
    import wind_gap_overlay as wo
    rng = np.random.default_rng(0)
    old, d = rng.normal(size=(5, 9)), rng.normal(size=(5, 9))
    lay = lambda p: np.diff(p, axis=1, prepend=0.0)      # value at 10 m, then steps upward
    assert np.allclose(lay(old) + wo.step_change(d, 9), lay(old + d))


def test_reader_counts_only_a_step_nearer_to_the_masts_as_gain():
    import v3_gapfill_read as gr
    rng = np.random.default_rng(1)
    mast = np.linspace(1.8, 2.2, 20)
    near, over = np.c_[mast, mast - 1, mast - .5], np.c_[mast, mast - 1, mast + 1.5]
    assert gr.nearer(near, rng) == [0.5, 0.5, 0.5]
    assert gr.nearer(over, rng)[2] < 0                    # past the masts by more than the base missed: a loss
    x = rng.normal(size=(6, 9)); y = rng.normal(size=6)
    pair = np.abs(x[:, :, None] - x[:, None, :]).mean((1, 2)) / 2
    assert np.allclose(gr.member_crps(x, y), np.abs(x - y[:, None]).mean(1) - pair)
