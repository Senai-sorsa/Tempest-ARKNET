"""Global corrected forecast runtime (R5-R8): offline through the fetch= seam, export parity, gate refusal, R7 conversion."""
import json
import os
from datetime import datetime, timezone

import numpy as np
import pytest

from tempest.forecast import modeF_global as mf
from tempest.forecast import modeF_global_eval as ev
from tempest.output import global_forecast as gfm
from tempest.profiles.to_heights import PROFILE
from tests.test_modeF_global import NEEDS_STATICS, fake_rows


def om_doc(t, r, u, v, z, t2m, u10, v10, sp, level, times, run_start):
    """Raw model fields (K, %, m/s, m2/s2, Pa) per hour -> an Open-Meteo-shaped hourly doc (C, deg, m, hPa)."""
    wsd = lambda a, b: (np.hypot(a, b), np.degrees(np.arctan2(-a, -b)) % 360)
    H = {"time": list(times)}
    ws, wd = wsd(u, v)
    for k, L in enumerate(np.asarray(level, int)):
        H[f"temperature_{L}hPa"] = list(t[:, k] - 273.15)
        H[f"relative_humidity_{L}hPa"] = list(r[:, k])
        H[f"wind_speed_{L}hPa"], H[f"wind_direction_{L}hPa"] = list(ws[:, k]), list(wd[:, k])
        H[f"geopotential_height_{L}hPa"] = list(z[:, k] / 9.80665)
    ws10, wd10 = wsd(u10, v10)
    H.update(temperature_2m=list(t2m - 273.15), wind_speed_10m=list(ws10), wind_direction_10m=list(wd10),
             surface_pressure=list(sp / 100))
    return {"hourly": {k: [float(x) if not isinstance(x, str) else x for x in a] for k, a in H.items()},
            "tempest_run_start": run_start}


def test_r7_live_conversion_matches_training_rows():
    """An HRES record sent through the Open-Meteo path gives the training-row profile (R7)."""
    from tempest.geo import global_store as gs
    if not os.path.exists(os.path.join(gs.HRES, "202201.npz")):
        pytest.skip("HRES archive not on this machine")
    pts = gs.points(gs.STORE)
    h = gs.hres("202201", gs.HRES)
    m, oro = mf.hres_month(h, pts)
    lev = np.asarray(h["level"], float)
    for i, p in [(0, 10), (7, 2000), (11, 3333)]:
        fc, _ = gs.profiles(m, pts, np.array([p]), t=slice(i, i + 1), oro_m=oro[[p]])
        ref = np.concatenate([fc[k][0, 0] for k in PROFILE])
        g = lambda k: np.asarray(h[k])[i:i + 1, :, p]
        s = lambda k: np.asarray(h[k])[i:i + 1, p].astype(float)
        r = gs.q_to_rh(g("q")[:, :, None], g("t")[:, :, None], lev[None, :, None])[:, :, 0]
        doc = om_doc(g("t"), r, g("u"), g("v"), g("z"), s("t2m"), s("u10"), s("v10"), s("sp"), lev, ["x"], 0)
        got, *_ = gfm.profile_from_doc(doc, 0, pts["lat"][p], pts["lon"][p], float(oro[p]))
        assert np.abs(got - ref).max() < 1e-3


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    d = tmp_path_factory.mktemp("gf")
    r = fake_rows(3000)
    rows = d / "rows.npz"
    np.savez(rows, **r)
    ck = mf.train(r, str(d / "m.pt"), width=32, depth=1, epochs=1, device="cpu", log=lambda *_: None)
    np.savez(d / "copula.npz", C=np.tile(np.eye(mf.D, dtype=np.float32), (4, 1, 1)))
    man, g = ev.export(ck, str(d / "copula.npz"), str(rows), str(d / "b"))
    assert man["onnx_vs_torch_maxabs"] <= 1e-4 and g["onnx_parity_ok"] and g["status"] == "pending"
    with pytest.raises(SystemExit):
        ev.export(ck, str(d / "copula.npz"), str(rows), str(d / "b"))        # never overwrites
    return d / "b"


def fake_doc(run_start):
    """A plausible standard-atmosphere column for 3 hours of 2026-12-03."""
    lev = np.array([1000, 925, 850, 700, 600, 500, 400, 300, 250, 200, 150, 100, 50], float)
    zm = 44330.8 * (1 - (lev / 1013.25) ** 0.190263)
    t = np.maximum(288.15 - 0.0065 * zm, 216.65)
    n = 3
    tile = lambda a: np.tile(a, (n, 1))
    return om_doc(tile(t), tile(np.full(13, 50.0)), tile(np.full(13, 5.0)), tile(np.full(13, -3.0)), tile(zm * 9.80665),
                  np.full(n, 287.0), np.full(n, 3.0), np.full(n, 1.0), np.full(n, 101000.0), lev,
                  ["2026-12-03T17:00", "2026-12-03T18:00", "2026-12-03T19:00"], run_start)


@NEEDS_STATICS
def test_runtime_offline(bundle, tmp_path, monkeypatch):
    monkeypatch.setattr(gfm, "CACHE", tmp_path / "cache")
    start = int(datetime(2026, 12, 1, 0, tzinfo=timezone.utc).timestamp())
    calls = []

    def fetch(lat, lon, day, elev):
        calls.append(day)
        return fake_doc(start)

    gf = gfm.GlobalForecast(str(bundle))
    now = datetime(2026, 12, 1, 7)
    x, info = gf.sample(35.0, 20.0, "2026-12-03T18:10", n=64, seed=3, now=now, fetch=fetch)
    assert x.shape == (64, mf.D + 3) and np.isfinite(x).all()
    assert info["lead_h"] == 66 and info["gate_status"] == "pending" and "gate-pending" in info["quality"]
    rh = PROFILE.index("RH") * gfm.NH
    assert (x[:, rh:rh + gfm.NH] >= 0).all() and (x[:, rh:rh + gfm.NH] <= 100).all() and (x[:, -1] <= 100).all()
    x2, _ = gf.sample(35.0, 20.0, "2026-12-03T18:10", n=64, seed=3, now=now, fetch=fetch)
    assert np.array_equal(x, x2) and calls == ["2026-12-03"]                          # same seed same draws; 6-h cache hit

    def down(*_):
        raise OSError("offline")
    _, info3 = gf.sample(35.0, 20.0, "2026-12-03T18", n=8, now=datetime(2026, 12, 1, 13), fetch=down)
    assert any(q.startswith("fetch-failed-using-cached-run") for q in info3["quality"])
    with pytest.raises(LookupError):
        gf.sample(35.0, 20.0, "2026-12-03T21", n=8, now=now, fetch=fetch)               # hour not in the doc
    with pytest.raises(RuntimeError):
        gf.sample(36.0, 20.0, "2026-12-03T18", n=8, now=now, fetch=down)                # no cache for that place
    with pytest.raises(ValueError, match="high ground"):
        gf.sample(-75.0, 123.0, "2026-12-03T18", n=8, now=now, fetch=fetch)             # Antarctic plateau: 50 hPa below the top


def test_failed_gate_refused(bundle, tmp_path):
    import shutil
    b = tmp_path / "b"
    shutil.copytree(bundle, b)
    g = json.load(open(b / "gates.json"))
    g["status"] = "fail"
    json.dump(g, open(b / "gates.json", "w"))
    with pytest.raises(SystemExit):
        gfm.GlobalForecast(str(b))
    assert gfm.GlobalForecast(str(b), override=True).status == "fail"


def test_br12_ratio100_binned_by_stability():
    """BR12 opt-in: lapse column -> 1.14, inversion column -> 1.48; default levels_to_store stays 1.4 x 10 m."""
    lev = np.array([1000.0, 975.0, 950.0, 925.0])
    zm = np.array([100.0, 320.0, 540.0, 770.0]) * 9.80665                      # geopotential, ground at 0 m
    z = np.broadcast_to(zm[None, :, None], (1, 4, 2)).copy()
    t = np.stack([290.0 - 0.0065 * zm / 9.80665, 280.0 + 0.02 * zm / 9.80665], -1)[None]   # col 0 lapse, col 1 inversion
    sfc = {"u10": np.full((1, 2), 5.0), "v10": np.zeros((1, 2)), "t2m": np.array([[290.0, 280.0]]), "sp": np.full((1, 2), 1e5)}
    uv, r = np.ones((1, 4, 2)), np.full((1, 4, 2), 50.0)
    oro = np.zeros(2)
    m0 = mf.levels_to_store(lev, uv, uv, t, r, z, sfc, oro)
    assert np.array_equal(m0["u100"], mf.RATIO_100M * sfc["u10"])
    m1 = mf.levels_to_store(lev, uv, uv, t, r, z, sfc, oro, ratio100_mode="binned")
    assert np.allclose(m1["u100"][0], 5.0 * np.array([1.14, 1.48]))
    for k in ("u", "v", "t", "z", "d2m"):
        assert np.array_equal(m0[k], m1[k])


def test_rk2c_bundle_rep_sd_widens_sd_only(bundle, tmp_path):
    import shutil
    b = tmp_path / "b"
    shutil.copytree(bundle, b)
    gf0 = gfm.GlobalForecast(str(bundle))
    assert gf0.rep_sd is None                                                           # default bundle: off
    with np.load(b / "tables.npz") as t:
        tab = {k: t[k] for k in t.files}
    np.savez(b / "tables.npz", rep_sd=np.full(mf.D, 0.5, np.float32), **tab)
    gf = gfm.GlobalForecast(str(b))
    fc = np.linspace(-5, 30, mf.D).astype(np.float32)
    mu0, sd0 = gf0.correct(fc, 35.0, 20.0, 100.0, np.datetime64("2023-06-01T12"), 48.0)
    mu, sd = gf.correct(fc, 35.0, 20.0, 100.0, np.datetime64("2023-06-01T12"), 48.0)
    assert np.array_equal(mu, mu0) and np.allclose(sd, np.sqrt(sd0 ** 2 + 0.25), rtol=1e-5)


def test_cmp_bundle_rep_bias_shifts_mu_only(bundle, tmp_path):
    """CMP 2026-12-13 (opt-in): a rep_bias table shifts mu by it, sd unchanged; bundles without it unchanged."""
    import shutil
    b = tmp_path / "b"
    shutil.copytree(bundle, b)
    gf0 = gfm.GlobalForecast(str(bundle))
    assert gf0.rep_bias is None
    with np.load(b / "tables.npz") as t:
        tab = {k: t[k] for k in t.files}
    rb = np.linspace(-1, 1, mf.D).astype(np.float32)
    np.savez(b / "tables.npz", rep_bias=rb, rep_sd=np.full(mf.D, 0.5, np.float32), **tab)
    gf = gfm.GlobalForecast(str(b))
    fc = np.linspace(-5, 30, mf.D).astype(np.float32)
    a = (fc, 35.0, 20.0, 100.0, np.datetime64("2023-06-01T12"), 48.0)
    mu0, sd0 = gf0.correct(*a)
    mu, sd = gf.correct(*a)
    assert np.allclose(mu, mu0 + rb, atol=1e-6) and np.allclose(sd, np.sqrt(sd0 ** 2 + 0.25), rtol=1e-5)


def test_cmp_modeF_v2_rep_bundle_matches_tables():
    """The opt-in modeF_v2_rep bundle = modeF_v2 nets + the RK2 2016-2021 rep_bias / rep_sd (as the CMP V2base arm)."""
    import os
    if not os.path.isdir("models/global/modeF_v2_rep"):
        pytest.skip("modeF_v2_rep not built")
    with np.load("models/global/modeF_v2_rep/tables.npz") as t, np.load("models/global/modeF_v2/tables.npz") as t0:
        assert all(np.array_equal(t[k], t0[k]) for k in t0.files)
        rs = np.load("data/kit/rebuild/rk2/rep_sd_2016_2021_uvtrh.npz")["rep_sd"].reshape(-1)
        rb = np.load("data/kit/rebuild/rk2/rep_bias_2016_2021_uvtrh.npz")["rep_bias"].reshape(-1)
        assert np.allclose(t["rep_sd"], rs) and np.allclose(t["rep_bias"], rb) and t["rep_sd"].shape == (mf.D,)


def test_0nw_conv_export_and_seed_ensemble_bundle(tmp_path):
    """0nw (opt-in): a B1 conv net exports with ONNX parity, and a 2-member bundle moment-matches the members (as mf_seed_ens)."""
    r = fake_rows(3000)
    rows = tmp_path / "rows.npz"
    np.savez(rows, **r)
    np.savez(tmp_path / "copula.npz", C=np.tile(np.eye(mf.D, dtype=np.float32), (4, 1, 1)))
    cks = [mf.train(r, str(tmp_path / f"c{s}.pt"), width=32, depth=1, epochs=1, device="cpu", seed=s, conv=4, log=lambda *_: None)
           for s in (0, 1)]
    man, g = ev.export(cks[0], str(tmp_path / "copula.npz"), str(rows), str(tmp_path / "b0"))
    assert man["net"]["conv"] == 4 and "members" not in man and g["onnx_parity_ok"]
    ev.export(cks[1], str(tmp_path / "copula.npz"), str(rows), str(tmp_path / "b1"))
    man, g = ev.export(cks[0], str(tmp_path / "copula.npz"), str(rows), str(tmp_path / "be"), members=[cks[1]])
    assert man["members"] == ["corrector_m1.onnx"] and g["onnx_parity_ok"]
    fc = np.linspace(-5, 30, mf.D).astype(np.float32)
    a = (35.0, 20.0, 100.0, np.datetime64("2023-06-01T12"), 48.0)
    (m0, s0), (m1, s1) = (gfm.GlobalForecast(str(tmp_path / b), override=True).correct(fc, *a) for b in ("b0", "b1"))
    me, se = gfm.GlobalForecast(str(tmp_path / "be"), override=True).correct(fc, *a)
    assert np.allclose(me, (m0 + m1) / 2, atol=1e-5)
    assert np.allclose(se, np.sqrt((s0 ** 2 + s1 ** 2) / 2 + ((m0 - m1) / 2) ** 2), rtol=1e-5)
    bad = dict(cks[1], xm=cks[1]["xm"] + 1)
    with pytest.raises(SystemExit):
        ev.export(cks[0], str(tmp_path / "copula.npz"), str(rows), str(tmp_path / "bx"), members=[bad])   # other scaling refused


def _fake_clim(K, last=2020):
    """Small clim_global table (the layout of test_global_stages) with K columns, fitted on years <= last."""
    from tempest.geo import clim_global as cg
    from tempest.geo.clim import basis
    rng = np.random.default_rng(5)
    E, B = cg.N_EOF, basis(np.array(["2000-01-01"], "datetime64[h]"), 0.0).shape[1]
    glat, glon = np.arange(-90, 91, 30.0), np.arange(-180, 180, 30.0)
    tab = dict(lat=glat, lon=glon, n_eof=E, last=last)
    for k in ("mu", "logvar"):
        tab |= {f"{k}_grid": rng.normal(size=(len(glat), len(glon), B - 1, E)).astype(np.float16), f"{k}_eof": rng.normal(size=(E, K)) * 0.1,
                f"{k}_scale": rng.uniform(0.5, 2, K), f"{k}_mean": rng.normal(size=K) * 0.1,
                f"{k}_m0_grid": rng.normal(size=(len(glat), len(glon), K)).astype(np.float16),
                f"{k}_m0_mean": rng.normal(size=K) * 0.1, f"{k}_m0_scale": rng.uniform(0.5, 2, K),
                f"{k}_m0_eof": np.linalg.qr(rng.normal(size=(K, K)))[0][:min(E, K)]}
    return tab


def test_0nx_mix_bundle_arms_and_draw(tmp_path, monkeypatch):
    """0nx (opt-in): a D5 mix bundle (net + member + clim arm q) exports with ONNX parity, arms() equals torch predict() per arm,
    and sample() with all weight on one arm draws that arm's Gaussian (the no-mix path); refusals for a bad q / bad w."""
    r = fake_rows(3000)
    rows = tmp_path / "rows.npz"
    np.savez(rows, **r)
    np.savez(tmp_path / "copula.npz", C=np.tile(np.eye(mf.D, dtype=np.float32), (4, 1, 1)))
    tab = _fake_clim(mf.D + 3)
    np.savez(tmp_path / "clim.npz", **tab)
    kw = dict(width=32, depth=1, epochs=1, device="cpu", log=lambda *_: None)
    p, s_ = (mf.train(r, str(tmp_path / f"p{k}.pt"), seed=k, **kw) for k in (0, 1))
    q = mf.train(r, str(tmp_path / "q.pt"), clim=tab, seed=2, **kw)
    cp, cl = str(tmp_path / "copula.npz"), str(tmp_path / "clim.npz")
    w = np.zeros((3, mf.D)); w[2, :mf.D // 2] = 1; w[0, mf.D // 2:] = 0.5; w[1, mf.D // 2:] = 0.5
    man, g = ev.export(p, cp, str(rows), str(tmp_path / "bm"), members=[s_], mix=dict(q=q, w=w, clim=cl))
    assert man["mix"]["arms"] == ["corrector.onnx", "corrector_m1.onnx", "corrector_q.onnx"] and g["onnx_parity_ok"]
    G = gfm.GlobalForecast(str(tmp_path / "bm"), override=True)
    fc = np.linspace(-5, 30, mf.D).astype(np.float32)
    a = (35.0, 20.0, 100.0, np.datetime64("2023-06-01T12"), 48.0)
    rr = dict(fc=fc[None], lat=np.array([a[0]]), lon=np.array([a[1]]), oro=np.array([a[2]]), valid=np.array([a[3]]), lead_h=np.array([a[4]]))
    for (mu, sd), ck, cli in zip(G.arms(fc, *a), (p, s_, q), (None, None, tab)):
        m0, s0 = mf.predict(ck, mf.inputs(rr, clim=cli))
        assert np.allclose(mu, m0[0], atol=1e-4) and np.allclose(sd, s0[0], rtol=1e-4)
    assert np.allclose(G.correct(fc, *a)[0], gfm.GlobalForecast(str(tmp_path / "bm"), override=True).correct(fc, *a)[0])
    w1 = np.zeros((3, mf.D)); w1[2] = 1
    ev.export(p, cp, str(tmp_path / "rows.npz"), str(tmp_path / "bq"), members=[s_], mix=dict(q=q, w=w1, clim=cl))
    Gq = gfm.GlobalForecast(str(tmp_path / "bq"), override=True)
    arms = Gq.arms(fc, *a)
    z = np.random.default_rng(0).standard_normal((1, 50, mf.D))
    d = mf.mix_draw([(m_[None], s_[None]) for m_, s_ in arms], w1, m=50, seed=1, z=z)[0]
    assert np.allclose(d, arms[2][0] + arms[2][1] * z[0], atol=1e-4)      # all weight on q = q's Gaussian
    with pytest.raises(SystemExit):
        ev.export(p, cp, str(rows), str(tmp_path / "b1"), mix=dict(q=p, w=w[:2], clim=cl))      # q without --clim
    with pytest.raises(SystemExit):
        ev.export(p, cp, str(rows), str(tmp_path / "b2"), members=[s_], mix=dict(q=q, w=w * 2, clim=cl))   # columns not summing to 1
    np.savez(tmp_path / "clim_late.npz", **_fake_clim(mf.D + 3, last=2022))
    with pytest.raises((SystemExit, ValueError)):
        ev.export(p, cp, str(rows), str(tmp_path / "b3"), members=[s_], mix=dict(q=q, w=w, clim=str(tmp_path / "clim_late.npz")))
    wl = np.stack([w, w])
    with pytest.raises(SystemExit):   # 0ny: lead bands must end at >= 240 h
        ev.export(p, cp, str(rows), str(tmp_path / "b4"), members=[s_], mix=dict(q=q, w=wl, clim=cl, lead_hi=[48, 200]))
    with pytest.raises(SystemExit):   # 0ny: w must carry the lead axis
        ev.export(p, cp, str(rows), str(tmp_path / "b5"), members=[s_], mix=dict(q=q, w=w, clim=cl, lead_hi=[48, 240]))
    assert not any(os.path.exists(tmp_path / b) for b in ("b1", "b2", "b3", "b4", "b5"))   # refusals write nothing


@NEEDS_STATICS
def test_0nx_mix_bundle_sample_end_to_end(tmp_path, monkeypatch):
    """0nx: sample() on a mix bundle draws, seeded and repeatable, flags modeF-mix-d5; a plain bundle has no such flag."""
    monkeypatch.setattr(gfm, "CACHE", tmp_path / "cache")
    r = fake_rows(3000)
    np.savez(tmp_path / "rows.npz", **r)
    np.savez(tmp_path / "copula.npz", C=np.tile(np.eye(mf.D, dtype=np.float32), (4, 1, 1)))
    tab = _fake_clim(mf.D + 3)
    np.savez(tmp_path / "clim.npz", **tab)
    kw = dict(width=32, depth=1, epochs=1, device="cpu", log=lambda *_: None)
    p, q = mf.train(r, str(tmp_path / "p.pt"), seed=0, **kw), mf.train(r, str(tmp_path / "q.pt"), clim=tab, seed=2, **kw)
    w = np.full((2, mf.D), 0.5)
    ev.export(p, str(tmp_path / "copula.npz"), str(tmp_path / "rows.npz"), str(tmp_path / "bm"), mix=dict(q=q, w=w, clim=str(tmp_path / "clim.npz")))
    start = int(datetime(2026, 12, 1, 0, tzinfo=timezone.utc).timestamp())
    gf = gfm.GlobalForecast(str(tmp_path / "bm"), override=True)
    now = datetime(2026, 12, 1, 7)
    x, info = gf.sample(35.0, 20.0, "2026-12-03T18:10", n=64, seed=3, now=now, fetch=lambda *_: fake_doc(start))
    x2, _ = gf.sample(35.0, 20.0, "2026-12-03T18:10", n=64, seed=3, now=now, fetch=lambda *_: fake_doc(start))
    assert x.shape == (64, mf.D + 3) and np.isfinite(x).all() and np.array_equal(x, x2) and "modeF-mix-d5" in info["quality"]
    assert gfm.MIX_COUPLED is True and "modeF-mix-d1-coupled" in info["quality"]   # 0o9 default: D1 coupled arm picks
    monkeypatch.setattr(gfm, "MIX_COUPLED", False)
    xi, ii = gf.sample(35.0, 20.0, "2026-12-03T18:10", n=64, seed=3, now=now, fetch=lambda *_: fake_doc(start))
    assert "modeF-mix-d1-coupled" not in ii["quality"] and not np.array_equal(xi, x)
    monkeypatch.setattr(gfm, "MIX_COUPLED", True)
    # 0ny lead-banded weights: band <= 48 h all on q, band <= 240 h all on P -> the ~66 h draw equals the plain (P-only) bundle's
    wl = np.zeros((2, 2, mf.D)); wl[0, 1] = 1; wl[1, 0] = 1
    ev.export(p, str(tmp_path / "copula.npz"), str(tmp_path / "rows.npz"), str(tmp_path / "bl"), mix=dict(q=q, w=wl, clim=str(tmp_path / "clim.npz"), lead_hi=[48, 240]))
    ev.export(p, str(tmp_path / "copula.npz"), str(tmp_path / "rows.npz"), str(tmp_path / "bp"))
    xl, il = gfm.GlobalForecast(str(tmp_path / "bl"), override=True).sample(35.0, 20.0, "2026-12-03T18:10", n=64, seed=3, now=now, fetch=lambda *_: fake_doc(start))
    xp, _ = gfm.GlobalForecast(str(tmp_path / "bp"), override=True).sample(35.0, 20.0, "2026-12-03T18:10", n=64, seed=3, now=now, fetch=lambda *_: fake_doc(start))
    assert "modeF-mix-d5" in il["quality"] and np.allclose(xl, xp, atol=1e-3)


def test_freeze_rh_convention_and_forecast_default(tmp_path):
    """freeze 2026-12-12: fix_rh rows -> manifest rh = fix_rh -> the runtime builds d2m from a liquid RH (r_mixed); legacy rows
    keep the old manifest and r_mixed False; the public forecast default is models/global/modeF_v2_rep since 0or (modeF_v2 fix_rh rec_ens2 nets, no D5 mix: 0og, + rep tables)."""
    import json
    import os
    from tempest_arknet import api
    r = fake_rows(2000)
    np.savez(tmp_path / "copula.npz", C=np.tile(np.eye(mf.D, dtype=np.float32), (4, 1, 1)))
    ck = mf.train(r, str(tmp_path / "c.pt"), width=16, depth=1, epochs=1, device="cpu", seed=0, log=lambda *_: None)
    for name, flag in (("legacy", None), ("fixrh", True)):
        rows = tmp_path / f"rows_{name}.npz"
        np.savez(rows, **(r if flag is None else dict(r, fix_rh=np.array(True))))
        man, _ = ev.export(ck, str(tmp_path / "copula.npz"), str(rows), str(tmp_path / name))
        assert man.get("rh") == (None if flag is None else "fix_rh")
        assert gfm.GlobalForecast(str(tmp_path / name), override=True).r_mixed is bool(flag)
    assert api.FORECAST_BUNDLE == "models/global/modeF_v2_rep"
    b = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), api.FORECAST_BUNDLE)
    if os.path.isdir(b):   # bundle files are not in git: checked where present
        m = json.load(open(os.path.join(b, "manifest.json")))
        assert m["rh"] == "fix_rh" and m["members"] == ["corrector_m1.onnx"] and "mix" not in m
        assert json.load(open(os.path.join(b, "gates.json")))["status"] == "pass"
        with np.load(os.path.join(b, "tables.npz")) as t:   # 0or: the served default carries the evaluated rep tables
            assert "rep_bias" in t.files and "rep_sd" in t.files
