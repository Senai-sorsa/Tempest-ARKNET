"""fit-year tail thresholds (tail_thresholds --period) and the S2 / J2 scorer (v3_s2_score.py)"""
import sys

import numpy as np
import pytest

sys.path[:0] = ["scripts/global"]
import v3_s2_score as S
from tempest.scoring import tail_thresholds as TT

H = S.H


# ---------- thresholds ----------
def test_default_thresholds_file_still_loads_and_names_its_period():
    d = TT.load(); assert d["version"] == TT.VERSION and "sd" not in d


def test_fit_period_reads_only_fit_years():
    t = np.array(["2017-06-01", "2018-12-31", "2019-01-01", "2021-12-31", "2022-01-01"], "M8[ns]")
    assert TT.in_period(t, "fit2018").tolist() == [True, True, False, False, False]
    assert TT.in_period(t, "fit2021").tolist() == [True, True, True, True, False]
    with pytest.raises(KeyError):
        TT.in_period(t, "fit2023")


def test_fit_file_has_own_name_and_a_hash_that_covers_the_sd(tmp_path):
    import json
    r = np.random.default_rng(0); x = {v: r.normal(size=(50, 3)) for v in "uvT"}; st = np.repeat("A", 50)
    d = TT.pack(TT.quantiles(x["u"], x["v"], x["T"], st, [10, 50, 100]), [10, 50, 100], version="v", years=[1991, 2018], sd={v: [1., 2., 3.] for v in "uvT"})
    f = tmp_path / "t.json"; f.write_text(json.dumps(d)); assert TT.load(f)["years"] == [1991, 2018]
    d["sd"]["u"][0] = 9.; f.write_text(json.dumps(d))
    with pytest.raises(ValueError):
        TT.load(f)
    assert len({TT.PATH, TT.period_path("fit2018"), TT.period_path("fit2021")}) == 3


# ---------- rules ----------
def test_s2_rule_futility_and_pass():
    assert S.s2([.1], .234)[0] == "FUTILE" and S.s2([0.], .234)[0] == "FUTILE" and S.s2([-.1], .234)[0] == "CONTINUE"
    assert S.s2([-.3, -.3, -.3], .234)[0] == "PASS"             # limit -2 * .234 / sqrt 3 = -.270
    assert S.s2([-.26, -.26, -.26], .234)[0] == "FAIL"
    assert S.s2([-.9, .1, -.4], .234)[0] == "PASS"               # one worse seed after the first is no veto
    assert S.s2([-.9, -.9], .234)[0] == "CONTINUE"
    assert S.s2([-.9, -.9], .234, structure=True, estar=1.2)[0] == "PASS"      # n = 2 only for a structure primary with e* >= 5 sd
    assert S.s2([-.9, -.9], .234, structure=True, estar=1.0)[0] == "CONTINUE"


def test_seeds_needed():
    assert S.seeds_needed(.234, .5) == 3 and S.seeds_needed(.45, .5) == 6 and S.seeds_needed(.1, .6, structure=True) == 2 and S.seeds_needed(.1, .6) == 3


def test_j2_reads_the_seed_mean_without_a_seed_veto():
    assert S.j2([-.6, .1, -.5], .264)[0] == "PASS"               # mean -.333, limit -.251
    assert S.j2([-.2, -.2, -.2], .264)[0] == "FAIL"


def test_guard_reads_every_level():
    d = np.zeros((3, 3, 44)); d[:, 2, 7] = 1.2; assert S.guard(d) == [f"crps T {int(H[7])} m +1.20 %"]
    d[:, 2, 7] = .9; assert S.guard(d) == []


# ---------- scores ----------
def test_fair_scores_do_not_depend_on_the_member_count():
    r = np.random.default_rng(0); n, D = 400, 6; y = r.normal(size=(n, D)); a, b = r.normal(size=(n, 8, D)), r.normal(size=(n, 64, D))
    p, q = np.array([0, 1, 2]), np.array([3, 4, 5])
    for f in (S.energy, lambda x, t: S.variogram(x, t, p, q)):
        u, w = f(a, y), f(b, y); se = np.std(u - w) / np.sqrt(n); assert abs((u - w).mean()) < 3.5 * se


def test_variogram_sees_a_lost_link():
    r = np.random.default_rng(1); n = 500; e = lambda m: (lambda z: np.stack([z, z + .2 * r.normal(size=z.shape)], -1))(r.normal(size=(n, m)))
    y = e(1)[:, 0]; good, lost = e(50), r.normal(size=(n, 50, 2)); p, q = np.array([0]), np.array([1])
    assert S.variogram(good, y, p, q).mean() < S.variogram(lost, y, p, q).mean()


def test_complete_columns_only():
    y = {v: np.zeros((3, 44)) for v in "uvT"}; y["T"][1, 5] = np.nan; assert S.complete(y).tolist() == [True, False, True]


# ---------- structure ----------
def toy(n=200, m=50, seed=0):
    r = np.random.default_rng(seed); T0 = 288 - 6.5e-3 * H
    f = lambda shape: {"u": r.normal(size=shape + (44,)), "v": r.normal(size=shape + (44,)), "T": T0 + r.normal(size=shape + (1,)) + 0 * H}
    return f((n, m)), f((n,)), np.where(np.arange(n) % 2, 45., -45.)


def test_structure_cells_on_known_answers():
    x, y, lat = toy(); s = S.structure(x, y, lat)
    assert abs(s["N2<0 11-18 km"]["arm"]) < 1e-12 and s["N2<0 11-18 km"]["balloon"] == 0
    assert s["T link 3-9 / 13-17 km"]["arm"] > .99 and s["T link 3-9 / 13-17 km"]["balloon"] > .99
    assert abs(s["SSR u 13-18 km"]["arm"] - 1) < .1 and s["SSR u 13-18 km"]["balloon"] == 1
    x["T"][..., H >= 15000] -= 40.                                 # one superadiabatic step
    assert s["N2<0 11-18 km"]["arm"] < S.structure(x, y, lat)["N2<0 11-18 km"]["arm"]


def test_step_out_of_range_share():
    x, y, lat = toy(); assert S.structure(x, y, lat)["T step 10-50 m out of range"]["arm"] <= .1
    y["T"][:, int(np.flatnonzero(H == 50)[0])] += 5.
    assert S.structure(x, y, lat)["T step 10-50 m out of range"]["arm"] == 1.


def test_lapse_mode_of_the_poleward_link_uses_the_hemisphere():
    x, y, lat = toy(); low = H <= 1000; a = (x["T"][..., low] - x["T"][..., low].mean(1, keepdims=True)).mean(-1, keepdims=True)
    x["v"] = np.sign(lat)[:, None, None] * a + 0 * x["v"]; assert S.structure(x, y, lat)["v* - T link 0-1 km"]["arm"] > .99


def test_structure_change_is_distance_to_the_balloon():
    assert S.toward(base=.8, arm=.95, balloon=1.) == pytest.approx(-.15) and S.toward(.98, 1.1, 1.) == pytest.approx(.08)


def test_split_half_reports_the_member_noise():
    r = np.random.default_rng(2); x = {v: r.normal(size=(60, 200, 44)) for v in "uvT"}; y = {v: r.normal(size=(60, 44)) for v in "uvT"}
    h = S.halves(x); assert [q["u"].shape[1] for q in h] == [100, 100] and not np.allclose(h[0]["u"].mean(), h[1]["u"].mean())
    c = [S.crps_levels(q, y) for q in h]; assert c[0].shape == (60, 3, 44) and abs(c[0].mean() / c[1].mean() - 1) < .02
