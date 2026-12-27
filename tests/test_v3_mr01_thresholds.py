"""mr.01: frozen 2019-21 tail thresholds and the two shadow verdicts."""
import json, os, sys
import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_exp as RE
import v3_verdicts as VV
from tempest.scoring import tail_thresholds as TT

nH = len(RE.H)


def toy(n=40, M=12, seed=0):
    g = np.random.default_rng(seed)
    y = {v: g.normal(size=(n, nH)) * 5 + (280 if v == "T" else 0) for v in RE.V}
    x = {v: g.normal(size=(n, M, nH)) * 5 + (280 if v == "T" else 0) for v in RE.V}
    return x, y, np.repeat(["S1", "S2"], n // 2), np.ones(n, bool)


def test_file_loads_and_covers_the_dev_stations():
    t = TT.load()
    assert t["version"] == TT.VERSION and t["sha256"].startswith("6fcee80fabd7bbcb")
    assert t["years"] == [2019, 2020, 2021] and set(t["thresholds"]) == {c[0] for c in TT.CELLS}
    assert all(len(s) == 44 and all(len(v) == nH for v in s.values()) for s in t["thresholds"].values())


def test_an_edited_file_is_refused(tmp_path):
    d = json.load(open(TT.PATH, encoding="utf-8")); k = next(iter(d["thresholds"]["T>q90"])); d["thresholds"]["T>q90"][k][0] += .1
    p = tmp_path / "t.json"; p.write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(ValueError, match="sha256"):
        TT.load(p)


def test_no_threshold_with_too_few_balloons():
    _, y, st, _ = toy(); y["T"][:5, 3] = np.nan                    # S1 keeps 15 of 20 at height 3
    q = TT.quantiles(y["u"], y["v"], y["T"], st, RE.H)
    assert np.isnan(q["T>q90"]["S1"][3]) and np.isfinite(q["T>q90"]["S2"]).all() and np.isfinite(q["spd>q90"]["S1"]).all()


def test_thresholds_of_the_scored_balloons_give_the_old_scores():
    x, y, st, sel = toy()
    old = RE.tails(x, y, sel, st); new = RE.tails(x, y, sel, st, thr=TT.quantiles(y["u"], y["v"], y["T"], st, RE.H))
    assert old.keys() == new.keys() and all(np.allclose(old[k], new[k], rtol=1e-12, equal_nan=True) for k in old)


def test_other_thresholds_change_the_scores_and_a_missing_station_is_left_out():
    x, y, st, sel = toy(); t = TT.quantiles(y["u"], y["v"], y["T"], st, RE.H); old = RE.tails(x, y, sel, st)
    for c in t.values():
        c["S1"] = c["S1"] + 1; c.pop("S2")
    new = RE.tails(x, y, sel, st, thr=t); s2 = st == "S2"
    assert all(np.isnan(new[k][s2]).all() and not np.allclose(new[k][~s2], old[k][~s2]) for k in new)


def pairs(*effects):
    """one (base, arm) pair per seed; effect = relative change of the metric, small noise over 12 stations"""
    g = np.random.default_rng(1); st = np.repeat(np.arange(12).astype(str), 10); out = []
    for e in effects:
        b = {m: 1 + .01 * g.normal(size=120) for m in ("crps u", "vario u")}
        out.append((b, {m: b[m] * (1 + e[m]) + .001 * g.normal(size=120) for m in b}))
    return out, st


@pytest.mark.parametrize("effects, veto, mean", [
    ([(-.0, -.03)] * 3, "PASS", "PASS"),
    ([(.03, -.03), (-.03, -.03), (-.03, -.03)], "FAIL", "PASS"),      # one bad seed: the veto fails it, the mean does not
    ([(.02, -.03), (.02, -.03), (-.06, -.03)], "FAIL", "FAIL"),       # worse in most seeds fails the mean too, although the average is better
    ([(-.0, .0)] * 3, "TIE", "TIE")])
def test_veto_and_mean(effects, veto, mean):
    p, st = pairs(*[{"crps u": a, "vario u": b} for a, b in effects])
    if veto == "TIE":
        p = [(b, dict(b)) for b, _ in p]
    r = VV.dual(p, st, ("crps", "tw"), ["vario u"])
    assert (r["veto"][0], r["mean"][0]) == (veto, mean)


def test_one_pair_gives_the_same_verdict_twice():
    p, st = pairs({"crps u": .03, "vario u": -.03}); r = VV.dual(p, st, ("crps", "tw"), ["vario u"])
    assert r["veto"][0] == r["mean"][0] == "FAIL"
