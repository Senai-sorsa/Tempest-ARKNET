"""Guards for the Gemini blueprint (docs/plans/GEMINI_BLUEPRINT_REVIEW.md) section-A fixes; defaults keep past behaviour."""
import numpy as np
import pytest


def test_mixing_q_low_pressure_finite_positive():           # A-2, both thermo copies
    from tempest.profiles import thermo
    from tempest_weather import _core
    for f in (thermo.mixing_q, _core.mixing_q):
        q = f(np.array([300.0, 290.0]), np.array([100.0, 100.0]), np.array([1000.0, 2000.0]))  # es(300 K) > p
        assert np.all(np.isfinite(q)) and np.all(q > 0)
        assert np.isclose(f(np.array([280.0]), np.array([50.0]), np.array([90000.0]))[0],
                          thermo.EPS * 0.5 * thermo.es_liquid(280.0) / (90000.0 - (1 - thermo.EPS) * 0.5 * thermo.es_liquid(280.0)))


def test_q_to_rh_mixed_round_trip():                         # A-1: mixed RH then liquid_rh gives the liquid RH back
    from tempest.geo.global_store import q_to_rh
    from tempest.profiles.to_heights import liquid_rh
    t = np.array([290.0, 260.0, 230.0]); p = np.array([900.0, 500.0, 250.0]); q = np.array([5e-3, 5e-4, 2e-5])
    liq = q_to_rh(q, t, p)
    assert np.allclose(liquid_rh(t, q_to_rh(q, t, p, mixed=True)), liq)
    assert np.allclose(q_to_rh(q[:1], t[:1], p[:1], mixed=True), liq[:1], rtol=1e-6)   # warm: mix = liquid


def test_mc_energy_fewer_members():                          # A-19
    from tempest.scoring.mc import energy
    rng = np.random.default_rng(0)
    out = energy(rng.normal(size=(4, 10, 6)), rng.normal(size=(4, 6)), np.ones(6))
    assert out.shape == (4,) and np.all(np.isfinite(out))


def test_twcrps_array_thresholds():                          # A-18
    from tempest.scoring.score import twcrps_ensemble
    rng = np.random.default_rng(0)
    x, y = rng.normal(size=(5, 20, 3)), rng.normal(size=(5, 3))
    t = np.array([-1.0, 0.0, 1.0])
    per = np.stack([twcrps_ensemble(x[..., j:j + 1], y[:, j:j + 1], t[j])[:, 0] for j in range(3)], 1)
    assert np.allclose(twcrps_ensemble(x, y, t), per)
    assert np.allclose(twcrps_ensemble(x, y, np.broadcast_to(t, (5, 3))), per)


def test_fair_pit_uniform():                                 # A-16
    from tempest.scoring.metrics_ext import pit_values
    rng = np.random.default_rng(1)
    x, y = rng.normal(size=(40000, 9, 1)), rng.normal(size=(40000, 1))
    pf = pit_values(x, y, fair=True)
    assert abs(pf.mean() - 0.5) < 0.01 and pf.min() >= 0 and pf.max() <= 1
    assert abs((pf < 0.1).mean() - 0.1) < 0.01               # k/m (default) puts ~10 % + mass at 0 in the first bin of 10
    assert np.array_equal(pit_values(x[:50], y[:50]), pit_values(x[:50], y[:50], fair=False))


def test_fair_variogram_unbiased_for_spread():               # A-17: the fair VS no longer prefers an under-dispersed ensemble
    torch = pytest.importorskip("torch")
    from tempest.generator.s25_losses import variogram_score
    g = torch.Generator().manual_seed(0)
    B, m, n_h = 4000, 4, 3
    y = torch.randn(B, n_h, generator=g)
    score = lambda sd, fair: float(variogram_score(sd * torch.randn(B, m, n_h, generator=g), y, 1, n_h, 0.5, fair))
    assert score(1.0, True) < score(0.8, True)               # true spread wins with the fair score


def test_variable_gamma_speed_of_sound():                    # REBUILD T13
    from tempest_weather import _core
    assert abs(_core.gamma_moist(np.array(200.0), 0.0) - 1.4015) < 5e-4          # cold dry air
    assert abs(_core.gamma_moist(np.array(300.0), 0.0) - 1.3998) < 5e-4
    assert _core.gamma_moist(np.array(300.0), 0.02) < _core.gamma_moist(np.array(300.0), 0.0)   # vapour lowers gamma
    z = np.array([10.0, 1000.0, 5000.0])
    th = _core.thermo_column(z, np.array([300.0, 293.0, 265.0]), np.array([80.0, 60.0, 30.0]), np.array(100000.0))
    assert np.allclose(th["a_vg"], th["a"], rtol=2e-3) and np.all(th["a_vg"][:2] < th["a"][:2]) and th["a_vg"][2] > th["a"][2]   # within 0.2 %; warm humid slower, cold dry (gamma > 1.4) faster
    assert abs(float(np.sqrt(1.4 * _core.RD * 288.15)) - 340.3) < 0.1                       # the fixed-gamma a is unchanged


def test_modeF_refuses_clim_fitted_on_later_years():          # blueprint item 12
    from tempest.forecast import modeF_global as mf
    mf._clim_years_ok(None)
    mf._clim_years_ok({"last": np.array(2020)})
    for bad in ({"last": np.array(2023)}, {}):
        with pytest.raises(ValueError):
            mf._clim_years_ok(bad)


def test_residual_corr_constant_column_keeps_unit_diagonal():    # blueprint item 28
    from tempest.forecast import modeF_global_eval as E
    rng = np.random.default_rng(0)
    z = rng.normal(size=(2000, E.D)); z[:, 3] = 0.0
    with np.errstate(all="ignore"):
        C = E.residual_corr(z, rng.integers(0, 11, 2000))
    assert np.allclose(np.diagonal(C, axis1=1, axis2=2), 1.0, atol=1e-5) and np.allclose(C[:, 3, :3], 0.0)


def test_baro_altitude_isa_layers_above_32km():               # blueprint item 6
    from tempest_weather.flight import avionics as A
    p = np.array([110.91, 66.939, 3.9564, 0.3734])            # ISA 1976 at 47, 51, 71, 84.852 km
    assert np.allclose(A.baro_altitude_msl(p), [47000, 51000, 71000, 84852], atol=2.0)
    lo = np.array([101325.0, 22632.06, 5474.89, 900.0])        # below 32 km: unchanged formulas
    assert np.allclose(A.baro_altitude_msl(lo), [0, 11000, 20000, 31750], atol=300) and A.baro_altitude_msl(np.array([868.1]))[0] < 32000


def test_gaussian_baseline_constant_column_stays_finite():    # sweep: item-28 pattern in score.gaussian_samples
    from tempest.scoring.score import gaussian_samples
    x = np.random.default_rng(0).normal(size=(300, 179)) + 10; x[:, 170] = 0.0
    with np.errstate(all="ignore"):
        o = gaussian_samples(x, 2, 3, np.random.default_rng(1))
    assert np.all(np.isfinite(o))


    set_speed_of_sound = pytest.importorskip("tempest_arknet").set_speed_of_sound   # the review branch ships without the tempest_arknet package
    from tempest_weather import _core
    from tempest_arknet import set_speed_of_sound
    args = (np.array([10.0, 1000.0, 5000.0]), np.array([300.0, 293.0, 265.0]), np.array([80.0, 60.0, 30.0]), np.array(100000.0))
    assert _core.SOS_VARIABLE is False
    th = _core.thermo_column(*args)
    assert np.allclose(th["a"], np.sqrt(_core.GAMMA * _core.RD * th["tv"]))
    try:
        set_speed_of_sound("variable")
        assert np.allclose(_core.thermo_column(*args)["a"], th["a_vg"])
    finally:
        set_speed_of_sound("fixed")
    assert np.array_equal(_core.thermo_column(*args)["a"], th["a"])
    with pytest.raises(ValueError):
        set_speed_of_sound("fast")


def test_train_refuses_profile_targets_on_other_grid():      # blueprint item 31: no silent n_prof = 0
    pytest.importorskip("torch")
    from tempest.generator import train as T
    from tempest.generator.build_dataset import target_names
    names = target_names()[:-4] + target_names()[-3:]          # one profile level short, like an 80 km grid mismatch
    rng = np.random.default_rng(0)
    with pytest.raises(ValueError, match="item 31"):
        T.train(rng.normal(size=(64, 2)).astype("f4"), rng.normal(size=(64, len(names))).astype("f4"),
                np.repeat(np.arange(2000, 2008), 8), dict(T.DEFAULTS, steps=1), out=None, device="cpu", log=lambda *_: None,
                meta=dict(cond_names=["a", "b"], target_names=names))


def test_site_shift_sp_column_mean_t():                       # blueprint item 8 (opt-in sp_t="column")
    from tempest.output import site_shift as ss
    nh = len(ss.H)
    row = np.zeros((1, 4 * nh + 3))
    row[0, 2 * nh:3 * nh] = 270.0 + np.interp(ss.H, [0, 500, 20000], [0, 10, -90])   # 10 K inversion over the lowest 500 m
    row[0, 3 * nh:4 * nh] = 50.0
    row[0, -3:] = [270.0, 90000.0, 50.0]
    std, col = ss.reindex(row.copy(), 500.0), ss.reindex(row.copy(), 500.0, sp_t="column")
    assert np.array_equal(ss.reindex(row.copy(), 500.0, sp_t="std"), std)              # default = past path
    t_site = col[0, -3]
    exact = 90000.0 * np.exp(-9.80665 * 500 / (287.05 * (270.0 + t_site) / 2))
    assert abs(col[0, -2] - exact) < 1.0 and abs(std[0, -2] - exact) > 50.0             # std is off by ~1 hPa under the inversion
    with pytest.raises(ValueError):
        ss.reindex(row.copy(), 500.0, sp_t="x")
