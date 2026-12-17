"""FR-13 R8-S1 opt-in: the nugget of the time copula decorrelates by the lidar law; off by default (bit-for-bit)."""
import numpy as np

from tempest_weather import coherence as coh


def test_fine_law_values_and_default_unchanged():
    H = np.array([10.0, 500.0, 1500.0, 2500.0, 8000.0])
    r = coh.fine_rho(H, np.array([0.0, 15.0, 60.0, 120.0]))
    assert r.shape == (4, 5) and np.all(r[0] == 1.0)
    assert np.allclose(r[2, :3], [0.48 * np.exp(-60 / 95) + 0.40] * 2 + [0.30 * np.exp(-12) + 0.70 * np.exp(-60 / 79)])
    assert np.array_equal(r[:, 3], r[:, 4])                       # above 3 km: the 2-3 km law (shortcut)
    rng = np.random.default_rng(0)
    off, D = [0, 0.25, 0.5, 1, 2], 5
    rho = np.clip(1 - 0.05 * np.arange(4)[:, None] * np.ones(D), 0, 1)
    kap = np.full(D, 0.6)
    L0 = coh._chol_by_column(rho, off, kap)
    assert np.array_equal(L0, coh._chol_by_column(rho, off, kap, None, None))
    Lf = coh._chol_by_column(rho, off, kap, fine=lambda lag: coh.fine_rho(H, 60 * lag))
    R0, Rf = L0 @ np.swapaxes(L0, 1, 2), Lf @ np.swapaxes(Lf, 1, 2)
    assert np.all(Rf[:, 0, 1:] > R0[:, 0, 1:])                    # the nugget now carries correlation across hours
    s = [rng.normal(size=(400, D)) for _ in off]
    a = coh.sequence(s, off, rho, np.random.default_rng(1), kap)
    b = coh.sequence(s, off, rho, np.random.default_rng(1), kap, fine=None)
    assert all(np.array_equal(x, y) for x, y in zip(a, b))
    c = coh.sequence(s, off, rho, np.random.default_rng(1), kap, fine=lambda lag: coh.fine_rho(H, 60 * lag))
    drift = lambda out: max(float(np.median(np.abs(np.sort(x, 0) - np.sort(y, 0)))) for x, y in zip(out, s))
    assert drift(c) <= drift(a) + 0.01                             # marginals kept as well as by the default copula


def test_fine_retie_keeps_mean_and_outer_levels():
    """FR-13 0mf variant 2: the re-tie keeps each hour's mean fine residual and never moves levels outside 100-3000 m."""
    H = np.array([10.0, 50.0, 100.0, 250.0, 500.0, 750.0, 1000.0, 1500.0, 2000.0, 2500.0, 3000.0, 5000.0])
    off, rng = [0, 0.25, 0.5, 1, 2], np.random.default_rng(2)
    X = [rng.normal(size=(500, H.size)).cumsum(1) for _ in off]
    Y = coh.fine_retie(X, H, off, np.random.default_rng(4))
    sel = (H >= 100) & (H <= 3000)
    win = (np.abs(H[sel][:, None] - H[sel][None, :]) <= coh.RETIE_HALF_M).astype(float)
    D = np.eye(sel.sum()) - win / win.sum(1, keepdims=True)
    for x, y in zip(X, Y):
        assert np.array_equal(x[:, ~sel], y[:, ~sel])
        assert np.allclose((x[:, sel] @ D.T).mean(0), (y[:, sel] @ D.T).mean(0), atol=1e-8)
        assert np.allclose(x[:, sel] - x[:, sel] @ D.T @ np.linalg.pinv(D).T, y[:, sel] - y[:, sel] @ D.T @ np.linalg.pinv(D).T, atol=1e-6)  # coarse part kept
    a = coh.fine_retie(X, H, off, np.random.default_rng(4))
    assert all(np.array_equal(p, q) for p, q in zip(a, Y))              # same rng, same result
    r = lambda k: np.corrcoef((Y[0][:, sel] @ D.T)[:, 1], (Y[k][:, sel] @ D.T)[:, 1])[0, 1]
    assert r(1) > r(4) > -0.1                                           # 15 min stays tied more than 120 min


def test_fine_retie_api_on_by_default_and_exclusive():
    from tempest_weather import api
    assert api.OPTIONS["coherence_fine_retie"] is True                  # ON by default since 2026-12-12 (0o8)
    kw = dict(offsets=(0, 0.25, 1), n=200, seed=3)
    t = "2013-04-15T18:00:00+00:00"
    try:
        api.OPTIONS["coherence_fine_retie"] = False
        a0, _ = api.atmosphere_sequence(32.0, -106.0, t, **kw)
        a1, _ = api.atmosphere_sequence(32.0, -106.0, t, **kw)
        api.OPTIONS["coherence_fine_retie"] = True
        b, ib = api.atmosphere_sequence(32.0, -106.0, t, **kw)
        api.OPTIONS["coherence_fine_law"] = True
        try:
            api.atmosphere_sequence(32.0, -106.0, t, **kw)
            raise AssertionError("retie + fine_law must raise")
        except ValueError:
            pass
    finally:
        api.OPTIONS["coherence_fine_retie"], api.OPTIONS["coherence_fine_law"] = True, False
    assert all(np.array_equal(x["u"], y["u"]) for x, y in zip(a0, a1))
    assert "sequence-fine-retie:afternoon-law-sgp-16-18utc" in ib[0]["quality"]
    from tempest_weather import _core
    Hh = np.asarray(_core.HEIGHTS)
    out = (Hh < 100) | (Hh > 3000)
    for x, y in zip(a0, b):
        assert np.array_equal(x["T"], y["T"]) and np.array_equal(x["u"][:, out], y["u"][:, out])
        assert not np.array_equal(x["u"], y["u"])
