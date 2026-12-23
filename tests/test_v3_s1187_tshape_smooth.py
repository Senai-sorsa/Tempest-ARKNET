"""s1.187: opt-in api.UPPER_T_SHAPE_SMOOTH (smooth weights between the six s1.179 T noise matrices, no curve file)."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("pymsis")
api = pytest.importorskip("tempest_arknet.api")
from tempest.output import upper_f1a as uf   # noqa: E402

from tests.test_v3_s1179_tshape import _chol, _npz   # noqa: E402
from tests.test_v3_upper_f1a_0qr import _tiny_bundle   # noqa: E402

HAVE_BUNDLE = (Path(uf.BUNDLE) / "f1a_api.npz").exists()
REF = Path("docs/ideas/upper_levels_2026-12-22/scripts_density/p5_smooth_cells.py")
NOCURVE = Path("docs/ideas/upper_levels_2026-12-22/scripts_density/t_shape_nocurve.npz")


def test_default_off():
    assert api.UPPER_T_SHAPE_SMOOTH is False


@pytest.mark.skipif(not REF.exists(), reason="reference p5_smooth_cells.py not present")
def test_weights_match_reference():
    spec = importlib.util.spec_from_file_location("p5_ref", REF)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    lat = np.r_[np.arange(-89, 89.1, 3.7), 0.0, 12.5, 25.0, 50.0, -15.0, 15.0]
    for doy in (0.0, 30.0, 31.0, 120.0, 181.5, 300.0, 364.0):
        ref = m.weights(lat, np.full(lat.size, doy))
        got = np.stack([uf.t_shape_weights(a, doy) for a in lat])
        assert np.allclose(got, ref, atol=1e-12)
        assert np.allclose(got.sum(1), 1) and (got >= -1e-12).all()


def test_one_hot_weights_equal_hard_cell_and_smooth_is_continuous():
    B = _tiny_bundle()
    n = 500
    X = np.full((n, 5, 30), 230.0)
    X[:, 0, uf.K34] = 240.0
    L = _chol(1e-3)                                  # tiny: the steep limit does not bind
    args = (B, X, 30.0, -80.0, 5, 150.0, 12.0, 4)
    hard = uf.draws_T(*args, tshape=(L, [25, 50]))[1]
    assert np.array_equal(uf.draws_T(*args, tshape=(L, [25, 50], None))[1], hard)          # None weights = hard cells
    assert np.allclose(uf.draws_T(*args, tshape=(L, [25, 50], np.eye(6)[2]))[1], hard, atol=1e-12)
    # across the 25 deg border the hard draw jumps, the smooth one does not
    L1 = _chol(1.0)

    def d(lat, w):
        return uf.draws_T(B, X, lat, -80.0, 5, 150.0, 12.0, 4, tshape=(L1, [25, 50], w))[1]
    jh = np.abs(d(25.0 + 1e-6, None) - d(25.0 - 1e-6, None)).max()
    js = np.abs(d(25.0 + 1e-6, uf.t_shape_weights(25.0 + 1e-6, 150.0)) - d(25.0 - 1e-6, uf.t_shape_weights(25.0 - 1e-6, 150.0))).max()
    assert jh > 1e-3 and js < 1e-4


@pytest.mark.skipif(not (api.is_installed() and HAVE_BUNDLE), reason="Tempest assets or the F1a bundle not installed")
def test_api_smooth_opt_in(tmp_path, monkeypatch):
    s, kw = api.LaunchSite("t", 43.9, 5.7, 650.0), dict(tz="UTC", n=8, seed=3, step_m=2000, top_m=90000,
                                                       extension="balloon_msis_f1a")
    t = "2022-07-01 00:00"
    a = api.monte_carlo(s, t, **kw)
    monkeypatch.setattr(api, "UPPER_T_SHAPE_SMOOTH", True)           # no UPPER_T_SHAPE: no effect at all
    b0 = api.monte_carlo(s, t, **kw)
    for col in a.mean.columns:
        assert np.array_equal(a.mean[col].to_numpy(), b0.mean[col].to_numpy(), equal_nan=True), col
    path = str(NOCURVE) if NOCURVE.exists() else _npz(tmp_path, c=np.zeros(21))
    monkeypatch.setattr(api, "UPPER_T_SHAPE", path)
    api._upper_t_shape.cache_clear()
    monkeypatch.setattr(api, "UPPER_T_SHAPE_SMOOTH", False)
    h = api.monte_carlo(s, t, **kw)
    monkeypatch.setattr(api, "UPPER_T_SHAPE_SMOOTH", True)
    sm = api.monte_carlo(s, t, **kw)
    lo = a.mean.alt_m <= 34_100
    for col in a.mean.columns:
        assert np.array_equal(a.mean[col][lo].to_numpy(), sm.mean[col][lo].to_numpy(), equal_nan=True), col
    for col in ("u", "v"):
        assert np.array_equal(a.mean[col].to_numpy(), sm.mean[col].to_numpy(), equal_nan=True), col
    hi = a.mean.alt_m > 40_000
    assert not np.allclose(h.mean.temp[hi], sm.mean.temp[hi])
    assert "above-34km-f1a-T-shape-smooth-cell-weights-s1187" in sm.info["quality"]
    assert "above-34km-f1a-T-shape-smooth-cell-weights-s1187" not in h.info["quality"]
    alt, T = sm.mean.alt_m.to_numpy(), np.asarray(sm.values("temp"), float)
    k = (alt >= 34_200) & (alt <= 85_000)
    assert (-np.diff(T[:, k], axis=1) / np.diff(alt[k]) <= 9.8e-3 + 1e-9).all()
    api._upper_t_shape.cache_clear()
