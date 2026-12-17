"""V3 0r8: opt-in ERA5 BL-depth climatology table (gram_output.BL_CLIM_TABLE) and the heat-flux anomaly
(gram_output(bl_heat_j_m2=)). Default (table None) unchanged; synthetic table, no data needed."""
import numpy as np
import pandas as pd
import pytest

from tempest_arknet import gram_output as go


@pytest.fixture
def table(tmp_path):
    blh = np.full((2, 12, 24), 400.0, np.float32); blh[0, 6, 15] = 1200.0           # point 0, July, 15 UTC
    h = np.zeros((2, 12, 24), np.float32); h[0, 6, 12:16] = 100.0                    # clim: 4 h x 100 W/m2 by 15 UTC
    p = tmp_path / "clim.npz"
    np.savez(p, idx=np.array([3, 4]), lat=np.array([0.0, 40.0]), lon=np.array([-30.0, 10.0]), blh_med=blh, h_up_mean=h,
             fit=np.array([2012, 2021]))
    go._CLIM_CACHE.clear()
    yield str(p)
    go._CLIM_CACHE.clear()


def test_defaults_off():
    assert go.BL_CLIM_TABLE is None and go.BL_HEATFLUX_W == 0.3 and go.BL_S_MIN == 36e3


def test_clim_depth_lookup(table):
    t = pd.Timestamp("2022-07-03 14:40", tz="UTC")                                     # nearest hour 15 UTC
    h, km = go.bl_clim_depth(0.5, -30.0, t, table=table)
    assert h == 1200.0 and 50 < km < 60
    assert go.bl_clim_depth(39.0, 11.0, t, table=table)[0] == 400.0                    # nearest is point 1
    s_clim = 4 * 100.0 * 3600
    assert go.bl_clim_depth(0.5, -30.0, t, 4 * s_clim, table=table, w=1.0)[0] == pytest.approx(2400.0)
    assert go.bl_clim_depth(0.5, -30.0, t, 4 * s_clim, table=table, w=0.3)[0] == pytest.approx(1200.0 * 4 ** 0.15)
    assert go.bl_clim_depth(0.5, -30.0, t, 1000.0, table=table)[0] == 1200.0          # below S_MIN: no anomaly
    with pytest.raises(ValueError):
        go.bl_clim_depth(0.0, 0.0, t)                                                   # no table set


def test_gram_output_uses_table(table, monkeypatch):
    from tests.test_gram_output import _mc
    mc = _mc(lat=0.0, lon=-30.0)
    base = go.gram_output(mc)
    with pytest.raises(ValueError):
        go.gram_output(mc, bl_heat_j_m2=1e6)                                           # needs the table
    monkeypatch.setattr(go, "BL_CLIM_TABLE", table)
    g = go.gram_output(mc)
    want = go.bl_clim_depth(0.0, -30.0, mc.time_utc)[0]
    assert g.BoundaryLayerDepth_m.iloc[0] == max(want, go.BL_H_MIN_M)
    assert any(f.startswith("bl-depth-era5-fit-clim-table") for f in g.attrs["flags"])
    assert go.gram_output(mc, zi=777.0).BoundaryLayerDepth_m.iloc[0] == 777.0          # zi= still wins
    cols = [c for c in base.columns if c not in ("BoundaryLayerDepth_m", "MetersAboveSurface_m", "SigmaW_ms", "SigmaRatio")]
    assert g[cols].equals(base[cols])                                                  # only the BL depth family moves
    monkeypatch.setattr(go, "BL_CLIM_TABLE", None)
    assert go.gram_output(mc).equals(base)                                             # off again: bit-for-bit
