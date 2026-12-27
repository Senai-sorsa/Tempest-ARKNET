"""mr.05 / mr.17: a lost profile layout or an unseeded draw is an error, never a silent change."""
import numpy as np
import pytest

from tempest.generator import train as T
from tempest.profiles.to_heights import HEIGHTS, PROFILE

FULL = [f"{v}_{'d' if i else ''}{int(h)}" for v in PROFILE for i, h in enumerate(HEIGHTS)] + ["t2m", "sp", "rh2m"]


def test_profile_only_names_exist():
    assert not [k for k in T.PROFILE_ONLY if k not in T.DEFAULTS]


def test_known_layout_passes():
    assert len(FULL) == T.N_PROF + 3
    T.check_profile_layout({**T.DEFAULTS, "ri_weight": 1.0}, FULL, len(FULL), T.N_PROF)


@pytest.mark.parametrize("names", [FULL[:-4] + FULL[-3:], ["u_10", "v_10", "t2m"]])
def test_wrong_grid_raises(names):
    with pytest.raises(ValueError, match="silently switch off"):
        T.check_profile_layout(dict(T.DEFAULTS), names, len(names), 0)


@pytest.mark.parametrize("key", T.PROFILE_ONLY)
def test_profile_option_without_layout_raises(key):
    with pytest.raises(ValueError, match=key):
        T.check_profile_layout({**T.DEFAULTS, key: 2.0}, [], 179, 0)


def test_toy_targets_with_options_off_pass():
    T.check_profile_layout(dict(T.DEFAULTS), ["t2m", "sp"], 2, 0)
    T.check_profile_layout(dict(T.DEFAULTS), [], 4, 0)


def test_train_raises_before_any_step():
    rng = np.random.default_rng(0)
    c, y = rng.normal(size=(60, 3)), rng.normal(size=(60, 4))
    yr = np.repeat([2018, 2019, 2020], 20)
    with pytest.raises(ValueError, match="ri_weight"):
        T.train(c, y, yr, {"ri_weight": 1.0, "steps": 1, "val_years": 1}, device="cpu", log=lambda *a: None)


@pytest.mark.parametrize("kw", [dict(lat=40.0, t="2021-07-01", seed=None), dict(seed=3), dict(lat=40.0, seed=3)])
def test_reorder_shrink_needs_place_time_seed(monkeypatch, kw):
    from tempest_arknet import api
    monkeypatch.setattr(api, "GLOBAL_REORDER_SHRINK", True)
    monkeypatch.setitem(api._REORDER_BANKS, api.GLOBAL_REORDER_BANK, {})
    with pytest.raises(ValueError, match="integer seed"):
        api._global_reorder(np.zeros((2, 179)), **kw)


def _site(lat, lon):
    from tempest_arknet import LaunchSite
    return LaunchSite("x", lat, lon, 300.0)


@pytest.fixture(scope="module")
def bundle():
    import os
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    if not (root / "models/global/bundle_v3/generator_int8.onnx").exists():
        pytest.skip("no global bundle")
    cwd = os.getcwd()
    os.chdir(root)
    yield root
    os.chdir(cwd)


@pytest.mark.parametrize("when,lat,lon", [("1975-06-01 18:00", -20.0, 30.0), ("1979-12-15 18:00", 31.95, -102.2)])
def test_dates_before_the_index_record_give_a_clear_error(bundle, when, lat, lon):
    import tempest_arknet as ta
    with pytest.raises(ValueError, match="before the .* record"):
        ta.monte_carlo(_site(lat, lon), when, n=5, seed=1, tz="UTC", obs=False)


def test_first_months_of_the_record_work(bundle):
    import tempest_arknet as ta
    m = ta.monte_carlo(_site(-20.0, 30.0), "1980-02-15 18:00", n=5, seed=1, tz="UTC", obs=False)
    assert "global-climate-outside-regional-area" in m.info["quality"]


def test_mode_ai_is_the_climate_generator_everywhere(bundle):
    import tempest_arknet as ta
    a = ta.monte_carlo(_site(-20.0, 30.0), "2020-06-01 18:00", n=5, seed=1, tz="UTC", obs=False, mode="ai")
    b = ta.monte_carlo(_site(-20.0, 30.0), "2020-06-01 18:00", n=5, seed=1, tz="UTC", obs=False)
    assert a.info["quality"] == b.info["quality"] and a.runs.equals(b.runs)
    with pytest.raises(ValueError, match="outside the trained area"):        # another forced mode still never falls back
        ta.monte_carlo(_site(-20.0, 30.0), "2020-06-01 18:00", n=5, seed=1, tz="UTC", obs=False, mode="past")


def test_corridor_at_refuses_points_outside(bundle):
    from tempest_arknet.corridor import Corridor
    c = Corridor([28.5, 28.7], [-80.6, -80.4], [0.0, 12000.0], [0.0, 60.0], "2023-05-01 14:00", tz="UTC", n=9, seed=1)
    assert np.isfinite(c.at(28.6, -80.5, 12000.0)).all() and np.isfinite(c.at(28.6, 279.5, 0.0)).all()
    for bad, msg in [((28.6, -80.5, 12600.0), "outside the corridor grid"), ((28.6, -80.5, -600.0), "outside the corridor grid"),
                     ((28.6, -80.5, float("nan")), "finite"), ((95.0, -80.5, 100.0), "finite"), ((35.0, -80.5, 100.0), "km from the nearest")]:
        with pytest.raises(ValueError, match=msg):
            c.at(*bad)
