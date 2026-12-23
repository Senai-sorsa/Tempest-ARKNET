"""s1.193: api.MONTH_SLIDE_O3 (opt-in, with MONTH_SLIDE_F1A) reads F1a's ozone input as a line in month and a cosine in hour."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("pymsis")
api = pytest.importorskip("tempest_arknet.api")
from tempest.output import month_slide as ms   # noqa: E402
from tempest.output import upper_f1a as uf   # noqa: E402

REF = Path(__file__).resolve().parents[1] / "docs/ideas/upper_levels_2026-12-22/scripts_density/b6_ozone_step.py"
have_f1a = pytest.mark.skipif(not (Path(uf.BUNDLE) / "f1a_api.npz").exists(), reason="f1a bundle not present")


def _tiny():
    r = np.random.default_rng(3)
    return {"o3": r.uniform(1, 10, (12, 2, 9, 4)).astype(np.float32), "o3_lat": np.array([-45.0, 45.0]), "o3_lon": np.array([0.0, 180.0])}


def test_default_off():
    assert api.MONTH_SLIDE_O3 is False


@pytest.mark.skipif(not REF.exists(), reason="reference script not present")
def test_matches_reference():
    src = REF.read_text(encoding="utf-8")
    a, b = src.index("def o3("), src.index('if arm == "o3"')
    NOW = {}
    ns = {"np": np, "ms": ms, "NOW": NOW}
    exec(compile(src[a:b], "b6_o3", "exec"), ns)
    B = _tiny()
    for lat, lon, t in ((40.0, 179.0, "2019-03-31 23:30"), (-40.0, -179.0, "2019-07-15 06:30"), (10.0, 20.0, "2019-12-31 13:10")):
        tt = pd.Timestamp(t); NOW["t"] = tt
        hour = tt.hour + tt.minute / 60.0
        new = uf.o3_column_slid(B, lat, lon, ms.weights(ms.doy_of(tt), keep=True)[0], hour)
        assert np.array_equal(new, ns["o3"](B, lat, lon, tt.month - 1, hour))


def test_endpoints_and_continuity():
    B = _tiny()
    e = np.eye(12)[4]
    assert np.allclose(uf.o3_column_slid(B, 40.0, 179.0, e, 0.0), uf.o3_column(B, 40.0, 179.0, 4, 0.0))
    assert np.allclose(uf.o3_column_slid(B, 40.0, 179.0, e, 12.0), uf.o3_column(B, 40.0, 179.0, 4, 12.0))
    hard = np.abs(uf.o3_column(B, 40.0, 179.0, 3, 0.1) - uf.o3_column(B, 40.0, 179.0, 2, 23.9)).max()
    w0, w1 = (ms.weights(np.array([d]), keep=True)[0] for d in (89.99, 90.01))
    soft = np.abs(uf.o3_column_slid(B, 40.0, 179.0, w1, 0.1) - uf.o3_column_slid(B, 40.0, 179.0, w0, 23.9)).max()
    assert soft < 0.05 * hard
    h6 = np.abs(uf.o3_column_slid(B, 40.0, 179.0, e, 6.1) - uf.o3_column_slid(B, 40.0, 179.0, e, 5.9)).max()
    assert h6 < 0.05 * np.abs(uf.o3_column(B, 40.0, 179.0, 4, 6.1) - uf.o3_column(B, 40.0, 179.0, 4, 5.9)).max()


def _run(t):
    c = api._sample(api.LaunchSite("p", 30.0, 20.0, 0.0), pd.Timestamp(t, tz="UTC"), None, 6, 7, 80000.0, 500.0,
                    dict(extension="balloon_msis_f1a", obs=False))
    return np.asarray(c[1]), {k: np.asarray(v) for k, v in c[2].items()}


@have_f1a
def test_served_wiring(monkeypatch):
    t = "2019-04-01 00:20"
    z, base = _run(t)
    monkeypatch.setattr(api, "MONTH_SLIDE_O3", True)             # alone (MONTH_SLIDE_F1A off): nothing changes
    _, alone = _run(t)
    for k in base:
        assert np.array_equal(base[k], alone[k], equal_nan=True)
    monkeypatch.setattr(api, "MONTH_SLIDE_F1A", True)
    _, both = _run(t)
    monkeypatch.setattr(api, "MONTH_SLIDE_O3", False)
    _, f1a_only = _run(t)
    T = "T" if "T" in base else "temp"
    lo = z <= 34_000.0
    assert np.array_equal(both[T][:, lo], f1a_only[T][:, lo], equal_nan=True)
    assert np.all(np.isfinite(both[T]))
    assert not np.array_equal(both[T][:, z > 40_000.0], f1a_only[T][:, z > 40_000.0])
