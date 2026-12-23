"""s1.177: opt-in api.UPPER_T_CURVE (per-level T curve + sd factor on the F1a output levels 36-76 km)."""
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("pymsis")
api = pytest.importorskip("tempest_arknet.api")
from tempest.output import upper_f1a as uf   # noqa: E402

from tests.test_v3_upper_f1a_0qr import _tiny_bundle   # noqa: E402

HAVE_BUNDLE = (Path(uf.BUNDLE) / "f1a_api.npz").exists()
CURVE = Path("docs/ideas/upper_levels_2026-12-22/scripts_wind_referee/curve_fit.npz")


def _npz(tmp_path, name="c.npz", z=None, c=None, k=None):
    zz = uf.Z[uf.OUT_K] if z is None else z
    p = tmp_path / name
    np.savez(p, z=zz, curve=np.linspace(-2, 3, zz.size) if c is None else c, sdk=np.full(zz.size, 1.5) if k is None else k)
    return str(p)


def test_default_off():
    assert api.UPPER_T_CURVE is None


def test_draws_curve_shift_sd_and_winds_unchanged(tmp_path):
    B = _tiny_bundle()
    n = 4000
    X = np.full((n, 5, 30), 230.0)
    X[:, 0, uf.K34] = 240.0
    args = (B, X, 30.0, -80.0, 5, 150.0, 12.0, 4)
    z0, T0, U0, V0 = uf.draws_TUV(*args)
    assert np.array_equal(uf.draws_T(*args, tcurve=None)[1], T0)          # None = old output bit for bit
    c = np.linspace(-2, 3, 21)
    z1, T1, U1, V1 = uf.draws_TUV(*args, tcurve=(c, np.ones(21)))
    assert np.array_equal(U1, U0) and np.array_equal(V1, V0) and np.array_equal(z1, z0)
    assert np.allclose(T1 - T0, c[None])                                  # curve only: a pure shift, same eps
    _, T2, U2, _ = uf.draws_TUV(*args, tcurve=(c, np.full(21, 1.5)))
    assert np.array_equal(U2, U0)
    assert np.allclose((T2 - T2.mean(0)), 1.5 * (T0 - T0.mean(0)))         # sd x factor around the mean
    assert np.array_equal(uf.draws_T(*args, tcurve=(c, np.full(21, 1.5)))[1], T2)


def test_curve_loader_checks(tmp_path):
    api._upper_t_curve.cache_clear()
    c, k = api._upper_t_curve(_npz(tmp_path), True)
    assert c.shape == k.shape == (21,) and np.all(k == 1.5)
    assert np.all(api._upper_t_curve(_npz(tmp_path), False)[1] == 1.0)
    with pytest.raises(ValueError):
        api._upper_t_curve(_npz(tmp_path, "g.npz", z=uf.Z[uf.OUT_K][:-1]), True)
    with pytest.raises(ValueError):
        api._upper_t_curve(_npz(tmp_path, "k.npz", k=np.zeros(21)), True)
    with pytest.raises(FileNotFoundError):
        api._upper_t_curve(str(tmp_path / "missing.npz"), True)
    if CURVE.exists():                                                     # the s1.177 file fits the served grid
        cc, kk = api._upper_t_curve(str(CURVE), True)
        assert np.all(cc[uf.geometric(uf.Z[uf.OUT_K]) < 44_500] == 0)


@pytest.mark.skipif(not (api.is_installed() and HAVE_BUNDLE), reason="Tempest assets or the F1a bundle not installed")
def test_api_t_curve_opt_in(tmp_path, monkeypatch):
    s, kw = api.LaunchSite("t", 43.9, 5.7, 650.0), dict(tz="UTC", n=8, seed=3, step_m=2000, top_m=90000,
                                                       extension="balloon_msis_f1a")
    t = "2022-07-01 00:00"
    a = api.monte_carlo(s, t, **kw)
    monkeypatch.setattr(api, "UPPER_T_CURVE", _npz(tmp_path))
    api._upper_t_curve.cache_clear()
    b = api.monte_carlo(s, t, **kw)
    A, Bm = a.mean, b.mean
    lo = A.alt_m <= 34_100
    for col in A.columns:
        assert np.array_equal(A[col][lo].to_numpy(), Bm[col][lo].to_numpy(), equal_nan=True), col
    for col in ("u", "v"):
        assert np.array_equal(A[col].to_numpy(), Bm[col].to_numpy(), equal_nan=True), col
    assert not np.allclose(A.temp[A.alt_m > 40_000], Bm.temp[A.alt_m > 40_000])
    assert any("s1177" in q for q in b.info["quality"]) and not any("s1177" in q for q in a.info["quality"])
    monkeypatch.setattr(api, "UPPER_T_CURVE", str(tmp_path / "missing.npz"))
    c = api.monte_carlo(s, t, **kw)
    assert np.array_equal(c.mean.temp.to_numpy(), A.temp.to_numpy(), equal_nan=True)
    assert "upper-T-curve-unavailable-f1a-T-unchanged" in c.info["quality"]
