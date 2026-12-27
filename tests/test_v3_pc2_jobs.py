"""M1 reader (v3_m1_read.py) and the queue gate (v3_pc2_gate.py)"""
import json
import sys

import numpy as np
import pytest

sys.path[:0] = ["scripts/global"]
import v3_m1_read as M
import v3_pc2_gate as G

H = M.H


def fake(n=300, m=40, frozen=False):
    r = np.random.default_rng(0); steps = r.normal(-.002, .004, (n, m + 1, 44)) * np.diff(H, prepend=0.); t = 285 + r.normal(0, 3, (n, m + 1, 1)) + steps.cumsum(-1)
    x = {v: r.normal(size=(n, m, 44)) for v in "uv"}; y = {v: r.normal(size=(n, 44)) for v in "uv"}; x["T"], y["T"] = t[:, :m].copy(), t[:, m]
    if frozen:
        x["T"][..., :5] = x["T"][..., [0]] - .0065 * (H[:5] - 10)
    return x, y


def test_reader_sees_the_frozen_steps():
    x, y = fake(); good = M.read(x, y); x, y = fake(frozen=True); bad = M.read(x, y)
    assert good["out_of_range"] < .12 and good["identical_gradient"] < .01 and .8 < good["lapse_cov90"] < .97
    assert bad["out_of_range"] > .95 and bad["identical_gradient"] > .99 and bad["lapse_cov90"] < .1


def test_missing_truth_is_left_out():
    x, y = fake(); y["T"][:100, 1] = np.nan; r = M.read(x, y); assert np.isfinite(list(r.values())).all() and r["out_of_range"] < .12


@pytest.mark.parametrize("oor,ratio,hurt,word", [(.08, 1.01, [], "PASS"), (.2, 1.01, [], "FAIL"), (.08, 1.04, [], "FAIL"), (.12, 1.01, [], "NEAR"), (.08, 1.01, ["crps T 10 m +1.2 %"], "FAIL")])
def test_m1_rule(oor, ratio, hurt, word):
    assert M.rule(oor, ratio, hurt)[0] == word


def score(tmp_path, change, guard=(), word="PASS", n=3, smoke=False):
    c = {f"crps {v} {b}": [change] * n for v in "uvT" for b in ("0-1", "1-5", "5-12", "12-18")}
    f = tmp_path / "s.json"; f.write_text(json.dumps(dict(change=c, guard_levels=list(guard), word=word, smoke=smoke, sd_cell=.234, sd_source="provisional"))); return str(f)


def test_tie_gate(tmp_path):
    assert G.tie(json.load(open(score(tmp_path, .1))), {})[0]
    assert G.tie(json.load(open(score(tmp_path, -.8))), {})[0]                      # better is no harm
    assert not G.tie(json.load(open(score(tmp_path, .5))), {})[0]                   # limit 2.638 * .234 / sqrt 3 = .356
    assert not G.tie(json.load(open(score(tmp_path, .1, ["crps u 10 m +1.3 %"]))), {})[0]
    assert not G.tie(json.load(open(score(tmp_path, .1, n=2))), {})[0]              # three seeds asked
    assert not G.tie(json.load(open(score(tmp_path, .1, smoke=True))), {})[0]


def test_measured_noise_replaces_the_provisional(tmp_path):
    s = json.load(open(score(tmp_path, .5))); assert G.tie(s, {k: .5 for k in s["change"]})[0]


@pytest.mark.parametrize("word,ok", [("CONTINUE", True), ("PASS", True), ("FUTILE", False), ("FAIL", False)])
def test_go_gate(tmp_path, word, ok):
    assert G.go(json.load(open(score(tmp_path, -.1, word=word, n=1))))[0] is ok


def test_refusal_exits_nonzero_and_leaves_no_result(tmp_path):
    """the dispatcher skips a job whose OUT.json exists, so a refusal must not write it: the next start would open the gate"""
    out = tmp_path / "g.json"
    with pytest.raises(SystemExit) as e:
        G.main(["go", "--score", score(tmp_path, .1, word="FUTILE"), "--out", str(out)])
    assert e.value.code == 1 and not out.exists()
    G.main(["go", "--score", score(tmp_path, -.1, word="CONTINUE"), "--out", str(out)]); assert json.loads(out.read_text())["word"] == "OPEN"


def test_climatology_with_missing_members():
    """station climatology members are real soundings: a missing height in some must neither drop the case nor bend the ratio"""
    x, y = fake(); full = M.read(x, y); z = {v: x[v].copy() for v in x}; z["T"][:, ::7, 4] = np.nan; z["T"][:, 1::9, 1] = np.nan; r = M.read(z, y)
    assert abs(r["lapse_cov90"] - full["lapse_cov90"]) < .05 and abs(r["out_of_range"] - full["out_of_range"]) < .05
    a, b = M.crps_low(x["T"], y["T"]), M.crps_low(z["T"], y["T"]); assert a.shape == (300, 5) and np.isfinite(b).all() and abs(b.mean() / a.mean() - 1) < .02
    from v3_s2_score import crps_levels
    np.testing.assert_allclose(a, crps_levels(x, y)[:, 2, :5], rtol=1e-10)


def test_ratio_uses_the_same_cells():
    a, c = np.array([[1., 9.], [1., 9.]]), np.array([[1., np.nan], [1., np.nan]]); assert M.ratio(a, c) == 1


def test_three_seed_noise_is_pooled():
    """an sd from three seeds has two degrees of freedom: one lucky cell (.02) must not fail a tie, nor pass an arm"""
    from v3_s2_score import pooled_floor
    sd = {f"crps {v} {b}": .3 for v in "uvT" for b in ("0-1", "1-5", "5-12", "12-18")}; sd["crps v 5-12"] = .02; sd["VS cross"] = .06; f = pooled_floor(sd)
    assert .28 < f["crps v 5-12"] < .3 and f["crps u 0-1"] == .3 and f["VS cross"] == .06
    s = dict(change={k: [.1] * 3 for k in sd if k != "VS cross"}, guard_levels=[], word="PASS"); assert G.tie(s, sd)[0]
    s["change"]["crps v 5-12"] = [.6] * 3; assert not G.tie(s, sd)[0]
