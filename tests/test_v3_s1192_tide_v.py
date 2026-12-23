"""s1.192: api.UPPER_WIND_TIDE_V (opt-in) daily tide on the v layer part above the 34 km knot, F1a v weight .25."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

from tempest_arknet import api
from tempest.output import upper_tide_v as utv

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "docs/ideas/upper_levels_2026-12-22/scripts_short_waves"
TABLE = ROOT / "data/kit/v3/s1192/tide_v.npz"
if not TABLE.exists():
    TABLE = REF / "tide_v.npz"
need = pytest.mark.skipif(not TABLE.exists(), reason="tide_v.npz not present")


def test_default_off():
    assert api.UPPER_WIND_TIDE_V is None and api.UPPER_WIND_TIDE_V_W == 0.25


@need
def test_part_matches_reference():
    spec = importlib.util.spec_from_file_location("tide_ref", REF / "tide_v.py")
    ref = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref)
    b = utv.load(TABLE)
    rb = {k: v for k, v in np.load(TABLE).items()}
    z = np.arange(20e3, 95e3, 250.0)
    for la, lo, d, h, zk in ((45.0, 10.0, 15.0, 3.5, None), (-60.0, -120.0, 200.3, 22.0, 35_000.0), (0.0, 179.0, 364.9, 0.0, 34_500.0)):
        assert np.array_equal(utv.part(b, la, lo, d, h, z, zk), ref.part(rb, la, lo, d, h, z, zk))


@need
def test_part_shape():
    b = utv.load(TABLE)
    z = np.arange(20e3, 95e3, 250.0)
    zk = 34_300.0
    x = utv.part(b, 40.0, 0.0, 100.0, 12.0, z, zk)
    assert np.isfinite(x).all() and np.all(x[z <= zk] == 0) and np.all(x[z >= 85e3] == 0)
    assert np.abs(x[(z > 45e3) & (z < 70e3)]).max() > 0.5            # a real tide mid-layer
    y = utv.part(b, 40.0, 0.0, 100.0, 0.0, z, zk)                      # 12 h later: about the opposite phase
    m = (z > 50e3) & (z < 70e3)
    assert np.corrcoef(x[m], y[m])[0, 1] < 0


def test_load_rejects_bad_table(tmp_path):
    p = tmp_path / "bad.npz"
    np.savez(p, A=np.zeros((11, 30, 5, 2)), z=np.arange(30.0), lat=np.arange(5.0))
    with pytest.raises(ValueError):
        utv.load(p)


@need
def test_upper_winds_tide_flag(monkeypatch):
    """flag off = old output bit for bit; on: v above the knot = old v + tide (no F1a here), u and temp unchanged, nothing at or
    below the knot; with F1a the v weight is UPPER_WIND_TIDE_V_W; missing table = unchanged plus a flag."""
    from tempest.output.strat_ext import EXT_M
    site = api.LaunchSite("t", 40.0, 15.0, 300.0)
    t = api.pd.Timestamp("2022-01-15 12:30", tz="UTC")
    k = len(EXT_M)
    strat = dict(T=np.full((3, k), 230.0), u=np.full((3, k), 5.0), v=np.zeros((3, k)), ext_m=EXT_M)
    alt = np.arange(0.0, 90e3 + 1, 1000.0) + 300.0
    cols = dict(u=np.ones((3, alt.size)), v=np.zeros((3, alt.size)), temp=np.full((3, alt.size), 250.0))
    info = dict(quality=[])
    f = lambda z: (np.full(np.size(z), 10.0), np.full(np.size(z), -2.0))
    monkeypatch.setattr(api, "_upper_wind_clim", lambda s, tt: (f, False))
    api._upper_tide_v_table.cache_clear()
    base, i0 = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, None, 5)
    monkeypatch.setattr(api, "UPPER_WIND_TIDE_V", str(TABLE))
    new, i1 = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, None, 5)
    z_k = site.elev_m + EXT_M[-1]
    hi = alt > z_k + 1e-6
    tide = utv.part(utv.load(TABLE), 40.0, 15.0, 14.0, 12.5, alt[hi], z_k)
    assert np.array_equal(new["temp"], base["temp"]) and np.array_equal(new["u"], base["u"])
    assert np.array_equal(new["v"][:, ~hi], base["v"][:, ~hi])
    assert np.allclose(new["v"][:, hi], base["v"][:, hi] + tide[None, :]) and np.abs(tide).max() > 0.5
    assert any("s1192" in q for q in i1["quality"]) and not any("s1192" in q for q in i0["quality"])
    # with F1a winds: v = layer + .25 (F1a - layer), layer holding the tide
    z34 = site.elev_m + 34_000.0
    zf = site.elev_m + np.linspace(34_000.0, 76_000.0, 21)
    W = np.full((3, 21), 7.0)
    f1a = dict(uv=(z34, zf, W, W))
    monkeypatch.setattr(api, "UPPER_WIND_TIDE_V", None)
    b2, _ = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, f1a, 5)
    monkeypatch.setattr(api, "UPPER_WIND_TIDE_V", str(TABLE))
    n2, _ = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, f1a, 5)
    assert np.array_equal(n2["u"], b2["u"]) and np.array_equal(n2["v"][:, ~hi], b2["v"][:, ~hi])
    lay = base["v"].copy()
    lay[:, hi] += tide[None, :]
    xf = api._f1a_winds(lay, alt, z34, zf, W)
    assert np.allclose(n2["v"], lay + 0.25 * (xf - lay))
    monkeypatch.setattr(api, "UPPER_WIND_TIDE_V", "missing/tide_v.npz")
    same, i2 = api._upper_winds(cols, info, site, t, alt, strat, 30_000.0, None, 5)
    assert np.array_equal(same["v"], base["v"]) and "upper-wind-tide-table-unavailable-no-tide" in i2["quality"]
