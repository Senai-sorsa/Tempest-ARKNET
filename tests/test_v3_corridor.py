"""V3-20: 4D corridor (tempest_arknet.corridor), the opt-in noise= of the global sampler, the bilinear cast speedup."""
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAVE_BUNDLE = os.path.isdir(os.path.join(ROOT, "models/global/bundle_v3"))


def test_bilinear_corner_cast_matches_whole_grid_cast():
    from tempest.geo.clim_global import _bilinear
    rng = np.random.default_rng(0)
    tab = dict(lat=np.arange(-90, 91, 2.0), lon=np.arange(-180, 180, 2.0))
    g = rng.standard_normal((91, 180, 7, 3)).astype(np.float16)
    lat, lon = rng.uniform(-90, 90, 50), rng.uniform(-200, 380, 50)

    def old(tab, g, lat, lon):                      # the formula before V3-20 (whole-grid cast)
        glat, glon = tab["lat"], tab["lon"]
        res = float(glat[1] - glat[0])
        fi = (np.clip(np.asarray(lat, float), -90, 90) - glat[0]) / res
        fj = ((np.asarray(lon, float) + 180) % 360 - 180 - glon[0]) / res
        i0 = np.clip(np.floor(fi).astype(int), 0, len(glat) - 2)
        j0 = np.floor(fj).astype(int) % len(glon)
        j1 = (j0 + 1) % len(glon)
        g = g.astype(np.float32)
        tail = (1,) * (g.ndim - 2)
        a, b = (fi - i0).reshape(-1, *tail), (fj - np.floor(fj)).reshape(-1, *tail)
        return (1 - a) * ((1 - b) * g[i0, j0] + b * g[i0, j1]) + a * ((1 - b) * g[i0 + 1, j0] + b * g[i0 + 1, j1])
    assert np.array_equal(_bilinear(tab, g, lat, lon), old(tab, g, lat, lon))


def test_correlated_codes_covariance():
    from tempest_arknet.corridor import code_kernel, correlated_codes
    D = np.array([[0.0, 200.0, 600.0], [200.0, 0.0, 400.0], [600.0, 400.0, 0.0]])
    z = np.random.default_rng(1).standard_normal((3, 40000, 2))
    e, C = correlated_codes(D, np.zeros((3, 3)), z, L_km=500.0, kind="exp")
    emp = np.corrcoef(e[:, :, 0])
    assert np.allclose(emp, C, atol=0.02) and np.allclose(np.diag(C), 1.0)
    assert np.allclose(e.std(1), 1.0, atol=0.02)
    assert np.isclose(code_kernel(500.0, 500.0, "exp"), np.exp(-1)) and np.isclose(code_kernel(500.0, 500.0, "gauss"), np.exp(-1))
    with pytest.raises(ValueError):
        code_kernel(1.0, 1.0, "linear")
    _, Ct = correlated_codes(np.zeros((2, 2)), np.array([[0.0, 57.0], [57.0, 0.0]]), z[:2], L_km=500.0, tau_h=57.0)
    assert np.isclose(Ct[0, 1], np.exp(-1))                           # time factor exp(-|dt| / tau)


def test_experiment_selfcheck():
    r = subprocess.run([sys.executable, "-I", "scripts/global/v3_20_corridor.py", ROOT, "--selfcheck"], cwd=ROOT,
                       capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=ROOT))
    assert r.returncode == 0 and "selfcheck ok" in r.stdout, r.stderr


@pytest.fixture(scope="module")
def runtime():
    if not HAVE_BUNDLE:
        pytest.skip("no global bundle")
    cwd = os.getcwd()
    os.chdir(ROOT)
    from tempest_arknet.api import _global_runtime
    yield _global_runtime("models/global/bundle_v3")
    os.chdir(cwd)


def test_noise_opt_in_checks(runtime):
    g = runtime
    N = g.noise_rows(10)
    assert N == 199
    rng = np.random.default_rng(3)
    e = rng.standard_normal((N, g.noise_dim)).astype(np.float32)
    c = rng.chisquare(g.nu, (N, g.chi_dims)).astype(np.float32)
    a, _ = g.sample(40.0, -100.0, "2022-03-05 12:00", 10, 0, noise=(e, c))
    b, _ = g.sample(40.0, -100.0, "2022-03-05 12:00", 10, 5, noise=(e, c))
    assert np.array_equal(a, b)                                       # the code, not the seed, sets the members
    d0, _ = g.sample(40.0, -100.0, "2022-03-05 12:00", 10, 0)
    d1, _ = g.sample(40.0, -100.0, "2022-03-05 12:00", 10, 0, noise=None)
    assert np.array_equal(d0, d1)                                     # default unchanged
    with pytest.raises(ValueError):
        g.sample(40.0, -100.0, "2022-03-05 12:00", 10, 0, noise=(e[:5], c))
    with pytest.raises(ValueError):
        g.sample(40.0, -100.0, "2022-03-05 12:00", 10, 0, noise=(e, c), chain={})
    with pytest.raises(ValueError):
        g.sample(40.0, -100.0, "2022-03-05 12:00", 10, 0, noise=(e, -c))


def test_corridor_track(runtime):
    from tempest_arknet.corridor import COLS, Corridor
    S = 41
    lat = np.linspace(28.5, 30.5, S)                                  # ~ 330 km downrange, Cape Canaveral outward
    lon = np.linspace(-80.6, -78.0, S)
    alt = np.linspace(10.0, 120000.0, S)
    ts = np.linspace(0.0, 400.0, S)
    c = Corridor(lat, lon, alt, ts, "2023-05-01 14:00", tz="UTC", n=199, seed=4, anchor_km=100.0, runtime=runtime)
    assert len(c.sa) == int(np.ceil(c.s[-1] / 100.0)) + 1 and np.isclose(c.sa[-1], c.s[-1]) and np.allclose(np.diff(c.sa), np.diff(c.sa)[0])
    assert c.Z[-1] >= alt.max() and c.cols.shape == (len(c.sa), 7, 199, len(c.Z))
    out = c.sample()
    assert tuple(out) == COLS and out["temp"].shape == (199, S)
    for k in COLS:
        assert np.isfinite(out[k]).all(), k
    assert (out["p"] > 0).all() and (np.diff(out["p"].mean(0)) < 0).all()      # pressure falls as the track climbs
    assert ((out["rh"] >= 0) & (out["rh"] <= 100)).all()
    assert any("msis21" in q for q in c.info["quality"]) and any("balloon-trained" in q for q in c.info["quality"])
    lo = alt < 10000
    assert 180 < out["temp"][:, lo].min() and out["temp"][:, lo].max() < 330
    # at an anchor: that anchor's own column, linear in height on the grid (p, rho log-linear)
    v, _ = c._point(c.sa[1], 5100.0)
    i = int(np.searchsorted(c.Z, 5100.0)) - 1
    f = (5100.0 - c.Z[i]) / (c.Z[i + 1] - c.Z[i])
    want = c.cols[1][:, :, i] * (1 - f) + c.cols[1][:, :, i + 1] * f
    want[[1, 2]] = np.exp(want[[1, 2]])
    assert np.allclose(v, want)
    # midway between anchors: the spread is the mean anchor spread (VP), not the damped linear spread
    sm = 0.5 * (c.sa[1] + c.sa[2])
    v, _ = c._point(sm, 3000.0)
    a1, _ = c._point(c.sa[1], 3000.0)
    a2, _ = c._point(c.sa[2], 3000.0)
    for f in (0, 5, 6):                                                # temp, u, v
        assert np.isclose(v[f].var(), 0.5 * (a1[f].var() + a2[f].var()), rtol=1e-6)
    # coherence: members of neighbouring anchors share their code (corr > 0) in the troposphere
    r = np.corrcoef(c.cols[1, 0, :, 12], c.cols[2, 0, :, 12])[0, 1]
    assert r > 0.3
    nan, flag = c._point(sm, c.Z[-1] + 500.0)
    assert np.isnan(nan).all() and flag == "above-grid-top"
    t0 = time.perf_counter()
    for _ in range(50):
        c.at(29.5, -79.3, 9000.0)
    assert (time.perf_counter() - t0) / 50 < 2e-3                    # V3.2 exit gate < 1 ms; 2 ms slack for slow CI hosts


def test_corridor_ground_column_matches_generator(runtime):
    """One anchor, grid step 10 m: at the generator heights the corridor gives the generator's own members."""
    from tempest.scoring.score import HEIGHTS
    from tempest_arknet.corridor import Corridor, correlated_codes
    g = runtime
    c = Corridor([35.0], [-106.0], [6000.0], [0.0], "2022-07-01 18:00", tz="UTC", n=20, seed=2, step_m=10.0, runtime=g)
    gm = c.ground[0]
    rng = np.random.default_rng(2)
    N = g.noise_rows(20)
    z = rng.standard_normal((1, N, g.noise_dim))
    chi = rng.chisquare(g.nu, (N, g.chi_dims)).astype(np.float32)
    eps, _ = correlated_codes(np.zeros((1, 1)), np.zeros((1, 1)), z)
    x, _ = g.sample(35.0, -106.0, "2022-07-01 18:00", 20, 2, noise=(eps[0].astype(np.float32), chi))
    nh = len(HEIGHTS)
    for k in (4, 10, 20):
        alt = gm + float(HEIGHTS[k])
        if alt > 6000.0:
            continue
        v, _ = c._point(0.0, alt)
        assert np.allclose(v[0], x[:, 2 * nh + k], atol=0.05) and np.allclose(v[5], x[:, k], atol=0.05)


def test_corridor_single_point_and_errors(runtime):
    from tempest_arknet.corridor import Corridor
    c = Corridor([35.0], [-106.0], [3000.0], [0.0], "2022-07-01 18:00", tz="UTC", n=20, runtime=runtime)
    out = c.sample()
    assert out["u"].shape == (20, 1) and len(c.sa) == 1 and np.isfinite(out["temp"]).all()
    v, flag = c._point(0.0, c.ground[0] - 100.0 if c.ground[0] > 150 else 0.0)
    if c.ground[0] > 150:
        assert flag == "below-ground" and np.isfinite(v).all()
    for bad in (dict(lat=[35.0, 36.0]), dict(lat=[95.0]), dict(extension="hwm"), dict(top_m=2e6), dict(step_m=0.0)):
        kw = dict(lat=[35.0], lon=[-106.0], alt_m=[3000.0], t_s=[0.0])
        kw.update(bad)
        with pytest.raises(ValueError):
            Corridor(kw.pop("lat"), kw.pop("lon"), kw.pop("alt_m"), kw.pop("t_s"), "2022-07-01 18:00", tz="UTC", runtime=runtime, **kw)


def test_corridor_public_export():
    import tempest_arknet
    from tempest_arknet.corridor import Corridor
    assert tempest_arknet.Corridor is Corridor and "Corridor" in tempest_arknet.__all__


def test_anchor_spacing_default_and_rule():
    """V3-20c: default anchor spacing 200 km, from the sizing rule (gap at 3 % VP penalty, clipped to [25, 200])."""
    from tempest_arknet import corridor
    assert corridor.ANCHOR_KM == 200.0
    r = subprocess.run([sys.executable, "-I", "scripts/global/v3_20c_anchor_spacing.py", ROOT, "--selfcheck"], cwd=ROOT,
                       capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=ROOT))
    assert r.returncode == 0 and "selfcheck ok" in r.stdout, r.stderr


def test_gram_trajectory_mode(runtime):
    """V3-20 Earth-GRAM trajectory mode: one OUTPUT.csv row per track point, consistent with Corridor.sample()."""
    from tempest_arknet import api, gram_output as go
    from tempest_arknet.corridor import Corridor
    S = 11
    lat, lon = np.linspace(28.6, 29.6, S), np.linspace(-80.6, -77.0, S)
    alt, ts = np.linspace(10.0, 100e3, S), np.linspace(0.0, 480.0, S)
    c = Corridor(lat, lon, alt, ts, "2023-05-01 14:00", tz="UTC", n=30, seed=3, runtime=runtime)
    mc = c.monte_carlo_at(5)
    assert isinstance(mc, api.MonteCarlo) and mc.n == 30 and np.isclose(mc.mean["alt_m"], alt[5]).any()
    assert np.all(np.diff(mc.mean["alt_m"].to_numpy()) > 0) and mc.mean["alt_m"].iloc[0] == mc.site.elev_m
    tr = go.gram_trajectory(c, run=2)
    assert tuple(tr.columns) == go.GRAM_COLUMNS and len(tr) == S
    assert np.allclose(tr["ElapsedTime_s"], ts) and np.allclose(tr["Height_km"], alt / 1e3)
    smp = c.sample()
    assert np.allclose(tr["Temperature_K"], smp["temp"].mean(0), atol=1e-9)
    assert np.allclose(tr["PerturbedEWWind_ms"], smp["u"][2], atol=1e-9)
    assert np.allclose(tr["Pressure_Pa"], smp["p"].mean(0), rtol=1e-9)
    assert "trajectory-columns-vp-blended-between-anchors" in tr.attrs["flags"]
    with pytest.raises(IndexError):
        go.gram_trajectory(c, run=30)
    with pytest.raises(IndexError):
        c.monte_carlo_at(S)
    hi = Corridor(lat, lon, alt, ts, "2023-05-01 14:00", tz="UTC", n=5, seed=3, top_m=50e3, runtime=runtime)
    with pytest.raises(ValueError):
        hi.monte_carlo_at(S - 1)


def test_launch_window(runtime):
    from tempest.output.global_atmosphere import CHAIN_TAU_H
    from tempest_arknet.corridor import Corridor
    lat, lon, alt, t = np.linspace(28.5, 29.5, 5), np.linspace(-80.6, -79.0, 5), np.linspace(0, 30e3, 5), np.linspace(0, 300, 5)
    kw = dict(tz="UTC", n=40, runtime=runtime)
    one = Corridor(lat, lon, alt, t, "2023-05-01 13:00", **kw).sample()
    zero = Corridor(lat, lon, alt, t, "2023-05-01 13:00", launch_s=[0.0], **kw).sample()
    assert all(np.array_equal(one[c], zero[c]) for c in one)          # one launch at 0 == the default, bit for bit
    c = Corridor(lat, lon, alt, t, "2023-05-01 13:00", launch_s=[0.0, 3600.0, 7200.0], **kw)
    w = c.sample_window()
    assert w["temp"].shape == (3, 40, 5) and np.isfinite(w["temp"]).all()
    assert all(np.array_equal(w[k][1], c.sample(1)[k]) for k in w)
    K = len(c.sa)
    assert c.C.shape == (3 * K, 3 * K)
    assert np.allclose(c.C[0, K], np.exp(-1.0 / CHAIN_TAU_H)) and np.allclose(c.C[0, 2 * K], np.exp(-2.0 / CHAIN_TAU_H))
    mc = c.monte_carlo_at(2, launch=2)
    assert mc.info["launch"] == 2
    assert mc.time_utc - c.monte_carlo_at(2).time_utc == pd.Timedelta(hours=2)
    with pytest.raises(IndexError):
        c.sample(3)
    from tempest_arknet import gram_output as go
    tr = go.gram_trajectory(c, launch=1)
    assert len(tr) == 5 and np.allclose(tr["ElapsedTime_s"], t)
    assert np.allclose(tr["Temperature_K"], w["temp"][1].mean(0), atol=1e-9)
    with pytest.raises(ValueError):
        Corridor(lat, lon, alt, t, "2023-05-01 13:00", launch_s=[0.0, np.nan], **kw)


def test_go_window(runtime):
    from tempest_arknet.corridor import Corridor
    lat, lon, alt, t = np.linspace(28.5, 29.0, 3), np.linspace(-80.6, -80.0, 3), np.linspace(0, 12e3, 3), np.linspace(0, 120, 3)
    c = Corridor(lat, lon, alt, t, "2023-05-01 13:00", tz="UTC", n=60, runtime=runtime, launch_s=[0.0, 3600.0, 7200.0])
    w = c.sample_window()
    spd = {i: np.hypot(w["u"][i], w["v"][i]).max(1) for i in range(3)}
    lim = float(np.median(spd[0]))
    g = c.go_window(lambda x: np.hypot(x["u"], x["v"]).max(1) < lim)
    go = np.stack([spd[i] < lim for i in range(3)])
    assert np.allclose(g["p_go"], go.mean(1))
    assert np.isclose(g["p_any"], go.any(0).mean()) and np.isclose(g["p_first_go"].sum(), g["p_any"])
    assert np.isclose(g["p_go_after_scrub"][0, 1], go[1, ~go[0]].mean()) and np.isnan(g["p_go_after_scrub"][1, 0])
    assert g["p_go_after_scrub"][0, 1] < g["p_go"][1] + 1e-9          # coherent members: a scrub predicts a scrub
    with pytest.raises(ValueError):
        c.go_window(lambda x: np.ones(5, bool))


def test_v3_21b_dim_rho_and_chain(monkeypatch):
    """V3-21b opt-in CHAIN_TAU_DIM: dim_rho gives exp(-dt / tau) per dimension (fast dims use tau_fast); with it on, the
    chain's second step carries eps with that per-dimension rho; bad specs are refused; default None (scalar tau)."""
    import numpy as np
    import pytest
    from tempest.output import global_atmosphere as gm
    assert gm.CHAIN_TAU_DIM is None
    r = gm.dim_rho(6.0, 32, (150.0, 24.0, (0, 2, 3)))
    assert r.shape == (32,) and np.allclose(r[[0, 2, 3]], np.exp(-6 / 24)) and np.allclose(r[1], np.exp(-6 / 150))
    for bad in ((0.0, 24.0, (0,)), (150.0, 24.0, (32,)), (150.0, -1.0, ())):
        with pytest.raises(ValueError):
            gm.dim_rho(6.0, 32, bad)
    ga = gm.GlobalAtmosphere("models/global/bundle_v3")
    seen = {}
    raw = ga.raw
    monkeypatch.setattr(ga, "raw", lambda cond, rng, noise=None: (seen.setdefault("eps", []).append(noise[0].copy()),
                                                                  raw(cond, rng, noise))[1])
    monkeypatch.setattr(gm, "CHAIN_TAU_DIM", (150.0, 24.0, (0, 2, 3)))
    c = {}
    ga.sample(40.0, -100.0, "2021-07-01 00:00", 199, 1, chain=c)
    e0 = c["eps"].copy()
    ga.sample(40.0, -100.0, "2021-07-01 12:00", 199, 2, chain=c)
    e1 = seen["eps"][-1]
    rho = gm.dim_rho(12.0, ga.noise_dim, gm.CHAIN_TAU_DIM)
    cr = np.array([np.corrcoef(e0[:, j], e1[:, j])[0, 1] for j in range(ga.noise_dim)])
    assert np.abs(cr[[0, 2, 3]] - rho[0]).max() < 0.25 and np.abs(np.delete(cr, [0, 2, 3]) - rho[1]).mean() < 0.08
