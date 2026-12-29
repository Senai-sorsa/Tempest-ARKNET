"""the raw-first screen scorer (v3_screen_score.py) and the le2018 table helpers (v3_mr16_tables.py)"""
import json
import re
import sys

import numpy as np
import pandas as pd
import pytest

sys.path[:0] = ["scripts/global"]
import v3_mr16_tables as MT
import v3_screen_score as S


def test_direction_crps_wraps_and_ranks():
    r = np.random.default_rng(0); a = np.radians(r.normal(0, 10, (20, 40, 3))); yu, yv = np.zeros((20, 3)), np.full((20, 3), 5.)      # wind along 0 / 360
    good = S.direction_crps(5 * np.sin(a), 5 * np.cos(a), yu, yv); bad = S.direction_crps(5 * np.sin(a + 1.5), 5 * np.cos(a + 1.5), yu, yv)
    assert (good < 10).all() and (bad > 50).all()
    assert np.isnan(S.direction_crps(np.sin(a), np.cos(a), yu, yv / 5)).all()               # calm balloon: no direction


def test_folds_keep_stations_whole():
    st = np.repeat([f"s{i}" for i in range(12)], 3); f = S.folds(st); assert all(len(set(f[st == q])) == 1 for q in set(st)) and len(set(f)) > 1


def toy(bias):
    r = np.random.default_rng(1); n = 240; mu = r.normal(size=(n, 1, 4)) * 3; y = (mu + r.normal(size=(n, 1, 4)))[:, 0]
    x = np.sort(mu + bias + r.normal(size=(n, 30, 4)), 1); q = np.sort(r.normal(size=(n, 30, 4)) * 3.2, 1)
    return {v: x for v in "uvT"}, {v: q for v in "uvT"}, {v: y for v in "uvT"}


def test_blend_weight_is_small_for_a_good_model_and_not_fitted_on_its_own_fold():
    f = np.arange(240) % 4; band = {"all": np.arange(4)}
    good, bad = (S.blend_arm(*toy(b), f, band)[1]["u all"] for b in (0, 8)); assert good <= .05 and bad > .5
    x, q, y = toy(0); a = S.blend_arm(x, q, y, f, band)[0]["u"]; y2 = {v: k.copy() for v, k in y.items()}
    for v in y2:
        y2[v][f == 0] += 50
    b = S.blend_arm(x, q, y2, f, band)[0]["u"]; assert np.array_equal(a[f == 0], b[f == 0]) and not np.array_equal(a[f == 1], b[f == 1])


def test_tropic_link_reads_members_and_leaves_the_rest_of_the_globe_out():
    r = np.random.default_rng(0); H = np.array([5000., 9000., 12500., 17000., 20000.]); lat = np.repeat([5., 50.], 60); st = np.arange(120) % 12 + 100 * (lat > 30)

    def net(c):
        a = r.normal(size=(120, 80, 1)); b = c * a + np.sqrt(1 - c * c) * r.normal(size=(120, 80, 1)); return {"T": np.concatenate([a, a, b, b, 9 * a], 2) + r.normal(size=(120, 1, 1)) * 50}
    base, arm = (S.tropic_link(net(c), lat, H) for c in (.1, -.3)); assert not base[60:].any()
    k = S.link_change([base], [arm], st); assert abs(k["base"] - .1) < .04 and abs(k["arm"] + .3) < .04 and k["hi"] < 0 and k["cases"] == 60 and k["stations"] == 12
    k = S.link_change([base, arm], [base, arm], st); assert k["change"] == k["lo"] == k["hi"] == 0


def queue():
    return [j.get("job", j) for j in map(json.loads, open("scripts/queue/queue.jsonl", encoding="utf-8"))]


def test_every_queued_target_is_known():
    import re
    import shlex
    links = {"v0-1 T0-1": {"25-55": dict(m=.1, o=.3)}}; k = dict(links=links, pressure={"p18/p1": dict(error_over_spread=1.5)}); v = dict(u=1., v=1., T=1.); bands = ["0-1 km", "1-5 km", "5-12 km", "12-18 km"]
    R = dict(rel=lambda n: (-1., -2., 0.), cells15=[], bands=bands, within=False, cards=[k, k], tlink=lambda: dict(base=0., arm=-.2, change=-.2, lo=-.3, hi=-.1, cases=9, stations=3), share=lambda: (v, v), spread=lambda: [v, v], cover=lambda: [v, v]); n = 0
    for j in queue():
        if "v3_screen_score.py" in j["cmd"]:
            w = shlex.split(j["cmd"].split("v3_screen_score.py", 1)[1]); t = w[w.index("--target") + 1]; got, _ = S.clauses(t, R); assert len(got) == len([q for q in t.split(";") if q.strip()]), t; n += 1
    assert n == 163
    with pytest.raises(SystemExit):
        S.clauses("something new -3 %", R)


def test_queued_trainings_stop_at_2018():
    import os
    import re
    n = 0
    for j in queue():
        if "configs/rebuild/" in j["cmd"] and "--config" in j["cmd"]:
            if "fit_splice_gain.py" in j["cmd"]:  # a gain table, no training
                assert "--max-year 2018" in j["cmd"] and "le2018" in j["artifact"], j["cmd"]
                continue
            if "v3_dircount_read.py" in j["cmd"]:  # a reader, no training
                assert "le2018" in re.search(r"--data (\S+)", j["cmd"])[1], j["cmd"]
                continue
            c = j["cmd"]; f = re.search(r"--config (\S+)", c)[1]; n += 1
            pair = "configs/rebuild/er01_" in f    # 0x101 / 0x107: trained on 2001-2018, judged on 1995-2000
            assert os.path.exists(f) and f"--min-year {2001 if pair else 1991} --max-year 2018" in c, c
            text = c + "\n" + "\n".join(q for q in open(f, encoding="utf-8").read().splitlines() if not q.lstrip().startswith("#"))
            assert not re.search(r"(?:le|to|max_year\s*=\s*)(?:2019|202\d)", text), f
            assert all("le2018" in p or pair and "2001_2018" in p for p in re.findall(r"data/train/\S+?\.npz", text)), f
    assert n == 158


def test_leaf_mean_and_stem():
    assert S.leaf_mean([dict(a=1, b=dict(c="x")), dict(a=3, b=dict(c="x"))]) == dict(a=2, b=dict(c="x"))
    assert S.stem(["b5_a_s100", "b5_a_s200", "b5_a_s300"]) == "b5_a_s100-300" and S.stem(["b5_a_s100"]) == "b5_a_s100"


def test_station_pick_and_swap(monkeypatch):
    r = np.random.default_rng(0); st = pd.DataFrame(dict(station=[f"s{i:03d}" for i in range(80)], lat=r.uniform(-80, 80, 80), lon=0.)); a = MT.pick(st); assert len(a) == len(set(a)) == MT.N_STATIONS and a == MT.pick(st.sample(frac=1, random_state=1))
    import tempest.geo.tropo_clim as TC
    monkeypatch.setattr(TC, "lookup", lambda tab, la, lo, m: np.full(len(la), 11000., np.float32)); monkeypatch.setattr(TC, "month_of", lambda s, n: np.ones(len(s), int))
    d = dict(cond_names=np.array(["lat", "ztrop_clim", "lon"]), cond=np.ones((5, 3), np.float32), x=np.arange(3)); new, old = MT.swap_column(d, None)
    assert (new["cond"][:, 1] == 11000).all() and (new["cond"][:, [0, 2]] == 1).all() and (old == 1).all() and (d["cond"] == 1).all() and new["x"] is d["x"]
    with pytest.raises(ValueError):
        MT.swap_column(dict(cond_names=np.array(["lat"]), cond=np.ones((5, 1))), None)


def test_post_steps_are_refused_and_no_queued_net_is():
    """raw first: a bench that carries a post step in its name is refused; none of the queued nets is"""
    names = {n for j in queue() if "v3_screen_score" in j["cmd"] for n in re.findall(r"b5_\w+", j["cmd"])}; assert len(names) > 50 and not [n for n in names if S.POST_TAG.search(n)]
    for n in ("b5_x_lqm70s50", "b5_x_sshigh_uv", "b5_x_a16", "b5_lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap"):
        assert S.POST_TAG.search(n), n
    benches = [j["cmd"] for j in queue() if "rebuild_bench.py model" in j["cmd"]]; assert benches and all(" --raw " in x for x in benches)
