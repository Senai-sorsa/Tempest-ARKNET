"""D-27: 100-300 m wind on reported balloon levels only (reported_wind.py, v3_screen_score.py --reported)"""
import json
import sys

import numpy as np
import pytest

sys.path[:0] = ["scripts/global"]
import balloon_wind_gaps as BG
import reported_wind as RW

H = np.array([10., 50., 100., 150., 200., 300., 500.])


def table(tmp_path, gap, q=(5., 6., 7., 8.)):
    d = dict(version=RW.VERSION, heights_m=list(RW.HEIGHTS), fit_years=[2005, 2018], min_reports=20, case=["a", "b", "c"], gap=gap, q90={"s": list(q)}, reports={"s": [99] * 4})
    d["sha256"] = RW.digest(d); f = tmp_path / "r.json"; f.write_text(json.dumps(d)); return f


def test_rule_is_the_one_of_the_gap_table():
    # reports at 0, 92, 230, 1000 m: 100 m within 15 m; 150 and 200 m within 58 and 30 (> 30, <= 40); 300 m 70 > 60; outside the column = not known
    assert BG.brackets(np.array([0., 92., 230., 1000.]))[2][1:].tolist() == [0, 1, 0, 1]
    assert BG.brackets(np.array([120., 230.]))[2][1:].tolist() == [255, 0, 0, 255]


def test_only_wind_at_the_four_heights_goes_and_inputs_stay(tmp_path):
    d = RW.load(table(tmp_path, [[0, 1, 255, 0], [0, 0, 0, 0], [1, 1, 1, 1]])); y = {v: np.ones((2, 7)) for v in "uvT"}
    thr = {"spd>q90": {"s": np.arange(7.), "other": np.arange(7.)}, "T>q90": {"s": np.zeros(7)}}
    out, t = RW.apply(d, ["c", "a"], y, H, thr)                                                                # by case name, not by row
    assert np.isnan(out["u"][0, 2:6]).all() and np.isfinite(out["u"][0, [0, 1, 6]]).all()
    assert np.isnan(out["v"][1]).tolist() == [False, False, False, True, True, False, False]
    assert np.isfinite(out["T"]).all() and all(np.isfinite(a).all() for a in y.values())
    assert t["spd>q90"]["s"].tolist() == [0, 1, 5, 6, 7, 8, 6] and thr["spd>q90"]["s"][2] == 2 and t["T>q90"] is thr["T>q90"]
    assert np.isnan(t["spd>q90"]["other"][2:6]).all()                                                          # no own reports: no threshold
    with pytest.raises(SystemExit):
        RW.apply(d, ["a", "x"], y, H, thr)


def test_an_edited_file_is_refused(tmp_path):
    f = table(tmp_path, [[0] * 4] * 3); RW.load(f); f.write_text(f.read_text().replace("[[0,", "[[1,", 1).replace("[[0, ", "[[1, ", 1))
    with pytest.raises(SystemExit):
        RW.load(f)


def test_q90_reads_reports_only():
    s = np.tile(np.arange(100.)[:, None], (1, 4)); g = np.zeros((100, 4), int); g[50:, 1] = 1; g[19:, 2] = 1; g[:, 3] = 255
    a = RW.q90(s, g); assert a[0] == pytest.approx(89.1) and a[1] == pytest.approx(44.1) and a[2:] == [None, None]


def test_a_change_on_line_levels_is_not_scored():
    r = np.random.default_rng(0); x = {v: r.normal(size=(3, 30, 7)) for v in "uv"}; x2 = {v: a.copy() for v, a in x.items()}
    y = {v: r.normal(size=(3, 7)) for v in "uv"}; st = np.array(["s"] * 3); thr = {"spd>q90": {"s": np.full(7, 1.)}}
    for v in "uv":
        y[v][:, 2] = np.nan; x2[v][..., 2] += 9
    a, b = (RW.near_ground(q, y, st, H, thr) for q in (x, x2)); assert all(np.array_equal(a[m], b[m]) for m in a)
    for v in "uv":
        x2[v][..., 3] += 9
    c = RW.near_ground(x2, y, st, H, thr); assert all((c[m] != a[m]).any() for m in a)
