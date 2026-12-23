"""0qr: opt-in extension balloon_msis_f1a (F1a upper network T above 34 km, numpy runtime tempest/output/upper_f1a.py)."""
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("pymsis")
api = pytest.importorskip("tempest_arknet.api")
from tempest.output import upper_f1a as uf   # noqa: E402

HAVE_BUNDLE = (Path(uf.BUNDLE) / "f1a_api.npz").exists()


def _tiny_bundle(seed=0):
    r = np.random.default_rng(seed)
    nf, q = 71, 63
    B = {"n_lin": np.int64(2), "fm": np.zeros(nf, np.float32), "fs": np.ones(nf, np.float32), "rs": np.full(q, 2.0),
         "clim": np.full((12, 36, 3, 30), 230.0), "efold": np.array([10_000.0, 30_000.0, 30_000.0]),
         "time_feat": np.array("lst"), "k": np.ones((3, 21)),
         "w0": r.standard_normal((8, nf)).astype(np.float32) * 0.01, "b0": np.zeros(8, np.float32),
         "w1": np.zeros((2 * q, 8), np.float32), "b1": np.zeros(2 * q, np.float32),
         "o3": np.arange(12 * 2 * 9 * 4, dtype=np.float32).reshape(12, 2, 9, 4),
         "o3_lat": np.array([-45.0, 45.0]), "o3_lon": np.array([0.0, 180.0])}
    return B


def test_geometric_and_o3_lookup():
    assert uf.geometric(0.0) == 0.0
    assert 34_180 < uf.geometric(34_000.0) < 34_190                      # ~183 m above at 34 km
    B = _tiny_bundle()
    a = uf.o3_column(B, 40.0, 179.0, 3, 13.0)                               # 13 UTC -> the 12 UTC table, (lat 45, lon 180)
    assert np.allclose(a, B["o3"][3, 1, :, 1 * 2 + 1])
    b = uf.o3_column(B, -40.0, -179.0, 3, 20.0)                             # -179 wraps to 180; 20 UTC -> 00 UTC
    assert np.allclose(b, B["o3"][3, 0, :, 0 * 2 + 1])


def test_zero_residual_net_is_relax():
    B = _tiny_bundle()
    n = 5
    X = np.zeros((n, 5, 30))
    X[:, :3] = 230.0
    X[:, 0, uf.K34] = 240.0                                                 # +10 K knot offset in T
    d = {"X": X, "lat": np.zeros(n), "lon": np.zeros(n), "month": np.zeros(n, int), "doy": np.zeros(n), "hour": np.zeros(n)}
    rx, mu, sd = uf.predict(B, d)
    dz = uf.Z[uf.OUT_K] - 34_000.0
    assert np.allclose(rx[:, 0], 230.0 + 10.0 * np.exp(-dz / 10_000.0))
    assert np.allclose(mu, rx)                                              # w1 = 0: zero residual
    assert np.allclose(sd, (np.log(2.0) + 1e-3) * 2.0)                      # softplus(0) = ln 2, times rs, k = 1


def test_corr_eps_is_standard_and_smooth():
    e = uf.corr_eps(4000, 1)
    assert e.shape == (4000, 21) and abs(e.std() - 1.0) < 0.05
    assert np.corrcoef(e[:, 0], e[:, 1])[0, 1] > 0.9


@pytest.mark.skipif(not (api.is_installed() and HAVE_BUNDLE), reason="Tempest assets or the F1a bundle not installed")
def test_api_f1a_opt_in_same_below_34km_and_fallback(monkeypatch):
    monkeypatch.setattr(api, "F1A_WINDS", False)                           # 0qy: F1a winds on by default, judged in 0qx test
    s, kw = api.LaunchSite("t", 28.5, -80.6, 3.0), dict(tz="UTC", n=8, seed=3, step_m=2000, top_m=90000)
    a = api.profile(s, "2023-06-01 12:00", extension="balloon_msis", **kw)
    b = api.profile(s, "2023-06-01 12:00", extension="balloon_msis_f1a", **kw)
    A, Bm = a.mean, b.mean
    lo = A.alt_m <= 34_100
    for c in A.columns:
        assert np.array_equal(A[c][lo].to_numpy(), Bm[c][lo].to_numpy(), equal_nan=True), c
    mid = (A.alt_m > 36_000) & (A.alt_m < 76_000)
    assert not np.allclose(A.temp[mid], Bm.temp[mid])
    assert (Bm.temp[mid].between(150, 320)).all() and (Bm.temp_sd[mid] > 0.5).all()
    assert np.array_equal(A.u.to_numpy(), Bm.u.to_numpy())                 # winds untouched
    assert uf.FLAG in b.info["quality"]
    top = A.alt_m >= 86_000                                                 # fully MSIS above the splice
    assert np.allclose(A.temp[top], Bm.temp[top])
    monkeypatch.setattr(uf, "BUNDLE", "models/global/no_such_f1a_bundle")
    uf.load.cache_clear()
    try:
        c = api.profile(s, "2023-06-01 12:00", extension="balloon_msis_f1a", **kw)
    finally:
        uf.load.cache_clear()
    assert np.array_equal(c.mean.temp.to_numpy(), A.temp.to_numpy())
    assert "f1a-bundle-unavailable-balloon-msis-temperature-used" in c.info["quality"]
