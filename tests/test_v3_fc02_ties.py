"""V3 fc.02 + fc.06: ties of u, v, T inside a forecast column (GlobalForecast.set_ties) and the fit of the table."""
import importlib
import sys
from pathlib import Path

import numpy as np
import pytest

from tempest.forecast import modeF_global as mf
from tempest.output import global_forecast as gfm
from tests.test_global_forecast import bundle  # noqa: F401  (fixture)
from tests.test_modeF_global import NEEDS_STATICS
from tests.test_v3_fc01_places import NOW, WHEN, fetch, gf  # noqa: F401  (fixture)

NH, NT = gfm.NH, gfm.NT
V = slice(NH, 2 * NH)


def corr(rng, k=NT, r=8):
    a = rng.standard_normal((k, r))
    return gfm.nearest_corr(a @ a.T + np.eye(k))


@pytest.fixture
def table(gf):  # noqa: F811
    rng = np.random.default_rng(1)
    lag = np.abs(np.subtract.outer(np.arange(NH), np.arange(NH)))
    return dict(ties=np.stack([[corr(rng) for _ in range(4)] for _ in range(3)]), noise=corr(rng), size=np.tile(.12 * np.exp(-lag / 6), (3, 4, 1, 1)),
                bundle_sha256=gf.sha256, years="2016-2020")


def test_zone_mirror_and_noise_ties(table):
    rng = np.random.default_rng(2)
    served = corr(rng, mf.D)
    assert [gfm.tie_zone(x) for x in (0, -23, 24, -24)] == [0, 0, 1, 2]
    n, s = (gfm.column_ties(table, served, 1, la, "A", True) for la in (45.0, -45.0))
    assert np.allclose(n[V, V], s[V, V]) and np.allclose(n[V, 2 * NH:], -s[V, 2 * NH:]) and np.allclose(n[:NH, 2 * NH:], s[:NH, 2 * NH:])
    assert np.array_equal(gfm.column_ties(table, served, 1, 5.0, None, True), served[:NT, :NT])                      # tropics: never mirrored
    assert np.allclose(gfm.column_ties(table, served, 1, 45.0, "B", False, np.zeros(NT)), served[:NT, :NT])
    assert np.allclose(gfm.column_ties(table, served, 1, 45.0, "B", False, np.ones(NT)), table["noise"])
    for la in (45.0, -45.0, 5.0):
        for rough in (None, "A", "B"):
            for m in (False, True):
                c = gfm.column_ties(table, served, 0, la, rough, m, np.full(NT, .4))
                assert np.allclose(np.diag(c), 1) and np.allclose(c, c.T) and np.linalg.eigvalsh(c).min() > 0


@NEEDS_STATICS
def test_off_is_bit_for_bit_and_only_wind_and_temperature_move(gf, table):  # noqa: F811
    kw = dict(n=64, seed=4, now=NOW, fetch=fetch)
    ref, info = gf.sample(48.0, 8.0, WHEN, **kw)
    gf.rep_sd = np.full(mf.D, .1)
    ref2 = gf.sample(48.0, 8.0, WHEN, **kw)[0]
    seen = []
    for opt in (dict(rough="A"), dict(rough="B"), dict(mirror=True), dict(patches=True), dict(rough="A", mirror=True, patches=True)):
        x, i = gf.set_ties(table, **opt).sample(48.0, 8.0, WHEN, **kw)
        assert np.array_equal(x[:, NT:mf.D], ref2[:, NT:mf.D]) and not np.array_equal(x[:, :NT], ref2[:, :NT])
        assert any(q.startswith("modeF-ties-") and "2016-2020" in q for q in i["quality"]) and np.isfinite(x).all()
        seen.append(x)
    assert all(not np.array_equal(seen[a], seen[b]) for a in range(5) for b in range(a))
    assert np.array_equal(gf.set_ties().sample(48.0, 8.0, WHEN, **kw)[0], ref2)
    gf.rep_sd = None
    y, j = gf.sample(48.0, 8.0, WHEN, **kw)
    assert np.array_equal(y, ref) and j["quality"] == info["quality"]


@pytest.mark.parametrize("patches", [False, True])
def test_noise_has_the_ties_and_the_spread_of_the_table(gf, table, patches):  # noqa: F811
    gf.set_ties(table, rough="A", patches=patches)
    rng, n = np.random.default_rng(0), 40000
    e = rng.standard_normal((n, mf.D))
    z = gf._column_noise(e[:, :NT], rng.standard_normal((n, NH)), 2, 48.0, np.ones(mf.D))
    C = gfm.column_ties(table, gf.C[2], 1, 48.0, "A")
    assert np.abs(z.std(0) - 1).max() < .05 and np.abs(np.corrcoef(z.T) - C).max() < .06
    kurt = (z[:, :2 * NH] ** 4).mean() / (z[:, :2 * NH] ** 2).mean() ** 2
    assert (kurt > 3.1) == patches
    rh, L = e @ gf.chol[2][NT:].T, np.linalg.cholesky(C + 1e-6 * np.eye(NT))                    # RH stays closer to T and wind than without the rotation
    want = gf.C[2][NT:, :NT]
    if not patches:
        assert np.abs(rh.T @ z / n - want).mean() < np.abs(rh.T @ (e[:, :NT] @ L.T) / n - want).mean()


@NEEDS_STATICS
def test_several_places_with_patches(gf, table):  # noqa: F811
    kw = dict(n=16, seed=4, now=NOW, fetch=fetch)
    gf.set_ties(table, rough="A", mirror=True, patches=True)
    x = gf.sample_places([48.0, 50.0], [8.0, 12.0], WHEN, **kw)[0]
    assert np.array_equal(x[0], gf.sample(48.0, 8.0, WHEN, **kw)[0]) and not np.array_equal(x[0], x[1])


def test_bad_tables_are_refused(gf, table, tmp_path):  # noqa: F811
    for bad in (dict(table, bundle_sha256="x"), dict(table, noise=np.eye(3)), None):
        with pytest.raises(ValueError):
            gf.set_ties(bad, rough="A")
    with pytest.raises(ValueError):
        gf.set_ties(table, rough="C")
    gf.rep_sd = None
    with pytest.raises(ValueError):
        gf.set_ties(table, rough="B")
    np.savez(tmp_path / "t.npz", **table)
    assert gf.set_ties(str(tmp_path / "t.npz"), rough="A").ties["name"] == "fc02A-fit2016-2020"
    assert gf.set_ties().ties is None


def test_fit_finds_ties_with_gaps_and_the_size_law(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "scripts" / "global"))
    J = importlib.import_module("v3_fc02_rough_judge")
    rng, n = np.random.default_rng(3), 30000
    C = corr(rng)
    lag = np.abs(np.subtract.outer(np.arange(NH), np.arange(NH)))
    K = .1 * np.exp(-lag / 8)
    s = np.exp(rng.standard_normal((n, NH)) @ np.linalg.cholesky(K).T - np.diag(K))
    e = rng.standard_normal((n, NT)); e[:, :NH] *= s; e[:, V] *= s
    z = e @ np.linalg.cholesky(C).T
    size, used = J.size_law(z, C)
    assert used == n and abs(size[20, 20] - .1) < .03 and abs(size[20, 28] - .1 * np.exp(-1)) < .03
    z[rng.random(z.shape) < .1] = np.nan
    assert np.abs(J.pair_corr(z) - C).max() < .08
    x = np.zeros((2, NT)); x[1, :NH] = 5e-3 * J.H                                               # 5 m/s per km in u
    y = J.outputs(x, np.ones(NT, bool))
    assert np.allclose(y["shear 0-18"], [0, 5]) and np.isclose(y["strongest wind 0-12"][1], .06 * 1000 * 1) and np.isclose(y["mean T 0-2"][1], 0)
    f = np.ones(NT, bool); f[:30] = False
    assert "shear 0-12" not in J.outputs(x, f)
    sys.modules.pop("v3_fc02_rough_judge", None)


@NEEDS_STATICS
def test_from_a_lead_day_on(gf, table):  # noqa: F811
    kw = dict(n=16, seed=4, now=NOW, fetch=fetch)
    ref, i0 = gf.sample(48.0, 8.0, WHEN, **kw)
    places = gf.sample_places([48.0, 50.0], [8.0, 12.0], WHEN, **kw)[0]
    day = round(i0["lead_h"] / 24)
    opt = dict(rough="A", mirror=True, patches=True)
    on = gf.set_ties(table, **opt).sample(48.0, 8.0, WHEN, **kw)[0]
    x, i = gf.set_ties(table, day_from=day, **opt).sample(48.0, 8.0, WHEN, **kw)
    assert np.array_equal(x, on) and not np.array_equal(x, ref) and any(q.startswith("modeF-ties-") for q in i["quality"])
    gf.set_ties(table, day_from=day + 1, **opt)
    x, i = gf.sample(48.0, 8.0, WHEN, **kw)
    assert np.array_equal(x, ref) and i["quality"] == i0["quality"]
    assert np.array_equal(gf.sample_places([48.0, 50.0], [8.0, 12.0], WHEN, **kw)[0], places)


@NEEDS_STATICS
def test_public_default(gf, table, tmp_path, monkeypatch):  # noqa: F811
    """D-34: the public loader turns the ties on from day 4 when the table lies beside the bundle; else the smooth members and a warning."""
    from tempest_arknet import api
    b = str(tmp_path / "b")
    monkeypatch.setattr(gfm, "GlobalForecast", lambda path: gf.set_ties())
    monkeypatch.setattr(api, "FORECAST_BUNDLE", b)
    api._load_forecast.cache_clear()
    try:
        with pytest.warns(UserWarning, match="missing"):
            assert api._global_forecast(b).ties is None
        np.savez(b + "_ties.npz", **table)
        api._load_forecast.cache_clear()
        t = api._global_forecast(b).ties
        assert (t["rough"], t["mirror"], t["patches"], t["day_from"]) == ("A", True, True, 4)
        monkeypatch.setattr(api, "FORECAST_ROUGH", False)
        assert api._global_forecast(b).ties is None
        monkeypatch.setattr(api, "FORECAST_ROUGH", True)
        np.savez(b + "_ties.npz", **{**table, "bundle_sha256": "other"})
        api._load_forecast.cache_clear()
        with pytest.warns(UserWarning, match="another bundle"):
            assert api._global_forecast(b).ties is None
    finally:
        api._load_forecast.cache_clear()
