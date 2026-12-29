"""V3 fc.04: rolling 180-day tropical T shift (+ fixed balloon offset) unit, leak, and fc.10 interaction tests."""
from datetime import datetime, timedelta
import numpy as np
import pytest

from tempest.forecast import modeF_global as mf
from tempest.output import global_forecast as gfm
from tempest.profiles.to_heights import PROFILE
from tests.test_global_forecast import bundle  # noqa: F401
from tests.test_v3_fc01_places import NOW, WHEN, fetch, gf  # noqa: F401

NH, NT = gfm.NH, gfm.NT
T_SLICE = slice(PROFILE.index("T") * NH, (PROFILE.index("T") + 1) * NH)
U_SLICE = slice(0, NH)
V_SLICE = slice(NH, 2 * NH)
RH_SLICE = slice(3 * NH, 4 * NH)


def make_fc04_table(gf_obj, start_dt, shift_val=1.25, offset_val=0.35):
    """Build a synthetic fc.04 table with daily rows from start-220d up to start+2d."""
    start_h = int(np.datetime64(start_dt, "h").astype("int64"))
    vh = np.arange(start_h - 220 * 24, start_h + 48, 24, dtype=np.int64)
    err_t = np.full((len(vh), 10, NH), shift_val, dtype=np.float32)
    offset = np.full((10, NH), offset_val, dtype=np.float32)
    return dict(
        valid_h=vh,
        err_t=err_t,
        offset=offset,
        bundle_sha256=np.asarray(gf_obj.sha256),
        fit_years=np.asarray("2016-2020"),
        min_samples=np.asarray(5),
    )


def _patch_statics(monkeypatch):
    import tempest.geo.statics as st
    monkeypatch.setattr(st, "statics", lambda lat, lon: {"oro_m": np.zeros(len(lat), float)})
    fc0 = np.zeros(mf.D, dtype=np.float32)
    fc0[T_SLICE] = np.linspace(298.0, 205.0, NH, dtype=np.float32)
    fc0[RH_SLICE] = 60.0
    monkeypatch.setattr(gfm, "profile_from_doc", lambda doc, i, lat, lon, oro, r_mixed=False: (fc0.copy(), 299.0, 101325.0, 65.0))


def _fetch_for_lead(lead_days):
    def _f(lat, lon, day, elevation):
        doc = fetch(lat, lon, day, elevation)
        t_valid = datetime.fromisoformat(WHEN)
        start_dt = t_valid - timedelta(days=lead_days)
        doc = dict(doc, tempest_run_start=int((start_dt - datetime(1970, 1, 1)).total_seconds()))
        return doc
    return _f


def test_fc04_off_is_bit_for_bit_and_tropics_T_only(gf, monkeypatch, tmp_path):
    monkeypatch.setattr(gfm, 'CACHE', tmp_path / 'cache')  # noqa: F811
    _patch_statics(monkeypatch)
    f5 = _fetch_for_lead(5)
    start_dt = datetime.fromisoformat(WHEN) - timedelta(days=5)
    tab = make_fc04_table(gf, start_dt, shift_val=1.25, offset_val=0.35)
    kw = dict(n=32, seed=7, now=NOW, fetch=f5)

    ref_trop, info_ref = gf.sample(10.0, 20.0, WHEN, **kw)
    ref_mid, _ = gf.sample(45.0, 20.0, WHEN, **kw)

    gf.set_tropical_t_shift(tab, day_from=4)
    # 1) Non-tropical zone (|lat| >= 23.5) must be bit-for-bit identical
    arm_mid, info_mid = gf.sample(45.0, 20.0, WHEN, **kw)
    assert np.array_equal(arm_mid, ref_mid)
    assert not any("fc04" in q for q in info_mid["quality"])

    # 2) Tropics: u, v, RH identical to the last bit; T shifted by -(1.25 + 0.35) = -1.60 K
    arm_trop, info_trop = gf.sample(10.0, 20.0, WHEN, **kw)
    assert np.array_equal(arm_trop[:, U_SLICE], ref_trop[:, U_SLICE])
    assert np.array_equal(arm_trop[:, V_SLICE], ref_trop[:, V_SLICE])
    assert np.array_equal(arm_trop[:, RH_SLICE], ref_trop[:, RH_SLICE])
    assert np.allclose(arm_trop[:, T_SLICE] - ref_trop[:, T_SLICE], -1.60, atol=1e-4)
    assert any("modeF-fc04-tropical-t" in q for q in info_trop["quality"])

    # 3) Lead day < day_from (e.g. day 2) must be bit-for-bit identical even in tropics
    f2 = _fetch_for_lead(2)
    ref_d2 = gf.set_tropical_t_shift(None).sample(11.0, 20.0, WHEN, n=32, seed=7, now=NOW, fetch=f2)[0]
    arm_d2 = gf.set_tropical_t_shift(tab, day_from=4).sample(11.0, 20.0, WHEN, n=32, seed=7, now=NOW, fetch=f2)[0]
    assert np.array_equal(arm_d2, ref_d2)

    # 4) Turning off returns bit-for-bit identical output and quality flags
    off_trop, info_off = gf.set_tropical_t_shift(None).sample(10.0, 20.0, WHEN, **kw)
    assert np.array_equal(off_trop, ref_trop) and info_off["quality"] == info_ref["quality"]


def test_fc04_leak_invariant_younger_than_5_days(gf, monkeypatch):  # noqa: F811
    """Changing any truth row younger than 5 days (120 h) before run start MUST NOT change output by 1 bit."""
    _patch_statics(monkeypatch)
    f5 = _fetch_for_lead(5)
    start_dt = datetime.fromisoformat(WHEN) - timedelta(days=5)
    start_h = int(np.datetime64(start_dt, "h").astype("int64"))
    cutoff_h = start_h - 5 * 24

    tab1 = make_fc04_table(gf, start_dt, shift_val=1.0, offset_val=0.2)
    tab2 = {k: np.array(v, copy=True) for k, v in tab1.items()}
    # Corrupt EVERY row strictly younger than 5 days before run start (including cutoff_h + 1 h!)
    young = tab2["valid_h"] > cutoff_h
    assert young.any()
    tab2["err_t"][young] = 999.0

    kw = dict(n=24, seed=11, now=NOW, fetch=f5)
    x1 = gf.set_tropical_t_shift(tab1, day_from=4).sample(5.0, 10.0, WHEN, **kw)[0]
    x2 = gf.set_tropical_t_shift(tab2, day_from=4).sample(5.0, 10.0, WHEN, **kw)[0]
    assert np.array_equal(x1, x2)


def test_fc04_refuses_missing_wrong_bundle_or_stale_table(gf, tmp_path):  # noqa: F811
    with pytest.raises(FileNotFoundError):
        gf.set_tropical_t_shift(tmp_path / "does_not_exist.npz")
    start_dt = datetime.fromisoformat(WHEN) - timedelta(days=5)
    bad = make_fc04_table(gf, start_dt)
    bad["bundle_sha256"] = np.asarray("0" * 64)
    with pytest.raises(ValueError, match="bundle_sha256"):
        gf.set_tropical_t_shift(bad)

    # Stale table: newest row is 45 days before cutoff (> 30 day limit)
    stale = make_fc04_table(gf, start_dt)
    stale["valid_h"] = stale["valid_h"] - 60 * 24
    with pytest.raises(LookupError, match="too old"):
        gfm.tropical_t_shift(stale, start_dt, 5, lat=5.0, max_table_age_days=30)


def test_fc04_composes_orthogonally_with_fc10_ties(gf, monkeypatch):  # noqa: F811
    """fc.04 shifts mean T only; fc.02 (A) and fc.10 (A+mirror+patches) alter zero-mean noise only."""
    _patch_statics(monkeypatch)
    f5 = _fetch_for_lead(5)
    start_dt = datetime.fromisoformat(WHEN) - timedelta(days=5)
    tab = make_fc04_table(gf, start_dt, shift_val=1.5, offset_val=0.5)
    rng = np.random.default_rng(1)
    lag = np.abs(np.subtract.outer(np.arange(NH), np.arange(NH)))
    a = rng.standard_normal((NT, 8))
    c = gfm.nearest_corr(a @ a.T + np.eye(NT))
    ties = dict(ties=np.tile(c, (3, 4, 1, 1)), noise=c, size=np.tile(0.12 * np.exp(-lag / 6), (3, 4, 1, 1)),
                bundle_sha256=gf.sha256, years="2016-2020")
    kw = dict(n=32, seed=9, now=NOW, fetch=f5)

    gf.set_ties(ties, rough="A", mirror=True, patches=True, day_from=4)
    x_fc10 = gf.set_tropical_t_shift(None).sample(8.0, 15.0, WHEN, **kw)[0]
    x_both = gf.set_tropical_t_shift(tab, day_from=4).sample(8.0, 15.0, WHEN, **kw)[0]
    assert np.array_equal(x_both[:, U_SLICE], x_fc10[:, U_SLICE])
    assert np.array_equal(x_both[:, V_SLICE], x_fc10[:, V_SLICE])
    assert np.array_equal(x_both[:, RH_SLICE], x_fc10[:, RH_SLICE])
    assert np.allclose(x_both[:, T_SLICE] - x_fc10[:, T_SLICE], -2.0, atol=1e-4)
