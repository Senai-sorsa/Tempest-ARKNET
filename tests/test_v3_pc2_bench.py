"""PC2 brief 3.4 / 4 (Batch A): opt-in bench options --site-shift, --members and --drivers-drawn; the default bench is unchanged."""
import argparse
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global")]
import rebuild_bench as RB


class FakeGA:
    calls = []

    def __init__(self, bundle):
        pass

    def drivers(self, t, n, rng):
        return np.zeros((n, 4)), "observed"

    def sample(self, lat, lon, when, n, seed=0, elevation=None, site_shift=None):
        FakeGA.calls.append((n, seed, elevation, site_shift))
        from tempest.scoring.score import physical_names
        return np.tile(np.arange(n, dtype=np.float32)[:, None], (1, len(physical_names()))), {}


def bench(tmp_path, monkeypatch, **kw):
    import tempest.output.global_atmosphere as G
    cases = tmp_path / "b5_cases.csv"
    pd.DataFrame(dict(case=["a", "b"], station=["S1", "S2"], lat=[10.0, 50.0], lon=[0.0, 5.0], elev=[3.0, 900.0],
                      time_utc=["2019-01-01 00:00", "2020-07-01 12:00"])).to_csv(cases, index=False)
    monkeypatch.setattr(G, "GlobalAtmosphere", FakeGA); monkeypatch.setattr(RB, "OUT", str(tmp_path)); FakeGA.calls = []
    a = dict(tag="b5", model_out="x", bundle="", ztrop=None, pt=None, raw=False, obs=None, qmc=False, ix_fill0=False, site_elev_input=False)
    RB.cmd_model(argparse.Namespace(**{**a, **kw}))
    return np.load(tmp_path / "x.npz"), FakeGA.calls


def test_default_bench_is_unchanged(tmp_path, monkeypatch):
    z, calls = bench(tmp_path, monkeypatch)   # a caller with its own parser (rebuild_rh.py) has none of the new names
    assert z["T"].shape[1] == 100 and calls == [(199, 0, 3.0, None), (199, 1, 900.0, None)]


def test_members_and_shift(tmp_path, monkeypatch):
    z, calls = bench(tmp_path, monkeypatch, members=1000, site_shift="member_lapse")
    assert z["u"].shape[1] == 1000 and z["u"][0, 999, 0] == 999 and calls[0] == (1000, 0, 3.0, "member_lapse")


def test_daily_draw_uses_past_years_and_one_year_for_all_columns():
    look = lambda name, tt: pd.DatetimeIndex(tt).year.to_numpy() + (0.5 if name == "b" else 0.0)
    m = RB.drawn_daily(look, ["a", "b"], "2020-02-29 12:00", 6, 500, np.random.default_rng(0))
    assert m[:, 0].max() == 2018 and m[:, 0].min() == 1991        # planned 2019-08: 2019 is not a full past year
    np.testing.assert_allclose(m[:, 1] - m[:, 0], 0.5)


def test_daily_draw_skips_gaps_and_refuses_a_short_record():
    look = lambda name, tt: np.where(pd.DatetimeIndex(tt).year < 2000, np.nan, 1.0)
    assert np.isfinite(RB.drawn_daily(look, ["a"], "2020-07-01", 3, 50, np.random.default_rng(0))).all()
    with pytest.raises(ValueError):
        RB.drawn_daily(lambda n, tt: np.full(len(tt), np.nan), ["a"], "2020-07-01", 3, 50, np.random.default_rng(0))


def test_monthly_draw_never_sees_months_after_the_origin():
    idx = pd.date_range("1960-01-01", "2020-12-01", freq="MS"); g = np.random.default_rng(1)
    tab = pd.DataFrame(g.standard_normal((len(idx), 4)).cumsum(0) * 0.1, index=idx, columns=["oni", "qbo30", "qbo50", "wwv"])
    ga = argparse.Namespace(table=tab)
    a = RB.drawn_monthly(ga, "2020-07-15", 6, 40, np.random.default_rng(2))
    ga.table = tab.copy(); ga.table.loc["2020-02-01":] += 100.0
    np.testing.assert_allclose(a, RB.drawn_monthly(ga, "2020-07-15", 6, 40, np.random.default_rng(2)))
    assert a.shape == (40, 4) and a.std(0).min() > 0


def test_clim_table_must_keep_the_served_axes(tmp_path):
    from tempest.geo import clim_global
    p = os.path.join(RB.ROOT, "models", "global", "bundle_v3", "clim_2deg.npz")
    if not os.path.exists(p):
        pytest.skip("bundle not present")
    ref = clim_global.load(p)
    ga = argparse.Namespace(ctab=ref, sp0=None, oro_g=None)
    good = {**ref, "last": 2018, "mu_m0_grid": ref["mu_m0_grid"] + np.float16(.5)}
    np.savez(tmp_path / "good.npz", **good); np.savez(tmp_path / "bad.npz", **{**good, "mu_eof": -ref["mu_eof"]})
    with pytest.raises(SystemExit, match="mu_eof"):
        RB.swap_clim(ga, str(tmp_path / "bad.npz"))
    assert ga.ctab is ref
    RB.swap_clim(ga, str(tmp_path / "good.npz"))
    assert int(ga.ctab["last"]) == 2018 and ga.sp0 is not None and ga.oro_g is not None
