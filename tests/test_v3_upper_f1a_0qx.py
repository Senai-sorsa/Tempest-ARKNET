"""0qx: opt-in F1A_WINDS (u, v 34-76 km from the F1a upper network's draws, api extension balloon_msis_f1a)."""
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("pymsis")
api = pytest.importorskip("tempest_arknet.api")
from tempest.output import upper_f1a as uf   # noqa: E402

from tests.test_v3_upper_f1a_0qr import _tiny_bundle   # noqa: E402

HAVE_BUNDLE = (Path(uf.BUNDLE) / "f1a_api.npz").exists()


def test_draws_tuv_t_equals_draws_t():
    B = _tiny_bundle()
    n = 6
    X = np.full((n, 5, 30), 230.0)
    X[:, 0, uf.K34] = 240.0
    a = uf.draws_T(B, X, 30.0, -80.0, 5, 150.0, 12.0, 4)
    z, T, U, V = uf.draws_TUV(B, X, 30.0, -80.0, 5, 150.0, 12.0, 4)
    assert np.array_equal(a[0], z) and np.array_equal(a[1], T)
    assert U.shape == V.shape == (n, 21) and not np.allclose(U - U.mean(0), V - V.mean(0))


def test_f1a_winds_splice():
    alt = np.arange(0.0, 90_001.0, 1000.0)
    x = np.tile(np.linspace(0.0, 9.0, alt.size), (2, 1))
    zf = uf.geometric(uf.Z[uf.OUT_K])
    W = np.full((2, 21), 50.0)
    y = api._f1a_winds(x, alt, 34_180.0, zf, W)
    lo = alt <= 34_180.0
    assert np.array_equal(y[:, lo], x[:, lo])
    mid = (alt >= zf[0]) & (alt <= zf[-1])
    assert np.allclose(y[:, mid], 50.0)
    top = alt > zf[-1] + 40_000.0                                         # offset e-folds back to the layer
    assert np.all(np.abs(y[:, top] - x[:, top]) < 50.0 * np.exp(-3.0))


@pytest.mark.skipif(not (api.is_installed() and HAVE_BUNDLE), reason="Tempest assets or the F1a bundle not installed")
def test_api_f1a_winds_opt_in(monkeypatch):
    s, kw = api.LaunchSite("t", 28.5, -80.6, 3.0), dict(tz="UTC", n=8, seed=3, step_m=2000, top_m=90000)
    monkeypatch.setattr(api, "F1A_WINDS", False)
    a = api.profile(s, "2023-06-01 12:00", **kw)
    monkeypatch.setattr(api, "F1A_WINDS", True)
    monkeypatch.setattr(api, "F1A_WIND_W", (1.0, 1.0))
    b = api.profile(s, "2023-06-01 12:00", **kw)
    A, Bm = a.mean, b.mean
    assert np.array_equal(A.temp.to_numpy(), Bm.temp.to_numpy())         # T draws identical
    lo = A.alt_m <= 34_100
    for c in A.columns:
        assert np.array_equal(A[c][lo].to_numpy(), Bm[c][lo].to_numpy(), equal_nan=True), c
    mid = (A.alt_m > 36_000) & (A.alt_m < 76_000)
    assert not np.allclose(A.u[mid], Bm.u[mid])
    assert (Bm.u[mid].abs() < 200).all() and (Bm.v[mid].abs() < 200).all()
    assert "winds-34-76km-f1a-upper-network-0qx-balloon-inputs-not-model-output" in b.info["quality"]
    monkeypatch.setattr(uf, "BUNDLE", "models/global/no_such_f1a_bundle")
    uf.load.cache_clear()
    try:
        c = api.profile(s, "2023-06-01 12:00", extension="balloon_msis_f1a", **kw)
        d = api.profile(s, "2023-06-01 12:00", extension="balloon_msis", **kw)
    finally:
        uf.load.cache_clear()
    assert np.array_equal(c.mean.u.to_numpy(), d.mean.u.to_numpy())    # no bundle -> layer winds


@pytest.mark.skipif(not (api.is_installed() and HAVE_BUNDLE), reason="Tempest assets or the F1a bundle not installed")
def test_api_f1a_wind_weights(monkeypatch):
    s, kw = api.LaunchSite("t", 40.0, 10.0, 0.0), dict(tz="UTC", n=6, seed=1, step_m=2000, top_m=80000)
    monkeypatch.setattr(api, "F1A_WINDS", False)
    a = api.profile(s, "2022-03-01 12:00", **kw)
    monkeypatch.setattr(api, "F1A_WINDS", True)
    monkeypatch.setattr(api, "F1A_WIND_W", (1.0, 1.0))
    b = api.profile(s, "2022-03-01 12:00", **kw)
    monkeypatch.setattr(api, "F1A_WIND_W", (0.5, 0.0))
    c = api.profile(s, "2022-03-01 12:00", **kw)
    assert np.array_equal(c.mean.v.to_numpy(), a.mean.v.to_numpy())     # v weight 0 -> layer
    mid = (a.mean.alt_m > 40_000) & (a.mean.alt_m < 70_000)
    assert np.allclose(c.mean.u[mid], 0.5 * (a.mean.u[mid] + b.mean.u[mid]))


def test_0qy_default_is_half_u_blend():
    assert api.F1A_WINDS is True and tuple(api.F1A_WIND_W) == (0.5, 0.0)


def test_0r0_u_ramp_opt_in(monkeypatch):
    s, kw = api.LaunchSite("t", 40.0, 10.0, 0.0), dict(tz="UTC", n=6, seed=1, step_m=2000, top_m=80000)
    assert api.F1A_WIND_U_RAMP is None                                 # default: F1A_WIND_W only (bit-for-bit)
    monkeypatch.setattr(api, "F1A_WINDS", True)
    monkeypatch.setattr(api, "F1A_WIND_W", (0.5, 0.0))
    c = api.profile(s, "2022-03-01 12:00", **kw)
    monkeypatch.setattr(api, "F1A_WIND_U_RAMP", (40_000.0, 50_000.0, 0.5, 0.5))   # flat ramp = scalar 0.5
    r = api.profile(s, "2022-03-01 12:00", **kw)
    assert np.allclose(r.mean.u.to_numpy(), c.mean.u.to_numpy()) and np.array_equal(r.mean.v.to_numpy(), c.mean.v.to_numpy())
    monkeypatch.setattr(api, "F1A_WIND_U_RAMP", None)
    monkeypatch.setattr(api, "F1A_WIND_W", (1.0, 0.0))
    f = api.profile(s, "2022-03-01 12:00", **kw)
    monkeypatch.setattr(api, "F1A_WINDS", False)
    a = api.profile(s, "2022-03-01 12:00", **kw)
    monkeypatch.setattr(api, "F1A_WINDS", True)
    monkeypatch.setattr(api, "F1A_WIND_U_RAMP", (40_000.0, 50_000.0, 0.0, 1.0))
    g = api.profile(s, "2022-03-01 12:00", **kw)
    z = g.mean.alt_m.to_numpy()
    assert np.allclose(g.mean.u[z <= 40_000], a.mean.u[z <= 40_000])   # w 0 below z0 -> layer
    assert np.allclose(g.mean.u[z >= 50_000], f.mean.u[z >= 50_000])   # w 1 above z1 -> F1a
