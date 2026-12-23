"""G2-G5 code on tiny synthetic data (docs/plans/GLOBAL_PLAN.md): no stores, no training runs."""
import os

import numpy as np
import pandas as pd
import pytest
import torch


def test_koppen_classify():
    from tempest.geo.koppen import classify
    t = np.array([[26.0] * 12,                                           # tropical, wet
                  [25.0] * 12,                                           # hot, dry
                  [5.0] * 12,                                            # polar: warmest month < 10 C
                  np.linspace(-10, 20, 12),                              # cold winter
                  np.linspace(5, 20, 12)])                               # mild winter
    p = np.array([[200.0] * 12, [1.0] * 12, [50.0] * 12, [60.0] * 12, [80.0] * 12])
    assert classify(t, p, np.array([0.0, 25.0, 75.0, 50.0, 45.0])).tolist() == [0, 1, 4, 3, 2]


def test_clim_global_solve_compress_grid():
    from tempest.geo import clim_global as cg
    rng = np.random.default_rng(0)
    X = rng.normal(size=(3, 200, 5))
    c = rng.normal(size=(3, 5, 4))
    xtx, xty = np.einsum("pnb,pnc->pbc", X, X), np.einsum("pnb,pnk->pbk", X, X @ c)
    assert np.allclose(cg.solve(xtx, xty), c, atol=1e-4)
    low = rng.normal(size=(30, 6, 2)) @ rng.normal(size=(2, 7))          # rank 2 over the 7 columns
    low[:, 0] = rng.normal(size=(30, 7)) * 100 + 1e5                      # time-mean term: full rank, sp-sized; kept exactly
    e = cg.compress(low, n_eof=2)
    assert e["load"].shape == (30, 5, 2) and e["explained"] > 0.999 and e["m0_eof"].shape == (2, 7)
    rec = (e["load"] @ e["eof"]) * e["scale"] + e["mean"]
    assert np.allclose(rec, low[:, 1:], atol=1e-6)
    assert np.allclose(e["m0"] * e["m0_scale"] + e["m0_mean"], low[:, 0], rtol=1e-9) and np.abs(e["m0"]).max() < 10  # float16-safe
    lat, lon = np.array([10.0, -40.0, 60.0, 0.0]), np.array([20.0, 100.0, -150.0, 0.0])
    glat, glon, g = cg.to_grid(lat, lon, np.array([1.0, 2.0, 3.0, 4.0]), res=10.0)
    assert g.shape == (len(glat), len(glon)) and abs(g[list(glat).index(10.0), list(glon).index(20.0)] - 1.0) < 1e-6


def test_clim_inputs_are_the_scores_predict_expands():
    """Version 2 inputs: predict() == time-mean profile + h scores @ eof * scale + (sum of the harmonic basis) * mean, so
    the h inputs carry the seasonal / diurnal part exactly; a grid cell's own values come back at the cell centre."""
    from tempest.geo import clim_global as cg
    from tempest.geo.clim import basis
    rng = np.random.default_rng(3)
    E, K, B = cg.N_EOF, 5, basis(np.array(["2000-01-01"], "datetime64[h]"), 0.0).shape[1]
    glat, glon = np.arange(-90, 91, 30.0), np.arange(-180, 180, 30.0)
    tab = dict(lat=glat, lon=glon, n_eof=E)
    for k in ("mu", "logvar"):
        tab |= {f"{k}_grid": rng.normal(size=(len(glat), len(glon), B - 1, E)).astype(np.float16), f"{k}_eof": rng.normal(size=(E, K)),
                f"{k}_scale": rng.uniform(0.5, 2, K), f"{k}_mean": rng.normal(size=K) * 0.1,
                f"{k}_m0_grid": rng.normal(size=(len(glat), len(glon), K)).astype(np.float16),
                f"{k}_m0_mean": rng.normal(size=K), f"{k}_m0_scale": rng.uniform(0.5, 2, K),
                f"{k}_m0_eof": np.linalg.qr(rng.normal(size=(K, K)))[0][:min(E, K)]}
    lat, lon = np.array([12.3, -47.0, 60.0]), np.array([-170.0, 33.0, 120.0])          # the last one: a grid node
    t = np.array(["2003-02-01T06", "2011-07-15T18", "2020-12-31T00"], "datetime64[h]")
    x = cg.inputs(tab, lat, lon, t)
    n_m = min(E, K)
    assert x.shape == (3, 2 * (n_m + E)) and np.isfinite(x).all()
    mu, sd = cg.predict(tab, lat, lon, t)
    X = basis(t, lon)
    z0 = cg._bilinear(tab, tab["mu_m0_grid"], lat, lon)
    h = x[:, n_m:n_m + E]
    assert np.allclose(mu, z0 * tab["mu_m0_scale"] + tab["mu_m0_mean"] + (h @ tab["mu_eof"]) * tab["mu_scale"]
                       + X[:, 1:].sum(1, keepdims=True) * tab["mu_mean"], rtol=1e-4, atol=1e-3)
    assert np.allclose(z0[2], tab["mu_m0_grid"][list(glat).index(60.0), list(glon).index(120.0)].astype(np.float32))
    assert np.allclose(x[:, :n_m], z0 @ tab["mu_m0_eof"].T, atol=1e-5)
    hl = x[:, -E:]
    lv = cg._bilinear(tab, tab["logvar_m0_grid"], lat, lon) * tab["logvar_m0_scale"] + tab["logvar_m0_mean"] \
        + (hl @ tab["logvar_eof"]) * tab["logvar_scale"] + X[:, 1:].sum(1, keepdims=True) * tab["logvar_mean"]
    assert np.allclose(sd, np.exp(0.5 * lv), rtol=1e-3)
    assert len(cg.input_names()) == 4 * E
    from tempest.generator.build_global import CLIM_INPUTS
    assert CLIM_INPUTS == cg.input_names()
    from tempest.generator.build_global import sfc_inputs                          # version 3: the surface means, sp as the target's offset form
    from tempest.generator.sample import standard_pressure
    oro = np.array([0.0, 1500.0, 3000.0])
    x3 = sfc_inputs(tab, lat, lon, t, oro)
    assert x3.shape == (3, 3) and np.allclose(x3[:, [0, 2]], mu[:, -3::2], atol=1e-3)
    assert np.allclose(x3[:, 1], mu[:, -2] - standard_pressure(oro), atol=1e-2)
    tab["names"] = np.array(["u_1000", "v_1000", "u_3000", "T_10", "v_3000"])          # T54 wind inputs: predict() columns, chunked
    w = cg.wind_inputs(tab, lat, lon, t, ["cw_u_mu_1000", "cw_v_lsd_3000"], chunk=2)
    assert np.allclose(w[:, 0], mu[:, 0], atol=1e-4) and np.allclose(w[:, 1], np.log(np.maximum(sd[:, 4], 1e-3)), atol=1e-4)
    assert len(cg.wind_input_names()) == 32 and cg.wind_input_names()[0] == "cw_u_mu_1000"


def test_sp0_grid_cancels_neighbour_heights():
    # store points with rough terrain and sp = standard pressure + a smooth offset: the gridded sp minus sp0 is the offset
    from tempest.generator.build_global import sp0_grid
    from tempest.generator.sample import standard_pressure
    from tempest.geo.clim_global import _bilinear, to_grid
    rng = np.random.default_rng(0)
    plat, plon = rng.uniform(-60, 60, 3000), rng.uniform(-180, 180, 3000)
    poro = rng.uniform(0, 4000, 3000)
    off = 300.0 * np.cos(np.radians(plat))
    glat, glon, gsp = to_grid(plat, plon, standard_pressure(poro) + off, 2.0)
    tab = dict(lat=glat, lon=glon)
    q = rng.integers(0, 3000, 200)
    sp0 = sp0_grid(tab, plat, plon, poro)
    got = _bilinear(tab, gsp, plat[q], plon[q]) - _bilinear(tab, sp0, plat[q], plon[q])
    assert np.abs(got - 300.0 * np.cos(np.radians(plat[q]))).max() < 50          # smooth offset survives, heights cancel
    naive = _bilinear(tab, gsp, plat[q], plon[q]) - standard_pressure(poro[q])
    assert np.abs(naive - off[q]).max() > 5000                                     # the old form: neighbour heights leak in


def test_modef_crps_gauss_and_summary():
    from tempest.forecast.modeF_global import crps_gauss, summary
    rng = np.random.default_rng(1)
    mu, sd, y = 1.0, 2.0, 0.3
    d = rng.normal(mu, sd, 400000)
    mc = np.abs(d - y).mean() - 0.5 * np.abs(d - rng.permutation(d)).mean()
    assert abs(crps_gauss(np.array([mu]), np.array([sd]), np.array([y]))[0] - mc) < 0.01
    t = crps_gauss(torch.tensor([mu]), torch.tensor([sd]), torch.tensor([y]))
    assert abs(float(t[0]) - mc) < 0.01
    s = summary(np.ones((4, 1, 3)))
    assert s.shape == (4, 7) and (s[:, 3:6] == 0).all() and (s[:, 6] == 0).all()


def test_egpd_recovers_tail():
    from tempest.calibrate import egpd
    rng = np.random.default_rng(2)
    sigma, xi, kappa = 2.0, 0.2, 1.5
    y = egpd.ppf(rng.uniform(size=20000), sigma, xi, kappa)
    assert np.allclose(egpd.cdf(egpd.ppf(np.array([0.5, 0.99]), sigma, xi, kappa), sigma, xi, kappa), [0.5, 0.99])
    X = np.stack([np.ones_like(y), rng.normal(size=len(y))], 1)          # a covariate with no effect
    th = egpd.fit_band(y, X)
    assert abs(np.exp(th[0]) - sigma) < 0.3 and abs(th[1]) < 0.05
    assert abs(np.exp(th[-2]) - xi) < 0.06 and abs(np.exp(th[-1]) - kappa) < 0.3


def test_balloon_match_and_ridge():
    from tempest.calibrate.balloon_cov import _match, _ridge
    store = np.array(["2020-01-01T00", "2020-01-02T06", "2020-01-03T12"], "datetime64[h]")
    snd = np.array(["2020-01-01T01", "2020-01-02T00", "2020-01-03T11", "2020-01-03T14"], "datetime64[h]")
    i, j = _match(snd, store)
    assert i.tolist() == [0, 2] and j.tolist() == [0, 2]
    rng = np.random.default_rng(3)
    X = np.concatenate([np.ones((500, 1)), rng.normal(5, 3, (500, 2))], 1)
    b = _ridge(X, X @ np.array([1.0, 2.0, -0.5]), 1e-9)
    assert np.allclose(b, [1.0, 2.0, -0.5], atol=1e-4)
    assert not _ridge(X[:10], np.ones(10), 1e-3).any()                  # too few rows: no correction


def _summary_file(tmp, stem, crps, skill=0.1):
    os.makedirs(stem + "_report", exist_ok=True)
    pd.DataFrame(dict(var=list(crps), band="all", crps_clim=[c / (1 - skill) for c in crps.values()],
                      skill_unknown=skill, cov90_unknown=0.9)).to_csv(stem + "_report/summary.csv", index=False)
    return stem


def test_spatial_gates(tmp_path):
    from tempest.scoring import spatial as sp
    seen = _summary_file(tmp_path, str(tmp_path / "seen"), dict(T=1.0, u=2.0, v=2.0))
    near = _summary_file(tmp_path, str(tmp_path / "near"), dict(T=1.05, u=2.1, v=2.1))
    far = _summary_file(tmp_path, str(tmp_path / "far"), dict(T=1.2, u=2.1, v=2.1))
    assert sp.stem_crps(seen) == pytest.approx(dict(u=2.0, v=2.0, T=1.0))
    assert sp.stem_crps(str(tmp_path / "none")) is None
    x = np.arange(20.0)
    smooth = sp.seam_check(x, dict(a=0.1 * x), dict(a=0.05))
    jump = sp.seam_check(x, dict(a=np.where(x < 10, 0.0, 1.0)), dict(a=0.05))
    assert smooth.ok.all() and not jump.ok.any() and jump["at"][0] in (9.0, 10.0)
    v = sp.gate_g3([seen, seen], [near, far], [seen], [("t", smooth)], modef=(str(tmp_path / "a.csv"), str(tmp_path / "b.csv")))
    unseen_t = v[v.check.str.startswith("unseen T")].verdict.tolist()
    assert unseen_t == ["PASS", "FAIL"] and "MISSING" in v.verdict.tolist()
    g4 = sp.gate_g4([dict(fold="k0", stem=seen)], knndm_crps=1.0, block_ci=(0.9, 1.1), rot_artifact=0.01)
    assert g4.verdict.tolist() == ["FAIL", "PASS", "PASS"] and "no tail quantiles" in g4.why[0]
    lo, hi = sp.bootstrap_ci(np.r_[np.ones(50), 3 * np.ones(50)], np.repeat(np.arange(10), 10))
    assert 1.0 <= lo < 2.0 < hi <= 3.0


def test_seam_cancels_geography(monkeypatch):
    """A step the truth has too (geography) passes; a step only the model has (a seam) fails."""
    from tempest.generator import sample
    from tempest.profiles.to_heights import HEIGHTS, PROFILE
    from tempest.scoring import spatial as sp
    rng = np.random.default_rng(0)
    n, it2 = 2000, len(PROFILE) * len(HEIGHTS)
    x = rng.uniform(0, 20, n)
    truth = rng.normal(0, 1, (n, it2 + 3))
    truth[:, it2] += 280 + 3.0 * (x >= 10)                                               # a 3 K coast in the truth
    cond = np.c_[np.arange(n), x].astype(np.float32)

    class Fake:                                                                          # "model" = truth row + member noise
        def __init__(self, p):
            self.seam = "seam" in p
        def __call__(self, c):
            r = truth[c[:, 0].astype(int)] + rng.normal(0, 0.3, (len(c), truth.shape[1]))
            r[:, it2] += 1.0 * (self.seam & (c[:, 1] >= 10))
            return r
    monkeypatch.setattr(sample, "Sampler", Fake)
    ok = sp.seam(["a", "b"], cond, x, truth, m=10, boot=20)
    bad = sp.seam(["seam_a", "seam_b"], cond, x, truth, m=10, boot=20)
    assert ok.ok.all(), ok
    assert not bad.set_index("stat").ok["median_t2m"] and bad.set_index("stat")["at"]["median_t2m"] in (9.0, 11.0)


def test_generator_chi_input_matches_internal_draw():
    from tempest.generator.model import Generator
    torch.manual_seed(0)
    g = Generator(5, 7, noise_dim=8, width=16, depth=1, noise_t=dict(dims=3, nu=4)).eval()
    cond, eps = torch.randn(4, 5), torch.randn(4 * 2, 8)
    with torch.no_grad():
        torch.manual_seed(1)
        a = g(cond, 2, eps=eps)
        torch.manual_seed(1)
        chi = torch.distributions.Chi2(torch.tensor(4.0)).sample((4, 2, 3))
        b = g(cond, 2, eps=eps, chi=chi.reshape(8, 3))
    assert torch.allclose(a, b)
    plain = Generator(5, 7, noise_dim=8, width=16, depth=1).eval()
    with torch.no_grad():
        assert torch.allclose(plain(cond, 2, eps=eps), plain(cond, 2, eps=eps, chi=chi.reshape(8, 3)))   # ignored without noise_t


def test_export_onnx_step_shear():
    from tempest.export_onnx import NH, step_shear
    raw = np.zeros((2, 4 * NH))
    raw[:, 1] = 3.0                                                     # first u step
    s = step_shear(raw)
    assert s.shape == (2, NH - 1) and s[0, 0] > 0 and (s[:, 1:] == 0).all()


def test_train_balance_groups_with_profile_targets():
    """review 3: the per-variable diagnostics once shadowed the groups argument (IndexError on every G2-G4 run)."""
    from tempest.generator.train import train
    from tempest.profiles.to_heights import HEIGHTS, PROFILE
    rng = np.random.default_rng(0)
    nh, n = len(HEIGHTS), 1200
    y = rng.normal(0, 0.2, (n, 4 * nh + 3)).astype(np.float32)
    y[:, 4 * nh:] = [285.0, 85000.0, 40.0]
    cond = rng.normal(size=(n, 2)).astype(np.float32)
    for mode in ("float32", "cpu"):
        cfg = dict(width=8, depth=1, noise_dim=2, batch=64, steps=20, eval_every=10, val_years=1, linear_features=[], balance_groups=True, store_dtype=mode)
        ck = train(cond, y, np.repeat(np.arange(3), n // 3), cfg, device="cpu", log=lambda *_: None, groups=np.arange(n) % 5,
                   meta=dict(cond_names=["a", "b"], target_names=[f"{v}_{h:g}" for v in PROFILE for h in HEIGHTS] + ["t2m", "sp", "rh2m"]))
        assert ck["state"] is not None


def test_terrain_points_are_not_igra():
    from tempest.geo import points as gp
    pts = dict(lat=np.array([10.0, 10.1, 10.2, 40.0, 40.02]), lon=np.array([20.0, 20.1, 20.2, -80.0, -80.02]),
               igra=np.array(["", "T", "USM00072250", "T", "T"]))
    assert gp.is_igra(pts["igra"]).tolist() == [False, False, True, False, False]
    kept = gp.thin(pts, np.arange(5), nside=4)
    assert 2 in kept and len(set(kept) & {0, 1}) == 1 and len(set(kept) & {3, 4}) == 1   # 'T' points are thinned like lattice points
    assert gp.igra_holdout(pts, np.arange(5), frac=1.0).tolist() == [2]


def test_sampler_activate_keeps_foreign_input_lists():
    from types import SimpleNamespace
    from tempest.generator import features
    from tempest.generator.build_global import STATICS
    from tempest.generator.sample import Sampler
    before = list(features.FEATURES)
    try:
        features.set_active(features.BASE_FEATURES)
        Sampler._activate(SimpleNamespace(rh_target="rh", cond_names=list(features.BASE_FEATURES) + [f"x{i}" for i in range(179)]))   # w head
        assert features.FEATURES == features.BASE_FEATURES
        Sampler._activate(SimpleNamespace(rh_target="rh", cond_names=["lat", "lon", "lead_days", "hres_u_10"]))                    # mode F net
        assert features.FEATURES == features.BASE_FEATURES
        g = list(features.P2_FEATURES) + STATICS + ["ztrop_clim"]
        Sampler._activate(SimpleNamespace(rh_target="rh", cond_names=g))                                                           # global generator
        assert features.FEATURES == g
    finally:
        features.set_active(before)


def test_bilinear_wraps_query_into_0_360_grid():
    from tempest_weather._core import bilinear
    lat, lon = np.meshgrid([30.0, 31.0], [0.0, 90.0, 180.0, 259.0, 260.0, 270.0], indexing="ij")
    i, w = bilinear(lat.ravel(), lon.ravel(), 30.0, -100.0)
    assert lon.ravel()[i[np.argmax(w)]] == 260.0 and np.isclose(w.max(), 1.0)


def test_gate_g2_tolerance_and_gap(tmp_path):
    from tempest.scoring import spatial as sp
    d = str(tmp_path)
    _summary_file(tmp_path, d + "/pool_a_c_s0_cal2021_fair", dict(T=1.0, u=1.0), skill=0.0)   # in-sample: at climatology
    _summary_file(tmp_path, d + "/lobo_a_c_s0_cal2021_fair", dict(T=1.0, u=1.0), skill=-0.01)  # left out: 1 % worse
    _summary_file(tmp_path, d + "/lobo_b_c_s0_cal2021_fair", dict(T=1.0, u=1.0), skill=-0.3)   # left out, no pooled score
    v = sp.gate_g2([dict(box="a", stem=d + "/lobo_a_c_s0_cal2021_fair"), dict(box="b", stem=d + "/lobo_b_c_s0_cal2021_fair")])
    a, b = v.iloc[0], v.iloc[1]
    assert a.verdict == "FAIL" and "CRPSS T all" in a.why                         # the original "> 0" bar is unchanged
    assert a.verdict_tol == "FAIL" and "CRPSS" not in a.why_tol and "no tail" in a.why_tol   # only the shared tail check fails
    assert a.verdict_gap == "PASS" and a.worst_gap_vs_pool == pytest.approx(-0.01)
    assert "CRPSS T all -0.300" in b.why_tol and b.verdict_gap == "MISSING"
    assert sp._pool_stem("x/pool_a") is None


def test_clim_blend_crps_and_curve(tmp_path):
    from tempest.scoring import clim_blend as cb
    from tempest.scoring.score import crps_fair
    rng = np.random.default_rng(0)
    N, m, D = 40, 9, 5
    x, y = rng.normal(size=(N, m, D)), rng.normal(size=(N, D))
    q = np.sort(rng.normal(0.3, 2.0, size=(N, m, D)), 1)
    M = cb.band_matrix([("a", "b", np.r_[True, True, False, False, False]), ("c", "d", ~np.r_[True, True, False, False, False])])
    got = cb.blend_crps(x, q, y, M, chunk=7)
    for k, w in enumerate(cb.W_GRID):                                               # same as scoring the explicit rank blend
        ref = crps_fair(cb.blend(x, q, np.full((N, D), w)), y) @ M
        np.testing.assert_allclose(got[k], ref, atol=1e-9)
    # far rows: clim perfect (CRPS falls with w); near rows: model perfect -> w 1 out there, 0 inside the AOA
    r = np.r_[np.full(50, 0.5), np.full(50, 4.0)]
    crps = np.where((r > 1)[None, :, None], 1 - cb.W_GRID[:, None, None], cb.W_GRID[:, None, None]) * np.ones((1, 100, 2))
    rule = cb.fit_rule([(dict(r=r, crps=crps), slice(None))], ["a", "c"])
    assert rule == {"a": (0.0, 1.5), "c": (0.0, 1.5)}
    w = cb.weights(rule, r, ["a", "c"])
    assert (w[r < 1] == 0).all() and (w[r > 1] == 1).all()
    assert np.allclose(cb.rule_w(np.r_[0.5, 1.0, 1.5, 2.0, 9.0], 0.2, 2.0), [0.2, 0.2, 0.6, 1.0, 1.0])
    for coords in (False, True):   # same-partition fallback (no coordinates) and station-excluding fit
        paths = []
        for f, name in enumerate(("k0", "k1", "c0")):
            p = tmp_path / f"{name}_{coords}.npz"
            extra = dict(lat=np.full(100, 10.0 * (f % 2), np.float32), lon=np.arange(100, dtype=np.float32)) if coords else {}
            np.savez(p, r=r, crps=crps, crps_clim=np.ones((100, 2)), var=np.array(["a", "c"]), band=np.array(["b", "d"]), fold=name, **extra)
            paths.append(str(p))
        if not coords:
            with pytest.raises(SystemExit):   # c0 has no other continent fold
                cb.fit(paths)
            paths = paths[:2]
        t, rule, labels = cb.fit(paths)
        assert len(t) == 2 * len(paths) and (t.skill_blend >= t.skill_off).all() and labels == ["a|b", "c|d"]
        assert set(rule) == {"a|b", "c|d"}   # one rule per band label
        assert np.allclose(t.blend_vs_table, 1 - t.eval("(1 - skill_blend) / (1 - skill_table)"))
    # diagnostics: a fixed +2 per-station offset is all station share, with no spread error
    st = np.repeat(np.arange(10), 10).astype(np.float32)
    e = np.where(st % 2 == 0, 2.0, -2.0)[:, None] * np.ones((1, 2))
    p = tmp_path / "dg.npz"
    np.savez(p, r=r, crps=crps, crps_clim=np.ones((100, 2)), var=np.array(["a", "c"]), band=np.array(["b", "d"]), fold="k0",
             err_model=e, sd_model=np.full((100, 2), 2.0), err_clim=0 * e, err_table=e, lat=st, lon=st, elev=st, dz=st)
    dg = cb.diag([str(p)])
    assert np.allclose(dg.station_share, 1) and np.allclose(dg.spread_ratio, 1) and np.allclose(dg.bias_model, 0)


def test_clim_blend_table_quantiles():
    from tempest.geo import clim_global as cg
    from tempest.geo.clim import basis
    from tempest.generator.sample import standard_pressure
    from tempest.scoring.clim_blend import table_quantiles
    rng = np.random.default_rng(1)
    E, K, B = cg.N_EOF, len(cg.columns()), basis(np.array(["2000-01-01"], "datetime64[h]"), 0.0).shape[1]
    glat, glon = np.arange(-90, 91, 30.0), np.arange(-180, 180, 30.0)
    tab = dict(lat=glat, lon=glon, n_eof=E)
    for k in ("mu", "logvar"):
        tab |= {f"{k}_grid": (rng.normal(size=(len(glat), len(glon), B - 1, E)) * 0.01).astype(np.float16), f"{k}_eof": rng.normal(size=(E, K)),
                f"{k}_scale": np.ones(K), f"{k}_mean": np.zeros(K), f"{k}_m0_grid": np.zeros((len(glat), len(glon), K), np.float16),
                f"{k}_m0_mean": np.full(K, 280.0 if k == "mu" else 0.0), f"{k}_m0_scale": np.ones(K)}
    lat, lon, t = np.array([10.0, -50.0]), np.array([20.0, 140.0]), np.array(["2003-02-01T06", "2011-07-15T18"], "datetime64[h]")
    mu, sd = cg.predict(tab, lat, lon, t)
    flat = np.zeros((len(glat), len(glon)))
    elev = np.array([0.0, 1000.0])
    q = table_quantiles(tab, flat + 1e5, flat, lat, lon, elev, t, 21)                # table at 0 m, sp0 = 100 kPa everywhere
    assert q.shape == (2, 21, K) and (np.diff(q, axis=1) >= 0).all()
    med = q[:, 10]
    assert np.allclose(med[:, -3], mu[:, -3] - 0.0065 * elev, atol=1e-2)            # t2m: lapse to the row's height
    assert np.allclose(med[:, -2], mu[:, -2] + standard_pressure(elev) - 1e5, rtol=1e-5)
    assert np.allclose(med[:, 0], mu[:, 0], atol=1e-3) and q[..., -1].max() <= 100   # u untouched; rh2m clipped


def test_global_atmosphere_blend_and_drivers():
    import pandas as pd
    from tempest.output.global_atmosphere import GlobalAtmosphere, band_columns, blend_block
    from tempest.scoring.score import band_masks
    labels = [f"{v}|{b}" for v, b, _ in band_masks()]
    cb_ = band_columns(labels)
    assert cb_.shape == (179,) and set(cb_) == set(range(len(labels)))                # every column in one band, every band used
    rng = np.random.default_rng(0)
    x, q = rng.normal(size=(50, 179)), np.sort(rng.normal(5, 1, (50, 179)), 0)
    fl, en = np.full(len(labels), 0.3), np.full(len(labels), 2.0)
    y, w = blend_block(x, q, 0.5, fl, en, cb_)                                        # inside the AOA: the floor
    assert np.allclose(w, 0.3) and np.allclose(np.sort(y, 0), 0.7 * np.sort(x, 0) + 0.3 * q)   # rank-preserving
    y, w = blend_block(x, q, 2.5, fl, en, cb_)                                        # beyond end: the table
    assert np.allclose(w, 1) and np.allclose(np.sort(y, 0), q)
    ga = GlobalAtmosphere.__new__(GlobalAtmosphere)                                   # drivers only: no bundle needed
    ga.table = pd.DataFrame(dict(oni=[0.5, -0.2], wwv=[1.0, 2.0], qbo30=[3.0, 4.0], qbo50=[5.0, 6.0]),
                            index=pd.to_datetime(["2025-11-01", "2025-12-01"]))
    d, note = ga.drivers(pd.Timestamp("2025-12-20"), 3, rng)
    assert note == "observed" and np.allclose(d, [[-0.2, 2.0, 4.0, 6.0]] * 3)
    from tempest.ingest import indices
    if os.path.exists("data/raw/indices/oni.txt"):                                    # forecast path from records cut at 2025-12
        t = indices.load().dropna()
        ga.table = t[t.index < "2026-01-01"]
        d, note = ga.drivers(pd.Timestamp("2027-01-15"), 199, rng)
        assert note == "ridge forecast, 13 months ahead" and d.shape == (199, 4) and np.isfinite(d).all() and d[:, 0].std() > 0


def test_site_shift_pure():
    """tempest.output.site_shift: fade1500 = the regional _core.site_shift; direction, bounds and aloft behaviour of both methods."""
    from tempest.output import site_shift as ss
    from tempest_weather import _core
    assert np.array_equal(ss.H.astype(np.float32), _core.HEIGHTS)                    # the same 44 levels
    rng = np.random.default_rng(3)
    n, H = 40, ss.H
    x = np.zeros((n, 179))
    x[:, :88] = rng.normal(0, 8, (n, 88))
    x[:, 88:132] = 290 - 0.0065 * H + rng.normal(0, 2, (n, 1)) + rng.normal(0, 0.1, (n, 44))
    x[:, 132:176] = rng.uniform(1, 100, (n, 44))
    x[:, 176], x[:, 177], x[:, 178] = x[:, 88] + 0.5, 95000.0, 60.0
    dzr = rng.uniform(-700, 700, n)
    for dz in (-500.0, dzr):                                                          # V1 pinned to the regional maths
        assert np.abs(ss.apply(x.copy(), dz, "fade1500") - _core.site_shift(x.copy(), dz)).max() < 1e-5
    aloft = H >= 12000
    for m in ss.METHODS:
        lo, hi = ss.apply(x.copy(), -500.0, m), ss.apply(x.copy(), 500.0, m)          # site 500 m below / above the grid
        assert abs((lo[:, 176] - x[:, 176]).mean() - 3.25) < 0.05 and (lo[:, 177] > x[:, 177]).all()
        assert (hi[:, 176] < x[:, 176]).all() and (hi[:, 177] < x[:, 177]).all()
        assert (lo[:, 88:96] > x[:, 88:96]).mean() > 0.9 and (hi[:, 88:96] < x[:, 88:96]).mean() > 0.9
        for dz in (-1500.0, -700.0, 0.0, 700.0, 1500.0):
            y = ss.apply(x.copy(), dz, m)
            assert np.isfinite(y).all() and (y[:, 132:176] >= 0).all() and (y[:, 132:176] <= 100).all() and (y[:, 177] > 0).all()
            assert (y[:, 178] >= 0).all() and (y[:, 178] <= 100).all()
    v1 = ss.apply(x.copy(), -500.0, "fade1500")
    assert np.allclose(v1[:, 88:132][:, aloft], x[:, 88:132][:, aloft], atol=0.01)    # V1: the fade is gone by 12 km
    assert np.array_equal(v1[:, :88], x[:, :88])                                      # V1: winds unchanged
    v4 = ss.apply(x.copy(), -500.0, "reindex")                                        # V4 (default): T re-read, winds untouched
    assert np.array_equal(v4[:, :88], x[:, :88])
    v3 = ss.apply(x.copy(), -500.0, "reindex_all")                                    # V3 aloft: the same air 500 m lower
    k = int(np.flatnonzero(H == 15000)[0])
    assert np.allclose(v3[:, 88 + k], x[:, 88 + k - 1])                             # 15 km above the site = 14.5 km above the grid
    assert np.allclose(v3[:, k], x[:, k - 1]) and np.allclose(v3[:, 0], x[:, 0])      # wind re-read; held at 10 m below the grid ground
    assert np.array_equal(v3[:, 88:], v4[:, 88:])                                     # T / RH / surface identical in both
    for bad in (dict(t_below="x"), dict(wind_below="x")):
        with pytest.raises(ValueError):
            ss.reindex(x.copy(), -500.0, **bad)
    with pytest.raises(ValueError):
        ss.apply(x.copy(), 1.0, "nope")


GLOBAL_READY = os.path.isdir("models/global/bundle_v3") and os.path.isdir("data/raw/era5_static")


@pytest.mark.skipif(not GLOBAL_READY, reason="needs models/global/bundle_v3 and data/raw/era5_static")
def test_global_atmosphere_elevation(tmp_path):
    """Opt-in site elevation: None and elevation = grid ground give today's numbers; the shift moves t2m / sp the right way;
    new info keys; bad elevations refused; the CLI option writes the info into the npz."""
    import json
    from tempest.output import global_atmosphere as gm
    ga = gm.GlobalAtmosphere("models/global/bundle_v3")
    q = (28.32, -16.38, "2024-03-01 12:00", 60, 3)
    x0, i0 = ga.sample(*q)
    x1, i1 = ga.sample(*q, elevation=None)
    assert x0.tobytes() == x1.tobytes() and i0 == i1
    assert i0["elevation_m"] is None and i0["dz_m"] is None and i0["heights_above"] == "grid" and i0["site_shift"] is None
    assert i0["grid_elevation_m"] == i0["ground_m"]
    x2, i2 = ga.sample(*q, elevation=i0["ground_m"])                                  # dz = 0: nothing moves
    assert x2.tobytes() == x0.tobytes() and i2["dz_m"] == 0 and i2["heights_above"] == "site" and i2["site_shift"] is None
    x3, i3 = ga.sample(*q, elevation=117.0)                                           # Tenerife: the site ~690 m under the grid
    assert i3["ground_m"] == i0["ground_m"] and abs(i3["dz_m"] - (117.0 - i0["ground_m"])) < 1e-9
    from tempest.output.site_shift import DEFAULT
    assert i3["site_shift"] == DEFAULT
    assert (x3[:, 176] > x0[:, 176]).all() and (x3[:, 177] > x0[:, 177]).all() and "site_shift_note" not in i3
    assert np.isfinite(x3).all() and x3.dtype == np.float32 and x3.shape == x0.shape
    xf, _ = ga.sample(*q, elevation=117.0, site_shift="fade1500")
    assert np.array_equal(xf[:, :88], x0[:, :88])                                     # fade1500: winds untouched
    _, i4 = ga.sample(q[0], q[1], q[2], 5, 0, elevation=2200.0)
    assert "site_shift_note" in i4                                                    # |dz| > 1 km: flagged, not refused
    for bad in (float("nan"), float("inf"), -1000.0, 12000.0):
        with pytest.raises(ValueError):
            ga.sample(*q, elevation=bad)
    with pytest.raises(ValueError):
        ga.sample(*q, elevation=117.0, site_shift="nope")
    out = tmp_path / "g.npz"
    gm.main(["--lat", "28.32", "--lon", "-16.38", "--when", "2024-03-01 12:00", "--n", "60", "--seed", "3", "--elevation", "117", "--out", str(out)])
    z = np.load(out)
    assert json.loads(str(z["info"]))["elevation_m"] == 117.0 and np.array_equal(z["samples"], x3)
    cli = pytest.importorskip("tempest_arknet.__main__")   # the package is not on every branch
    assert cli.main(["global", "--lat", "28.32", "--lon", "-16.38", "--when", "2024-03-01 12:00", "--n", "5", "--elevation", "nan"]) == 2


@pytest.mark.skipif(not GLOBAL_READY, reason="needs models/global/bundle_v3 and data/raw/era5_static")
def test_global_atmosphere_chain():
    """H9 opt-in chain=: default draws unchanged (the pre-chain raw body); chained calls carry rho = exp(-dt / tau) and
    move members less over 6 h than independent calls; another place restarts the chain."""
    from tempest.generator.sample import standard_pressure
    from tempest.output import global_atmosphere as gm
    ga = gm.GlobalAtmosphere("models/global/bundle_v3")

    def raw_before(cond, rng):                                                        # raw as it was before noise=
        n = len(cond)
        pad = -n % ga.K
        c = np.concatenate([cond, cond[:pad]]) if pad else cond
        e = rng.standard_normal((len(c), ga.noise_dim)).astype(np.float32)
        x = (rng.chisquare(ga.nu, (len(c), ga.chi_dims)) if ga.nu else np.ones((len(c), 1))).astype(np.float32)
        out = ga.sess.run(None, {"cond": c, "eps": e, "chi": x})[0][:n]
        if ga.sp_offset is not None:
            j, ec = ga.sp_offset
            out[:, j] += standard_pressure(cond[:, ec].astype(np.float64)).astype(np.float32)
        return out
    q = (28.32, -16.38, "2021-03-01 12:00", 250, 3)
    x_new, i_new = ga.sample(*q)
    ga.raw = lambda cond, rng: raw_before(cond, rng)   # 2-arg, like rebuild_bench
    x_old, i_old = ga.sample(*q)
    del ga.raw
    assert x_new.tobytes() == x_old.tobytes() and i_new == i_old and "chain_rho" not in i_new
    c = {}
    y0, j0 = ga.sample(40.0, -100.0, "2021-07-01 00:00", 199, 1, chain=c)
    y1, j1 = ga.sample(40.0, -100.0, "2021-07-01 06:00", 199, 2, chain=c)
    z1, _ = ga.sample(40.0, -100.0, "2021-07-01 06:00", 199, 2)
    assert j0["chain_rho"] is None and abs(j1["chain_rho"] - np.exp(-6 / gm.CHAIN_TAU_H)) < 1e-12
    assert np.nanmedian(np.abs(y1 - y0).mean(0) / np.abs(z1 - y0).mean(0)) < 0.8   # members follow their own past
    assert np.isfinite(y1).all() and y1.shape == y0.shape
    _, j2 = ga.sample(10.0, -100.0, "2021-07-01 12:00", 199, 3, chain=c)
    assert j2["chain_rho"] is None and c["key"][0] == 10.0



def test_chi_step_keeps_chi2_marginal():
    """I6 opt-in chi chain (CHAIN_CHI, off by default): chi_step keeps the chi2(nu) marginal, correlates the steps,
    is the identity at rho = 1 and passes nu = 0 (no Student-t block) through."""
    pytest.importorskip("scipy")
    from tempest.output import global_atmosphere as gm
    assert gm.CHAIN_CHI is False and gm.CHAIN_CHI_TAU_H is None
    rng = np.random.default_rng(0)
    x = rng.chisquare(4, 100000).astype(np.float32)
    y = gm.GlobalAtmosphere.chi_step(x, 0.6, 4, rng)
    assert abs(y.mean() - 4) < 0.05 and abs(y.var() - 8) < 0.3 and 0.5 < np.corrcoef(x, y)[0, 1] < 0.65
    assert np.allclose(gm.GlobalAtmosphere.chi_step(x[:50], 1.0, 4, rng), x[:50], rtol=1e-3)
    assert gm.GlobalAtmosphere.chi_step(x, 0.5, 0, rng) is x


def test_chain_chi_tau(monkeypatch):
    """I6 v5 opt-in CHAIN_CHI_TAU_H: the chi chain steps with rho = exp(-dt / CHAIN_CHI_TAU_H), the eps chain keeps CHAIN_TAU_H."""
    from tempest.output import global_atmosphere as gm
    ga = gm.GlobalAtmosphere("models/global/bundle_v3")
    seen = []
    monkeypatch.setattr(gm, "CHAIN_CHI", True)
    monkeypatch.setattr(gm, "CHAIN_CHI_TAU_H", 8.0)
    monkeypatch.setattr(ga, "chi_step", lambda chi, rho, nu, rng: (seen.append(rho), chi)[1])
    c = {}
    ga.sample(40.0, -100.0, "2021-07-01 00:00", 199, 1, chain=c)
    _, j = ga.sample(40.0, -100.0, "2021-07-01 06:00", 199, 2, chain=c)
    assert seen == [float(np.exp(-6 / 8.0))] and abs(j["chain_rho"] - np.exp(-6 / gm.CHAIN_TAU_H)) < 1e-12


def test_aux_override_moves_mean_keeps_spread():
    """F2 aux_override: inside the profile range the mean lands on the profile, the spread is kept, it fades to 0 past
    AUX_TAPER_M, other columns never move; bad profiles are refused."""
    from tempest.output import global_atmosphere as gm
    from tempest.output.site_shift import H, NH
    x = np.random.default_rng(0).normal(0, 3, (400, 4 * NH + 3)).astype(np.float32)
    x[:, 2 * NH:3 * NH] += 280.0
    m = x.astype(np.float64).mean(0)
    y = gm.aux_override(x, m, {"u": ([0.0, 5000.0], [10.0, 20.0])})
    inside, far = H <= 5000, H >= 5000 + gm.AUX_TAPER_M
    assert np.allclose(y[:, :NH].mean(0)[inside], np.interp(H[inside], [0, 5000], [10, 20]), atol=1e-4)
    assert np.allclose(y[:, :NH].std(0), x[:, :NH].std(0), atol=1e-4)
    assert np.array_equal(y[:, :NH][:, far], x[:, :NH][:, far]) and np.array_equal(y[:, NH:], x[:, NH:])
    for bad in ({"RH": ([0.0], [50.0])}, {"T": ([0.0, 1000.0], [290.0])}, {"T": ([1000.0, 0.0], [290.0, 280.0])},
                {"T": ([0.0], [float("nan")])}, {"v": ([0.0], [500.0])}):
        with pytest.raises(ValueError):
            gm.aux_override(x, m, bad)


@pytest.mark.skipif(not GLOBAL_READY, reason="needs models/global/bundle_v3 and data/raw/era5_static")
def test_global_atmosphere_aux():
    """F2 opt-in aux=: default unchanged; with a T profile the 0-3 km mean of n = 199 follows it, other variables untouched."""
    from tempest.output import global_atmosphere as gm
    from tempest.output.site_shift import H, NH
    ga = gm.GlobalAtmosphere("models/global/bundle_v3")
    q = (28.32, -16.38, "2021-03-01 12:00", 199, 3)
    x0, i0 = ga.sample(*q)
    x1, i1 = ga.sample(*q, aux={"T": ([0.0, 3000.0], [295.0, 280.0])})
    assert "aux" not in i0 and i1["aux"] == ["T"] and x1.dtype == np.float32
    k = H <= 3000
    assert np.allclose(x1[:, 2 * NH:3 * NH].mean(0)[k], np.interp(H[k], [0, 3000], [295, 280]), atol=1e-3)
    assert np.array_equal(x1[:, :2 * NH], x0[:, :2 * NH]) and np.array_equal(x1[:, 3 * NH:], x0[:, 3 * NH:])


def test_balloon_ft_blend_interpolates_departures_without_seams():
    """T59a: ERA5 + balloon departure interpolated along height; constant below the lowest report, fading to 0 2 km above the top."""
    import importlib.util
    from tempest.profiles.to_heights import HEIGHTS
    spec = importlib.util.spec_from_file_location("bft", os.path.join(os.path.dirname(__file__), "..", "scripts", "global", "build_balloon_ft.py"))
    bft = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bft)
    h = np.asarray(HEIGHTS, float)
    era = np.zeros((2, len(h)), np.float32)
    obs = np.full((2, len(h)), np.nan)
    i1, i2 = int(np.searchsorted(h, 1000)), int(np.searchsorted(h, 3000))
    obs[0, i1], obs[0, i2] = 2.0, 4.0                   # departures +2 at 1 km, +4 at 3 km
    out = bft.blend(era, obs)
    assert np.allclose(out[0, :i1 + 1], 2.0)              # held below the lowest report
    assert np.allclose(out[0, i2], 4.0) and 2.0 < out[0, (i1 + i2) // 2] < 4.0
    assert np.allclose(out[0, h >= 5000], 0.0) and np.all(np.abs(np.diff(out[0])) < 2.1)   # faded to 0 by 5 km, no seam
    assert np.array_equal(out[1], era[1])                 # no reports: ERA5 unchanged
    assert "RH" in bft.MAX_DEP and "RH" not in "u,v,T".split(",")
    src = open(spec.origin, encoding="utf-8").read()
    assert 'ap.add_argument("--vars", default="u,v,T"' in src and "np.clip(mix[v], 0.0, 100.0)" in src
    cap = bft.max_h_per_var(None, 3000.0)                   # H5e: no spec -> every variable keeps --max-h (default path)
    assert cap("u") == 3000.0 and cap("RH") == 3000.0 and bft.max_h_per_var(None)("T") is None
    cap = bft.max_h_per_var("RH:5000", None)
    assert cap("RH") == 5000.0 and cap("u") is None
    with pytest.raises(SystemExit):
        bft.max_h_per_var("q:1000")
    h = np.asarray(bft.HEIGHTS, float)                     # AUD-E2: a profile linear in height moves by dz; dz = 0 is the identity
    o = np.tile(h / 1000.0, (2, 1))
    o[1, :3] = np.nan
    assert np.allclose(bft.to_grid_agl(o, np.zeros(2)), o, equal_nan=True)
    g = bft.to_grid_agl(o, np.array([300.0, -300.0]))
    ok0 = np.isfinite(g[0])
    assert np.allclose(g[0, ok0], (h[ok0] - 300.0) / 1000.0) and not np.isfinite(g[0, h < 300]).any()
    ok1 = np.isfinite(g[1])
    assert np.allclose(g[1, ok1], (h[ok1] + 300.0) / 1000.0) and ok1[0] and not ok1[-1]   # station below the grid: low levels filled, top beyond the sonde


def test_aoa_di_unique_rows_match_full_query():
    """SP1 speed-up: aoa_di queries only the distinct cond rows; output must equal the plain kd-tree query bit for bit."""
    from scipy.spatial import cKDTree
    from tempest.scoring.spatial import aoa_di
    r = np.random.default_rng(0)
    ref = r.normal(size=(500, 6))
    f = dict(mu=np.zeros(6), sd=np.ones(6), w=np.ones(6), ref=ref, dbar=0.7)
    X = np.repeat(r.normal(size=(7, 6)), [1, 5, 2, 9, 1, 3, 4], 0)
    r.shuffle(X)
    assert np.array_equal(aoa_di(f, X), cKDTree(ref).query(X)[0] / 0.7)


def test_h7_seed_split_finds_seed_disagreement():
    import importlib.util
    spec = importlib.util.spec_from_file_location("h7", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global", "h7_epistemic.py"))
    h7 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(h7)
    rng = np.random.default_rng(0)
    x = rng.standard_normal((400, 100, 3))                  # identical seeds: share ~ 0 after the noise correction
    x[:40] += np.tile(np.array([-2.0, -0.7, 0.7, 2.0]), 25)[None, :, None]   # draw j from seed j % 4: these seeds disagree
    e, sd = h7.seed_split(x, 4)
    assert e[40:].mean() < 0.02 and e[:40].mean() > 0.5 and sd.shape == (400, 3)
    crps = np.r_[np.full(40, 3.0), np.ones(360)]
    assert abs(h7.flag_ratio(e.mean(1), crps) - 3.0) < 1e-9
