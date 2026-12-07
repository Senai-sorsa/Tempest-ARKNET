"""Regression tests for the direct fixes from the 2026-12-04 forensic-audit verification (REBUILD_LOCAL_EXPERIMENTS.md)."""
import os
from datetime import datetime, timezone

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_s1_005_target_on_top_level_of_full_column():
    from tempest.profiles.to_heights import interp_columns
    h = np.array([[10.0, 100.0, 500.0]])
    x = np.array([[1.0, 2.0, 3.0]])
    out = interp_columns(h, x, [10.0, 300.0, 500.0, 600.0])
    assert np.allclose(out[0, :3], [1.0, 2.5, 3.0]) and np.isnan(out[0, 3])


def test_s1_012_gust_nll_finite_far_from_data():
    from tempest.gust.model import _nll
    X = np.ones((5, 1))
    v = _nll(np.array([1e4, 0.0]), X, np.zeros(5), 1.0)            # z = -1e4: exp(-z) overflowed before
    assert np.isfinite(v)
    p = np.array([0.0, 2.0, 0.0, 0.0])                             # the l2 penalty still applies to the non-intercept terms
    X2 = np.ones((5, 2))
    assert _nll(p, X2, np.zeros(5), 1.0) - _nll(p, X2, np.zeros(5), 0.0) == pytest.approx(4.0)


def test_s3_008_cell_keys_base100_guard():
    from tempest.calibrate.shuffle import cell_keys
    cell_keys(np.arange(10) * 144, 1, n_lon=29)
    with pytest.raises(ValueError):
        cell_keys(np.arange(10) * 144, 1, n_lon=200)


def test_s3_017_declination_at_pole():
    from tempest_weather_v2.weather_calc import declination_deg
    assert np.isfinite(declination_deg(90.0, 0.0)) and np.isfinite(declination_deg(-90.0, 0.0))


def test_s3_006_as_utc():
    from tempest_weather_v2.timeutil import as_utc
    ref = datetime(2024, 5, 1, 12, tzinfo=timezone.utc)
    assert as_utc("2024-05-01T12:00:00Z") == ref
    assert as_utc(datetime(2024, 5, 1, 12)) == ref                 # naive = UTC, not host-local
    assert as_utc(datetime(2024, 5, 1, 14, tzinfo=timezone.utc).astimezone()) == datetime(2024, 5, 1, 14, tzinfo=timezone.utc)


def test_s3_019_capital_exponent():
    from tempest_weather_v2 import names
    assert names._UNIT_RE.match("1.5E3 m").group(1) == "1.5E3"


def test_s5_001_cumulative_terrain_head_decays_profile_offset():
    import torch
    from tempest.generator.model import Generator
    nh, P = 5, 2
    h = [0.0, 500.0, 1000.0, 4000.0, 9000.0] * P + [0.0]
    ts = np.linspace(0.5, 2.0, nh * P)
    torch.manual_seed(0)
    old = Generator(3, nh * P + 1, noise_dim=4, width=16, depth=1, terrain_head=dict(cols=[0], height=h))
    new = Generator(3, nh * P + 1, noise_dim=4, width=16, depth=1, terrain_head=dict(cols=[0], height=h, cum=dict(n_prof=nh * P, nh=nh, ts=ts.tolist())))
    for g in (old, new):
        torch.nn.init.ones_(g.th_net[-1].bias)
    x = torch.ones(2, 1)
    w = np.exp(-np.array(h) / 1000.0)
    assert np.allclose(old._terrain(x).detach().numpy(), w * old.th_net(x).detach().numpy(), atol=1e-6)   # default unchanged
    e = new.th_net(x).detach().numpy()
    raw = new._terrain(x).detach().numpy()[:, :nh * P] * ts
    prof = raw.reshape(2, P, nh).cumsum(-1)
    want = (e[:, :nh * P] * ts).reshape(2, P, nh).cumsum(-1) * w[:nh * P].reshape(P, nh)
    assert np.allclose(prof, want, atol=1e-5) and abs(prof[..., -1]).max() < 1e-2 * abs(prof[..., 0]).max() + 1e-3


def test_s2_006_bank_metres_interpolation():
    from tempest.calibrate.balloon_cov import bank
    from tempest.profiles.to_heights import HEIGHTS
    h = np.asarray(HEIGHTS, float)
    n, nh = 3, len(h)
    obs = np.zeros((n, 4, nh)) + h / 1000.0
    k = int(np.flatnonzero(h > 3000)[0])
    obs[:, :3, k] = np.nan                                       # one gap in u, v, T
    pr = dict(obs=obs, era=np.zeros((n, 4, nh)), time=np.array(["2020-06-01T00"] * n, "datetime64[h]"), point=np.zeros(n, int))
    pts = dict(lat=np.array([40.0]))
    a, b = bank(pr, pts), bank(pr, pts, metres=True)
    assert np.allclose(b["depart"][:, :3, k], h[k] / 1000.0, atol=1e-5)   # linear in metres is exact
    assert np.array_equal(np.delete(a["depart"], k, 2), np.delete(b["depart"], k, 2))


def test_s5_006_bank_fade_top():
    from tempest.calibrate.balloon_cov import bank
    from tempest.profiles.to_heights import HEIGHTS
    h = np.asarray(HEIGHTS, float)
    n, nh = 2, len(h)
    obs = np.ones((n, 4, nh))
    obs[:, :3, -3:] = np.nan                                     # sonde top 3 levels below the grid top
    pr = dict(obs=obs, era=np.zeros((n, 4, nh)), time=np.array(["2020-06-01T00"] * n, "datetime64[h]"), point=np.zeros(n, int))
    pts = dict(lat=np.array([40.0]))
    a, b = bank(pr, pts)["depart"], bank(pr, pts, fade_top=True)["depart"]
    assert np.all(a[:, :3] == 1.0)                               # default: constant above the top
    assert np.array_equal(a[:, :3, :-3], b[:, :3, :-3]) and np.array_equal(a[:, 3], b[:, 3])
    assert np.allclose(b[:, :3, -3:], 1.0 - (h[-3:] - h[-4]) / 2000.0)


def test_s2_002_stored_floor_makes_single_query_match_batch():
    from tempest.calibrate import spread
    rng = np.random.default_rng(0)
    s = rng.standard_normal((50, 40, 3)) * np.r_[1.0, 2.0, 3.0]
    s[0, :, 2] = 5.0                                            # one row with ~zero width (as RH clipped at 100)
    tab = dict(qz=np.quantile(rng.standard_normal((5000, 3)), spread.LEVELS, 0), qu=np.quantile(rng.standard_normal((5000, 3)), spread.LEVELS, 0))
    one, many = spread.apply(tab, s[:1], clip=False), spread.apply(tab, s, clip=False)[:1]
    assert not np.allclose(one, many)                           # default: per-batch floor (the reported difference)
    tab["hw_floor"] = np.full(3, 0.3)
    assert np.allclose(spread.apply(tab, s[:1], clip=False), spread.apply(tab, s, clip=False)[:1])


def test_s2_008_fair_crps_two_members():
    from tempest.forecast.modeF_global_eval import crps_ens
    x, y = np.array([[[1.0], [3.0]]]), np.array([[2.5]])
    assert crps_ens(x, y)[0, 0] == pytest.approx((1.5 + 0.5) / 2 - 2.0 / 4)          # default M^2 form unchanged
    assert crps_ens(x, y, fair=True)[0, 0] == pytest.approx((1.5 + 0.5) / 2 - 2.0 / 2)


def test_s2_003_fair_event_coverage_matches_ideal():
    from tempest.scoring import metrics_ext as M
    rng = np.random.default_rng(1)
    x, y = rng.standard_normal((60000, 30, 1)), rng.standard_normal((60000, 1))
    inside, ideal, n = M.event_conditional_coverage(x, y, rng.standard_normal((20000, 1)), tail=0.05, fair=True)
    assert n[0] > 1000 and abs(inside[0] - ideal[0]) < 0.03


def test_s2_001_chain_step_seed(monkeypatch):
    from tempest.generator import features, sample
    from tempest.output import global_atmosphere as gm
    if not os.path.isdir(os.path.join(ROOT, "models", "global", "bundle_v3")):
        pytest.skip("bundle_v3 not present")
    keep = list(features.FEATURES)                               # the bundle switches these module globals: restore them for later tests
    monkeypatch.setattr(sample, "RH_TARGET", sample.RH_TARGET)
    try:
        _chain_step_seed_check(gm, monkeypatch)
    finally:
        features.FEATURES[:] = keep


def _chain_step_seed_check(gm, monkeypatch):
    ga = gm.GlobalAtmosphere(os.path.join(ROOT, "models", "global", "bundle_v3"))
    for flag in (False, True):
        monkeypatch.setattr(gm, "CHAIN_STEP_SEED", flag)
        c = {}
        ga.sample(40.0, -100.0, "2021-07-01 00:00", 199, 0, chain=c)
        e0 = c["eps"].copy()
        _, j = ga.sample(40.0, -100.0, "2021-07-01 06:00", 199, 0, chain=c)
        rho = j["chain_rho"]
        same = np.allclose(c["eps"], (rho + np.sqrt(1 - rho * rho)) * e0, atol=1e-5)
        assert same is (not flag)                                # default: the fresh part repeats the previous draw (reported)


def test_s2_005_row_year(monkeypatch):
    from tempest.forecast import modeF
    v = np.array(["2021-12-31T12", "2022-01-03T00"], "datetime64[h]")
    assert list(modeF._row_year(v, 2021)) == [2021, 2021]
    monkeypatch.setattr(modeF, "YEAR_BY_VALID", True)
    assert list(modeF._row_year(v, 2021)) == [2021, 2022]


def test_s1_008_init_overrides_ignore_inputs_warns(tmp_path):
    import torch
    from tempest.generator.train import train
    from tempest.profiles.to_heights import HEIGHTS
    nh, rng, n = len(HEIGHTS), np.random.default_rng(1), 2000
    year = np.repeat(np.arange(2000, 2010), n // 10)
    cond = np.stack([rng.uniform(-60, 60, n), rng.normal(size=n), year], 1).astype(np.float32)
    target = rng.normal(size=(n, 4 * nh + 3)).astype(np.float32)
    meta = dict(cond_names=["lat", "x", "year"], target_names=[f"c{i}" for i in range(4 * nh + 3)])
    cfg = dict(width=16, depth=1, noise_dim=4, batch=128, steps=4, eval_every=2, val_years=2)
    torch.save(train(cond, target, year, cfg, device="cpu", log=lambda s: None, meta=meta), tmp_path / "a.pt")
    log = []
    train(cond, target, year, {**cfg, "init": str(tmp_path / "a.pt"), "ignore_inputs": ["x"]}, device="cpu", log=log.append, meta=meta)
    assert any("does not ignore ['x']" in s for s in log)
