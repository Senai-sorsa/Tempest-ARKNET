"""D-32: goal-2 guards 1 and 2 at the heights the balloon reported (scripts/global/reported_heights.py)."""
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global"))
import reported_heights as RH
import v3_goal2_table as G

H = np.asarray(G.H, float)


def file_dict(n, wind, T):
    d = dict(version=RH.VERSION, heights_m=H.tolist(), case=[f"c{i}" for i in range(n)], wind=[wind] * n, temperature=[T] * n)
    return d | {"sha256": RH.digest(d)}


def test_kept_uses_the_nearest_height_and_both_ends():
    k = RH.kept(np.array([H[5] + .4 * (H[6] - H[5]), H[9] - .4 * (H[9] - H[8])]), H)
    assert np.flatnonzero(k).tolist() == [0, 5, 9, len(H) - 1]
    assert np.flatnonzero(RH.kept(np.array([]), H)).tolist() == [0, len(H) - 1]


def test_apply_is_a_straight_line_over_the_missing_heights_only():
    k = np.ones(len(H), int); k[[7, 8, 20]] = 0; full = "1" * len(H)
    A = RH.lines(file_dict(2, "".join(map(str, k)), full), ["c1", "c0"], H)
    q = {v: np.random.default_rng(i).normal(size=(2, 3, len(H))) for i, v in enumerate("uvT")}; q["u"][0, 1] = np.nan; r = RH.apply(A, q); on = k == 1
    assert np.allclose(r["u"][..., on], q["u"][..., on], equal_nan=True) and np.allclose(r["T"], q["T"]) and np.isnan(r["u"][0, 1]).all()
    assert np.allclose(r["v"][1, 2], np.interp(H, H[on], q["v"][1, 2][on]))


def test_file_is_checked(tmp_path):
    f = tmp_path / "h.json"; d = file_dict(2, "1" * len(H), "1" * len(H)); f.write_text(json.dumps(d)); assert RH.load(f)["case"] == ["c0", "c1"]
    f.write_text(json.dumps(d | {"wind": ["1" * (len(H) - 1) + "0"] * 2}))
    with pytest.raises(SystemExit, match="edited"):
        RH.load(f)
    with pytest.raises(SystemExit, match="no raw report"):
        RH.lines(d, ["c0", "c9"], H)
    with pytest.raises(SystemExit, match="no raw report"):
        RH.lines(d | {"wind": ["", d["wind"][1]]}, ["c0"], H)


def test_other_years_and_holdout_places_are_refused(monkeypatch):
    from tempest.geo import holdout
    c = pd.DataFrame(dict(year=[2019, 2021], lat=[48.0, 48.0], lon=[8.0, 8.0])); monkeypatch.setattr(holdout, "locked_mask", lambda la, lo: np.zeros(len(la), bool)); RH.check_cases(c)
    with pytest.raises(SystemExit):
        RH.check_cases(c.assign(year=[2019, 2022]))
    monkeypatch.setattr(holdout, "locked_mask", lambda la, lo: np.ones(len(la), bool))
    with pytest.raises(SystemExit):
        RH.check_cases(c)


def test_same_heights_ratio_is_one_for_the_balloon_and_drops_unseen_steps():
    n = 40; z = np.arange(len(H)); y = {k: np.random.default_rng(i).normal(size=(n, len(H))).cumsum(1) for i, k in enumerate("uv")} | {"T": np.tile(290 - .012 * H, (n, 1))}
    thr = {k: np.full((n, 1), 1e9) for k, _, _ in G.TAILS}
    w = "".join("1" if i % 3 == 0 else "0" for i in z); A = RH.lines(file_dict(n, w, "1" * len(H)), [f"c{i}" for i in range(n)], H)
    on = RH.kept(H[::3], H); line = {k: np.stack([np.interp(H, H[on], q) for q in y[k][:, on]]) for k in "uv"} | {"T": y["T"]}
    full = {k: q[:, None] for k, q in y.items()}
    r = G.same_heights(full, line, thr, A)                                     # a balloon that only shows its reported heights, a member with all of them
    assert np.allclose(r[1][0], 1) and r[1][1] and np.allclose(r[2][0], 1) and r[2][1]
    X, Y = G.feats(full, thr), G.feats({k: q[:, None] for k, q in line.items()}, thr); k = G.PARTS[1][0]
    assert np.mean(X[k]) / np.mean(Y[k]) > 1.1                                   # the reading at all heights blames the member
