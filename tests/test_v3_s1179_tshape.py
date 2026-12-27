"""s1.179: opt-in api.UPPER_T_SHAPE (learned T noise covariance per |lat| band x winter half + s1.177 curve, steepness limit)."""
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("pymsis")
api = pytest.importorskip("tempest_arknet.api")
from tempest.output import upper_f1a as uf   # noqa: E402

from tests.test_v3_upper_f1a_0qr import _tiny_bundle   # noqa: E402

HAVE_BUNDLE = (Path(uf.BUNDLE) / "f1a_api.npz").exists()
SHAPE = Path("docs/ideas/upper_levels_2026-12-22/scripts_any_date/t_shape.npz")


def _chol(scale=1.0):
    z = uf.Z[uf.OUT_K]
    R = np.exp(-0.5 * ((z[:, None] - z[None]) / 4_000.0) ** 2) + 1e-6 * np.eye(z.size)
    return np.stack([np.linalg.cholesky(R) * scale * (1 + 0.1 * q) for q in range(6)])


def _npz(tmp_path, name="s.npz", z=None, L=None, c=None, e=(25, 50)):
    zz = uf.Z[uf.OUT_K] if z is None else z
    p = tmp_path / name
    np.savez(p, z_m=zz, chol=_chol() if L is None else L, curve=np.linspace(-2, 3, 21) if c is None else c,
             lat_edges=np.asarray(e, float))
    return str(p)


def test_default_off():
    assert api.UPPER_T_SHAPE is None


def test_cell_rule_matches_fit_code():
    e = [25, 50]
    assert uf.t_shape_cell(10.0, 0, e) == 1 and uf.t_shape_cell(10.0, 6, e) == 0      # Jan north = winter
    assert uf.t_shape_cell(-10.0, 6, e) == 1 and uf.t_shape_cell(-10.0, 0, e) == 0    # Jul south = winter
    assert uf.t_shape_cell(30.0, 3, e) == 3 and uf.t_shape_cell(30.0, 4, e) == 2      # Apr in, May out
    assert uf.t_shape_cell(60.0, 10, e) == 5 and uf.t_shape_cell(-60.0, 10, e) == 4
    assert uf.t_shape_cell(30.0, 9, e) == 2                                          # Oct is not winter (fit code)


def test_draws_shape_winds_unchanged_and_steep_limit():
    B = _tiny_bundle()
    n = 4000
    X = np.full((n, 5, 30), 230.0)
    X[:, 0, uf.K34] = 240.0
    args = (B, X, 30.0, -80.0, 5, 150.0, 12.0, 4)
    z0, T0, U0, V0 = uf.draws_TUV(*args)
    assert np.array_equal(uf.draws_TUV(*args, tshape=None)[1], T0)                    # None = old output bit for bit
    L = _chol(1.0)
    z1, T1, U1, V1 = uf.draws_TUV(*args, tshape=(L, [25, 50]))
    assert np.array_equal(U1, U0) and np.array_equal(V1, V0) and np.array_equal(z1, z0)
    assert not np.allclose(T1, T0)
    assert np.array_equal(uf.draws_T(*args, tshape=(L, [25, 50]))[1], T1)
    assert (np.diff(T1, axis=1) >= -uf.T_STEEP_K_PER_M * np.diff(uf.Z[uf.OUT_K]) - 1e-9).all()
    big = uf.draws_T(*args, tshape=(_chol(30.0), [25, 50]))[1]                         # huge noise: the limit binds
    assert (np.diff(big, axis=1) >= -uf.T_STEEP_K_PER_M * np.diff(uf.Z[uf.OUT_K]) - 1e-9).all()
    # cell 2 (30 deg, June = not winter) is used: with the limit off by a tiny scale the draws follow chol[2]
    tiny = uf.draws_T(*args, tshape=(_chol(1e-3), [25, 50]))[1]
    mt = uf.draws_T(*args, tcurve=(np.zeros(21), np.zeros(21)))[1]
    eps = np.random.default_rng([4, 34]).standard_normal((n, 21))
    _, mu, sd = uf.predict(B, {"X": X, "lat": np.full(n, 30.0, np.float32), "lon": np.full(n, -80.0, np.float32),
                               "month": np.full(n, 5, np.int64), "doy": np.full(n, 150.0, np.float32),
                               "hour": np.full(n, 12.0)})
    assert np.allclose(tiny, mt + sd[:, 0] * (eps @ _chol(1e-3)[2].T))


def test_shape_loader_checks(tmp_path):
    api._upper_t_shape.cache_clear()
    c, L, e = api._upper_t_shape(_npz(tmp_path))
    assert c.shape == (21,) and L.shape == (6, 21, 21) and list(e) == [25, 50]
    with pytest.raises(ValueError):
        api._upper_t_shape(_npz(tmp_path, "g.npz", z=uf.Z[uf.OUT_K][:-1]))
    bad = _chol()
    bad[0, 0, 5] = 1.0
    with pytest.raises(ValueError):
        api._upper_t_shape(_npz(tmp_path, "u.npz", L=bad))
    with pytest.raises(ValueError):
        api._upper_t_shape(_npz(tmp_path, "n.npz", L=_chol()[:4]))
    with pytest.raises(FileNotFoundError):
        api._upper_t_shape(str(tmp_path / "missing.npz"))
    if SHAPE.exists():                                                              # the s1.179 file fits the served grid
        cc, LL, ee = api._upper_t_shape(str(SHAPE))
        assert LL.shape == (6, 21, 21) and np.all(cc[uf.geometric(uf.Z[uf.OUT_K]) < 44_500] == 0)


@pytest.mark.skipif(not (api.is_installed() and HAVE_BUNDLE), reason="Tempest assets or the F1a bundle not installed")
def test_api_t_shape_opt_in(tmp_path, monkeypatch):
    s, kw = api.LaunchSite("t", 43.9, 5.7, 650.0), dict(tz="UTC", n=8, seed=3, step_m=2000, top_m=90000,
                                                       extension="balloon_msis_f1a")
    t = "2022-07-01 00:00"
    a = api.monte_carlo(s, t, **kw)
    monkeypatch.setattr(api, "UPPER_T_SHAPE", _npz(tmp_path))
    api._upper_t_shape.cache_clear()
    b = api.monte_carlo(s, t, **kw)
    A, Bm = a.mean, b.mean
    lo = A.alt_m <= 34_100
    for col in A.columns:
        assert np.array_equal(A[col][lo].to_numpy(), Bm[col][lo].to_numpy(), equal_nan=True), col
    for col in ("u", "v"):
        assert np.array_equal(A[col].to_numpy(), Bm[col].to_numpy(), equal_nan=True), col
    assert not np.allclose(A.temp[A.alt_m > 40_000], Bm.temp[A.alt_m > 40_000])
    assert any("s1179" in q for q in b.info["quality"]) and not any("s1179" in q for q in a.info["quality"])
    alt, T = b.mean.alt_m.to_numpy(), np.asarray(b.values("temp"), float)
    k = (alt >= 34_200) & (alt <= 85_000)
    assert (-np.diff(T[:, k], axis=1) / np.diff(alt[k]) <= 9.8e-3 + 1e-9).all()      # served column, MSIS fairing too
    monkeypatch.setattr(api, "UPPER_T_SHAPE", str(tmp_path / "missing.npz"))
    c = api.monte_carlo(s, t, **kw)
    assert np.array_equal(c.mean.temp.to_numpy(), A.temp.to_numpy(), equal_nan=True)
    assert "upper-T-shape-unavailable-f1a-T-noise-unchanged" in c.info["quality"]


def test_served_steep_limit_only_raises_and_recomputes():
    alt = np.arange(30_000.0, 90_001.0, 1000.0)
    T = np.tile(np.linspace(230.0, 260.0, alt.size), (3, 1))
    T[1, 45] = T[1, 44] - 15.0                                   # 15 K/km at 74-75 km
    T[2, 2] = T[2, 1] - 30.0                                     # below 34 km: left alone
    p = np.tile(np.exp(-alt / 7000.0) * 1e5, (3, 1))
    cols = {"temp": T, "p": p, "rho": p / (287.0 * T), "sos": np.full_like(T, 300.0), "u": np.zeros_like(T)}
    out = api._t_steep_limit(cols, alt, 85_000.0)
    k = (alt >= 34_200) & (alt <= 85_000)
    assert (-np.diff(out["temp"][:, k], axis=1) / np.diff(alt[k]) <= 9.8e-3 + 1e-9).all()
    ch = out["temp"] != T
    assert ch.any() and not ch[0].any() and not ch[2].any() and (out["temp"] >= T).all()
    assert np.array_equal(out["rho"][~ch], cols["rho"][~ch]) and np.array_equal(out["sos"][~ch], cols["sos"][~ch])
    assert np.allclose(out["rho"][ch], p[ch] / (api._core.RD * out["temp"][ch]))
    assert out["p"] is p and out["u"] is cols["u"]
    flat = {c: v[:1] for c, v in cols.items()}
    assert api._t_steep_limit(flat, alt, 85_000.0) is flat     # nothing to raise: same dict back


@pytest.mark.skipif(not (api.is_installed() and HAVE_BUNDLE), reason="Tempest assets or the F1a bundle not installed")
def test_shape_replaces_the_curve_and_only_its_flag_is_named(tmp_path, monkeypatch):
    from tests.test_v3_s1177_tcurve import _npz as curve
    s, kw = api.LaunchSite("t", 43.9, 5.7, 650.0), dict(tz="UTC", n=4, seed=3, step_m=2000, top_m=90000, extension="balloon_msis_f1a")
    monkeypatch.setattr(api, "UPPER_T_SHAPE", _npz(tmp_path)); api._upper_t_shape.cache_clear()
    a = api.monte_carlo(s, "2022-07-01 00:00", **kw)
    monkeypatch.setattr(api, "UPPER_T_CURVE", curve(tmp_path))
    b = api.monte_carlo(s, "2022-07-01 00:00", **kw)
    assert a.info["quality"] == b.info["quality"] and any("s1179" in q for q in b.info["quality"])
    assert np.array_equal(np.asarray(a.values("temp")), np.asarray(b.values("temp")), equal_nan=True)
