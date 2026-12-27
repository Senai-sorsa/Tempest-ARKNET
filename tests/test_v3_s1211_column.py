"""s1.211 / mr.24: the 0-80 km recipe is off unless it is asked for, goes back cleanly, and a missing table is an error."""
import json

import numpy as np
import pytest

from tempest.output import strat_columns as SC
from tempest_arknet import api

NAMES = ("COLUMN_RECIPE", "STRAT_COLUMNS", "STRAT_COLUMNS_LIKE", "HYDRO_COLUMN_M", "DEFAULT_TOP_M", "UPPER_WIND_JOINT", "UPPER_WIND_JOINT_FORM", "UPPER_WIND_TIDE_V",
         "STRAT_TAILS", "GLOBAL_REORDER", "GLOBAL_REORDER_SHRINK")


def table(path, n=3000, **kept):
    r = np.random.default_rng(1); s = r.normal(size=(n, 3, 5)); z = np.repeat(s.mean(2), 14, 1) + .3 * r.normal(size=(n, 42)); lat = r.uniform(-80, 80, n)
    np.savez(path, lat=lat, doy=r.uniform(1, 365, n), state=s, z=SC.normal(z, lat), recipe=json.dumps(dict(kept={"s1185": False, "s1214": False, **kept})))
    return str(path)


def now():
    return {k: getattr(api, k) for k in NAMES}


@pytest.fixture(autouse=True)
def back():
    yield
    api.set_column_recipe(None)


def test_off_by_default():
    assert api.COLUMN_RECIPE is None and api.STRAT_COLUMNS is None and api.STRAT_COLUMNS_LIKE is True


def test_missing_table_is_an_error_and_changes_nothing(tmp_path):
    was = now()
    with pytest.raises(FileNotFoundError, match="is missing"):
        api.set_column_recipe(str(tmp_path / "no.npz"))
    assert now() == was


def test_unknown_part_and_bad_table_are_errors(tmp_path):
    was = now()
    with pytest.raises(ValueError, match="unknown recipe part"):
        api.set_column_recipe(None, without=("s9",))
    np.savez(tmp_path / "bad.npz", lat=np.zeros(3))
    with pytest.raises(ValueError, match="missing"):
        api.set_column_recipe(str(tmp_path / "bad.npz"))
    assert now() == was


def test_on_then_off_gives_the_old_settings_back(tmp_path):
    was, t = now(), table(tmp_path / "t.npz")
    try:
        new = api.set_column_recipe(t)
    except FileNotFoundError as e:
        pytest.skip(f"upper files not on this machine: {e}"[:120])
    assert now() != was and new["DEFAULT_TOP_M"] == 80_000. and api.STRAT_COLUMNS == t
    api.set_column_recipe(t, without=("likeness",)); assert api.STRAT_COLUMNS_LIKE is False      # twice in a row: the first settings are still the ones kept
    api.set_column_recipe(None); assert now() == was


def test_normal_keeps_ranks_per_belt():
    r = np.random.default_rng(2); lat = r.uniform(-80, 80, 900); z = r.exponential(size=(900, 42)); q = SC.normal(z, lat); g = np.digitize(np.abs(lat), SC.BELTS)
    for b in range(3):
        k = g == b; assert (np.argsort(q[k, 5]) == np.argsort(z[k, 5])).all() and abs(q[k].mean()) < 1e-3 and abs(q[k].std() - 1) < .02


def test_pick_is_repeatable_and_follows_the_state(tmp_path):
    b = SC.load(table(tmp_path / "t.npz")); r = np.random.default_rng(3); s = r.normal(size=(400, 3, 5)) * 1.5
    i, j = SC.pick(b, 40., 100., s, 7), SC.pick(b, 40., 100., s, 7); assert (i == j).all() and set(i) <= set(SC.pool(b, 40., 100.))
    c = lambda k: np.corrcoef(b["state"][k].mean(2).ravel(), s.mean(2).ravel())[0, 1]
    assert c(i) > .5 and abs(c(SC.pick(b, 40., 100., s, 7, like=False))) < .15


def test_recipe_switches_foreign_opt_ins_off_and_brings_them_back(tmp_path, monkeypatch):
    foreign = ("STRAT_LINKS", "UPPER_WIND_SPREAD", "UPPER_WIND_WAVES", "UPPER_T_CURVE", "UPPER_T_SHAPE", "STRAT_TAILS")
    for k in foreign:
        monkeypatch.setattr(api, k, "own-" + k)
    t = table(tmp_path / "t.npz")
    try:
        api.set_column_recipe(t, without=("s1185",))
    except FileNotFoundError as e:
        pytest.skip(f"upper files not on this machine: {e}"[:120])
    assert all(getattr(api, k) is None for k in foreign)
    api.set_column_recipe(None); assert all(getattr(api, k) == "own-" + k for k in foreign)
