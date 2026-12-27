"""s1.217 near-ground wind daily cycle (opt-in table): flag off = bit for bit, apply moves speed only, load refuses bad tables."""
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

from tempest.output import near_ground_cycle as ngc

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "global"))


def _tab(tmp_path, off=None, name="t.npz"):
    if off is None:
        off = np.zeros((4, 4, 8, 8))
        off[2, 2] = np.linspace(-1, 1, 8)[:, None] * ngc.fade(ngc.Z)[None, :]
    p = str(tmp_path / name)
    np.savez(p, off=off, z=ngc.Z, belts=ngc.BELTS, tested=np.array([0, 0, 1, 0], bool), meta=json.dumps({"fit_last": 2018}))
    return p


def test_helpers():
    assert ngc.belt(-30) == 0 and ngc.belt(0) == 1 and ngc.belt(52.2) == 2 and ngc.belt(60) == 3 and ngc.belt(90) == 3
    assert [ngc.month_group(m) for m in (12, 1, 2, 3, 6, 9, 11)] == [0, 0, 0, 1, 2, 3, 3]
    assert ngc.solar_hour(pd.Timestamp(2019, 7, 1, 12), 15.0) == pytest.approx(13.0)
    assert ngc.solar_hour(pd.Timestamp(2019, 7, 1, 1), -30.0) == pytest.approx(23.0)
    f = ngc.fade(ngc.Z)
    assert np.all(f[:3] == 1) and np.all(np.diff(f) <= 0) and ngc.fade(1000.0) == 0


def test_load_rejects(tmp_path):
    with pytest.raises(ValueError):
        ngc.load(_tab(tmp_path, np.zeros((4, 4, 8, 7)), "a.npz"))
    bad = np.zeros((4, 4, 8, 8)); bad[0, 0, 0, 0] = np.nan
    with pytest.raises(ValueError):
        ngc.load(_tab(tmp_path, bad, "b.npz"))
    assert ngc.load(_tab(tmp_path))["meta"]["fit_last"] == 2018


def test_offsets_interpolate(tmp_path):
    tab = ngc.load(_tab(tmp_path, name="c.npz"))
    o = tab["off"][2, 2]
    lon = 0.0
    assert np.allclose(ngc.offsets(tab, 50, lon, pd.Timestamp(2019, 7, 1, 3)), o[1])
    assert np.allclose(ngc.offsets(tab, 50, lon, pd.Timestamp(2019, 7, 1, 4, 30)), .5 * (o[1] + o[2]))
    assert np.allclose(ngc.offsets(tab, 50, lon, pd.Timestamp(2019, 7, 1, 22, 30)), .5 * (o[7] + o[0]))   # wraps
    assert not ngc.offsets(tab, 0, lon, pd.Timestamp(2019, 7, 1, 3)).any()                                  # other belt


def test_apply_speed_only(tmp_path):
    tab = ngc.load(_tab(tmp_path, name="d.npz"))
    rng = np.random.default_rng(1)
    x = rng.normal(0, 3, (50, 179)).astype(np.float32)
    when = pd.Timestamp(2019, 7, 1, 21)
    y = ngc.apply(x, tab, 50, 0.0, when)
    off = ngc.offsets(tab, 50, 0.0, when)
    k = np.arange(8)
    s, s2 = np.hypot(x[:, k], x[:, 44 + k]), np.hypot(y[:, k], y[:, 44 + k])
    assert np.allclose(s2, np.maximum(s + off, 0), atol=1e-4)
    pos = s2 > 1e-3
    ang = np.angle(x[:, k] + 1j * x[:, 44 + k]); ang2 = np.angle(y[:, k] + 1j * y[:, 44 + k])
    assert np.allclose(np.exp(1j * ang[pos]), np.exp(1j * ang2[pos]), atol=1e-4)
    rest = np.ones(179, bool); rest[k] = False; rest[44 + k] = False
    assert np.array_equal(x[:, rest], y[:, rest])
    assert ngc.apply(x, tab, 0, 0.0, when) is x


def test_flag_off_bit_for_bit_and_raw_patch_restored(tmp_path):
    from tempest.output import global_atmosphere as gam
    assert gam.NEAR_GROUND_CYCLE is None
    try:
        ga = gam.GlobalAtmosphere()
    except Exception as e:  # pragma: no cover
        pytest.skip(f"model not available: {e}")
    when = pd.Timestamp(2019, 7, 15, 18)
    a, _ = ga.sample(52.2, 14.1, when, 20, 3)
    b, _ = ga.sample(52.2, 14.1, when, 20, 3)
    assert np.array_equal(a, b)
    p = _tab(tmp_path, name="e.npz")
    gam.NEAR_GROUND_CYCLE = p
    try:
        c, _ = ga.sample(52.2, 14.1, when, 20, 3)
    finally:
        gam.NEAR_GROUND_CYCLE = None
    assert np.allclose(c, ngc.apply(a, ngc.load(p), 52.2, 14.1, when), atol=1e-5)
    import v3_s1217_fit_cycle as fc
    keep = gam.blend_block
    with pytest.raises(ZeroDivisionError):
        class Boom:
            def sample(self, *a, **k):
                raise ZeroDivisionError
        fc.model_speeds(Boom(), 52.2, 14.1, [2019], raw=True)
    assert gam.blend_block is keep
