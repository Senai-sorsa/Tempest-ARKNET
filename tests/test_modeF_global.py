"""Global mode F evaluation: baselines, scores and the test-year guard on synthetic rows."""
import os
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

from tempest.forecast import modeF_global as mf
from tempest.forecast import modeF_global_eval as ev


def fake_rows(n=6000, seed=0):
    rng = np.random.default_rng(seed)
    year = rng.integers(2016, 2022, n)
    valid = (np.array([f"{y}-01-01" for y in year], "datetime64[h]") + rng.integers(0, 8000, n).astype("timedelta64[h]"))
    lead = (np.arange(n) % 11) * 24
    lat, lon = rng.uniform(-80, 80, n), rng.uniform(-180, 180, n)
    fc = rng.normal(0, 5, (n, mf.D)).astype(np.float32)
    bias = np.where(np.abs(lat) < 23.5, 1.0, -1.0)[:, None]                      # a zone-dependent bias B3 can learn
    obs = (fc + bias + rng.normal(0, 1 + lead[:, None] / 120, (n, mf.D))).astype(np.float32)
    return dict(fc=fc, obs=obs, lead_h=lead.astype(np.int16), valid=valid, lat=lat, lon=lon,
                oro=rng.uniform(0, 2000, n), year=year)


NEEDS_STATICS = pytest.mark.skipif(not os.path.exists("data/raw/era5_static/era5_invariants.npz"), reason="ERA5 statics not on disk")


@NEEDS_STATICS
def test_baselines_and_crps():
    r = fake_rows()
    tab = ev.fit_baselines(r)
    assert tab["b2_sd"].shape == (11, mf.D) and tab["b3_mu"].shape == (11, 3, mf.D)
    assert abs(tab["b3_mu"][1, 0].mean() - 1) < 0.1 and abs(tab["b3_mu"][1, 1].mean() + 1) < 0.1
    m = ev.meta(r)
    y = r["obs"] - r["fc"]
    c2 = mf.crps_gauss(*ev.baseline_params(tab, m, "B2"), y).mean()
    c3 = mf.crps_gauss(*ev.baseline_params(tab, m, "B3"), y).mean()
    assert c3 < c2                                                                # the bias is learnable
    # ensemble CRPS of many Gaussian draws matches the closed form
    rng = np.random.default_rng(1)
    yy = rng.normal(0, 1, (200, mf.D)).astype(np.float32)
    x = rng.normal(0.3, 1.5, (200, 2000, mf.D)).astype(np.float32)[:, :, :4]
    ce = ev.crps_ens(x, yy[:, :4]).mean()
    cg = mf.crps_gauss(np.full((200, 4), 0.3), np.full((200, 4), 1.5), yy[:, :4]).mean()
    assert abs(ce - cg) < 0.02


def test_correlated_normals_and_boot():
    rng = np.random.default_rng(0)
    C = np.tile(np.eye(mf.D, dtype=np.float32), (4, 1, 1))
    C[:, 0, 1] = C[:, 1, 0] = 0.8
    z = ev.correlated_normals(C, np.zeros(400, int), 50, rng).reshape(-1, mf.D)
    assert abs(np.corrcoef(z[:, 0], z[:, 1])[0, 1] - 0.8) < 0.05
    d = rng.normal(-0.1, 1, 5000)
    mean, lo, hi = ev.boot_diff(d, rng.integers(0, 100, 5000), rng, nb=500)
    assert lo < mean < hi and hi - lo < 0.2


@NEEDS_STATICS
def test_evaluate_end_to_end(tmp_path):
    r = fake_rows()
    ck = mf.train(r, str(tmp_path / "m.pt"), width=32, depth=1, epochs=2, device="cpu", log=lambda *_: None, cosine=True)
    assert ck["cosine"]
    df = ev.evaluate(r, ck, (2021, 2021), str(tmp_path / "e"), copula=True, log=lambda *_: None)
    assert {"crps_F", "crps_B2", "crps_B3", "lo_vs_B3"} <= set(df.columns)
    assert set(df.band) == {"all", *ev.BANDS}
    for f in ("scores.csv", "calibration.csv", "shear.csv", "copula.npz"):
        assert os.path.exists(tmp_path / "e" / f)
    sh = pd.read_csv(tmp_path / "e" / "shear.csv")
    assert set(sh.method) == {"F_indep", "F_copula", "B2_corr"}


def test_test_year_needs_confirm(tmp_path):
    p = subprocess.run([sys.executable, "-m", "tempest.forecast.modeF_global_eval", "eval", "--rows", "x.npz", "--model", "x.pt",
                        "--out", str(tmp_path), "--years", "2022", "2022"], capture_output=True, text=True)
    assert p.returncode != 0 and "confirm-test" in p.stderr
    p = subprocess.run([sys.executable, "-m", "tempest.forecast.modeF_global_eval", "eval", "--rows", "x.npz", "--model", "x.pt",
                        "--out", str(tmp_path), "--years", "2026", "2026", "--confirm-test"], capture_output=True, text=True)
    assert p.returncode != 0 and "2026" in p.stderr


def test_dropout_checkpoint_reloads(tmp_path):
    r = fake_rows(2000)
    ck = mf.train(r, str(tmp_path / "d.pt"), width=16, depth=2, epochs=1, device="cpu", log=lambda *_: None, dropout=0.1, wd=1e-3)
    assert ck["dropout"] == 0.1 and ck["wd"] == 1e-3
    mu, sd = mf.predict(ck, mf.inputs(r)[:50])
    mu2, _ = mf.predict(ck, mf.inputs(r)[:50])
    assert np.isfinite(mu).all() and (sd > 0).all() and np.array_equal(mu, mu2)     # eval mode: dropout off


def test_t41_nll_weight_widens_and_off_is_default(tmp_path):
    r = fake_rows(2000)
    kw = dict(width=16, depth=1, epochs=2, device="cpu", log=lambda *_: None, seed=3)
    a = mf.train(r, str(tmp_path / "a.pt"), **kw)
    b = mf.train(r, str(tmp_path / "b.pt"), **kw, nll_weight=0.0)
    c = mf.train(r, str(tmp_path / "c.pt"), **kw, nll_weight=0.5)
    assert all(np.array_equal(a["state"][k], b["state"][k]) for k in a["state"]) and a["nll_weight"] == 0.0
    _, sd = mf.predict(c, mf.inputs(r)[:50])
    assert c["nll_weight"] == 0.5 and np.isfinite(sd).all() and (sd > 0).all()


def test_t57c_lead_gate_limits_and_guard():
    """g -> 0 gives the plain net, g -> 1 gives the clim prior residual (standardised); the gate refuses inputs without clim."""
    import torch
    D, n = mf.D, 50
    rng = np.random.default_rng(0)
    xm, xs, ys = rng.normal(0, 1, 8 + 4 * D).astype(np.float32), rng.uniform(.5, 2, 8 + 4 * D).astype(np.float32), rng.uniform(.5, 2, D).astype(np.float32)
    net = mf._net(8 + 4 * D, 16, 2, gate=dict(xm=xm, xs=xs, ys=ys))
    xn = torch.as_tensor(rng.normal(0, 1, (n, 8 + 4 * D)).astype(np.float32))
    x = xn * torch.as_tensor(xs) + torch.as_tensor(xm)
    with torch.no_grad():
        net.a.fill_(-50.0)
        assert torch.allclose(net(xn), net.net(xn))
        net.a.fill_(50.0)
        o = net(xn)
    assert torch.allclose(o[:, :D], (x[:, 8 + 2 * D:8 + 3 * D] - x[:, 7:7 + D]) / torch.as_tensor(ys), atol=1e-5)
    assert torch.allclose(o[:, D:], x[:, 8 + 3 * D:8 + 4 * D] - torch.log(torch.as_tensor(ys)), atol=1e-5)
    with pytest.raises(ValueError):
        mf._net(8 + 2 * D, 16, 2, gate=dict(xm=xm[:8 + 2 * D], xs=xs[:8 + 2 * D], ys=ys))
    with pytest.raises(ValueError):
        mf.train(fake_rows(600), "unused.pt", clim=None, epochs=1, lead_gate=True)


def test_br13_lag_rows_and_two_member_train(tmp_path, monkeypatch):
    """BR13 opt-in: rows(lag=True) adds the previous run (start - 12 h, lead + 12 h, same points) without changing any
    other key; a lag checkpoint trains / scores on two members and is flagged; default rows / checkpoints carry no lag."""
    from tempest.geo import global_store as gs
    P, nh = 5, len(mf.HEIGHTS)
    S = np.array(["2016-01-01T00", "2016-01-01T00", "2016-01-01T12", "2016-01-01T12", "2016-01-02T00"], "datetime64[h]")
    L = np.array([12, 24, 12, 24, 12])
    F = np.random.default_rng(0).normal(0, 1, (len(S), P, mf.D)).astype(np.float32)
    pts = dict(lat=np.linspace(-40, 40, P), lon=np.linspace(0, 100, P))
    for d in ("h", "e"):
        (tmp_path / d).mkdir()
    np.savez(tmp_path / "h" / "points.npz", **pts)
    (tmp_path / "h" / "201601.npz").write_bytes(b"")
    (tmp_path / "e" / "2016-01.npz").write_bytes(b"")
    monkeypatch.setattr(gs, "points", lambda *_: pts)
    monkeypatch.setattr(gs, "hres", lambda *_: dict(start=S, lead_h=L, valid=S + L.astype("timedelta64[h]")))
    monkeypatch.setattr(gs, "month", lambda *a, **k: dict(valid_time=np.unique(S + L.astype("timedelta64[h]")), obs=True))
    monkeypatch.setattr(mf, "hres_month", lambda *a: (dict(F=F), np.zeros(P)))

    def prof(m, pts_, p, t=None, oro_m=None):
        x = m["F"][t][:, p] if "F" in m else np.zeros((1, len(p), mf.D), np.float32)
        return {v: x[..., i * nh:(i + 1) * nh] for i, v in enumerate(mf.PROFILE)}, None
    monkeypatch.setattr(gs, "profiles", prof)
    kw = dict(points=3, hres_store=str(tmp_path / "h"), store=str(tmp_path / "e"), log=lambda *_: None)
    a, b = mf.rows(**kw), mf.rows(**kw, lag=True)
    assert "fc_lag" not in a and all(np.array_equal(a[k], b[k]) for k in a)
    # records 2 (01T12, 12 h) and 3 (01T12, 24 h) have the 01T00 run at lead + 12 h; record 4 (02T00, 12 h) has (01T12, 24 h)
    n = len(a["lat"]) // len(S)
    assert b["has_lag"].tolist() == [False] * 2 * n + [True] * n + [False] * n + [True] * n
    rec = np.repeat(np.arange(len(S)), n)
    for i in np.flatnonzero(b["has_lag"]):
        j = {2: 1, 4: 3}[rec[i]]
        p = int(np.flatnonzero(pts["lat"] == b["lat"][i])[0])
        assert np.array_equal(b["fc_lag"][i], F[j, p]) and np.array_equal(b["fc"][i], F[rec[i], p])
    assert np.array_equal(b["fc_lag"][~b["has_lag"]], b["fc"][~b["has_lag"]])
    # BR13c: lag_h=24 -> only record 4 (02T00, 12 h) has a run a day earlier at lead + 24 h (01T00, 36 h): none here
    c = mf.rows(**kw, lag=True, lag_h=24)
    assert all(np.array_equal(a[k], c[k]) for k in a) and not c["has_lag"].any()
    assert all(np.array_equal(b[k], mf.rows(**kw, lag=True, lag_h=12)[k]) for k in b)
    r = fake_rows(2000)
    r["fc_lag"] = (r["fc"] + np.random.default_rng(1).normal(0, 1, r["fc"].shape)).astype(np.float32)
    k0 = dict(width=16, depth=1, epochs=1, device="cpu", log=lambda *_: None)
    c0 = mf.train(r, str(tmp_path / "a.pt"), **k0)
    c1 = mf.train(r, str(tmp_path / "b.pt"), **k0, lag=True)
    assert "lag" not in c0 and c1["lag"] is True and c0["n_in"] == c1["n_in"]
    df = mf.score(r, c1, years=(2016, 2021))
    assert np.isfinite(df["crps_cor"]).all()
    with pytest.raises(ValueError):
        mf.score({k: v for k, v in r.items() if k != "fc_lag"}, c1, years=(2016, 2021))
    # BR13b: one-member inputs unchanged in front, then the signed fc_lag - fc columns
    x0, x2 = mf.lag_inputs(r), mf.lag_inputs(r, "delta")
    assert np.array_equal(x2[:, :x0.shape[1]], x0) and np.allclose(x2[:, x0.shape[1]:], r["fc_lag"] - r["fc"])
    c2 = mf.train(r, str(tmp_path / "c.pt"), **k0, lag="delta")
    assert c2["lag"] == "delta" and c2["n_in"] == c0["n_in"] + mf.D
    assert np.isfinite(mf.score(r, c2, years=(2016, 2021))["crps_cor"]).all()


def test_a1_lead_basis_and_c1_init_freeze(tmp_path):
    r = fake_rows(2000)
    kw = dict(width=16, depth=2, epochs=1, device="cpu", log=lambda *_: None, seed=3)
    a = mf.train(r, str(tmp_path / "a.pt"), **kw)
    b = mf.train(r, str(tmp_path / "b.pt"), **kw, lead_basis=(), init=None, freeze=0)
    assert all(np.array_equal(a["state"][k], b["state"][k]) for k in a["state"]) and "lead_basis" not in b   # off = bit-for-bit
    assert np.array_equal(mf.lag_inputs(r), mf.inputs(r))
    f = mf.lead_feats(np.array([0, 24, 240]), (24.0, 72.0))
    assert np.allclose(f[:, 0], 1 - np.exp(-np.array([0, 1, 10]))) and f[0].max() == 0 and (f < 1).all()
    c = mf.train(r, str(tmp_path / "c.pt"), **kw, lead_basis=(24, 72))
    assert c["n_in"] == a["n_in"] + 2 and c["lead_basis"] == (24.0, 72.0)
    mu, sd = mf.predict(c, mf.lag_inputs(r, lead_basis=c["lead_basis"])[:50])
    assert np.isfinite(mu).all() and (sd > 0).all()
    # C1: fine-tune keeps the init scaling; freeze 1 leaves the first layer untouched, the rest moves
    d = mf.train(r, str(tmp_path / "d.pt"), **kw, init=a, freeze=1, lr=1e-2)
    assert np.array_equal(d["xm"], a["xm"]) and np.array_equal(d["ys"], a["ys"]) and d["init_freeze"] == 1
    assert np.array_equal(d["state"]["0.weight"], a["state"]["0.weight"]) and not np.array_equal(d["state"]["2.weight"], a["state"]["2.weight"])
    with pytest.raises(ValueError):
        mf.train(r, str(tmp_path / "e.pt"), **kw, init=c)          # other inputs
    with pytest.raises(ValueError):
        mf.train(r, str(tmp_path / "e.pt"), **kw, freeze=1)        # freeze without init
    with pytest.raises(ValueError):
        mf.train(r, str(tmp_path / "e.pt"), **kw, init=a, freeze=3)  # more layers than the net has


def test_a2_gate_noclim_trunk_ignores_clim():
    import torch
    D, n = mf.D, 40
    rng = np.random.default_rng(1)
    xm, xs, ys = rng.normal(0, 1, 8 + 4 * D).astype(np.float32), rng.uniform(.5, 2, 8 + 4 * D).astype(np.float32), rng.uniform(.5, 2, D).astype(np.float32)
    net = mf._net(8 + 4 * D, 16, 2, gate=dict(xm=xm, xs=xs, ys=ys, gate_noclim=True))
    xn = torch.as_tensor(rng.normal(0, 1, (n, 8 + 4 * D)).astype(np.float32))
    x2 = xn.clone(); x2[:, 8 + 2 * D:] += 3.0                                   # change only the clim columns
    with torch.no_grad():
        net.a.fill_(-50.0)                                                    # gate shut: output = trunk only
        assert torch.allclose(net(xn), net(x2))
        net.noclim = False
        assert not torch.allclose(net(xn), net(x2))
    with pytest.raises(ValueError):
        mf.train(fake_rows(600), "unused.pt", epochs=1, gate_noclim=True)     # needs lead_gate


def test_f2_col_weight_and_b5_swa(tmp_path):
    r = fake_rows(2000)
    kw = dict(width=16, depth=2, epochs=3, device="cpu", log=lambda *_: None, seed=3)
    a = mf.train(r, str(tmp_path / "a.pt"), **kw)
    b = mf.train(r, str(tmp_path / "b.pt"), **kw, col_weight=np.ones(mf.D))   # equal weights = the plain loss
    assert all(torch_eq(a["state"][k], b["state"][k], 1e-6) for k in a["state"])
    w = np.ones(mf.D); w[:5] = 4.0
    c = mf.train(r, str(tmp_path / "c.pt"), **kw, col_weight=w)
    assert c["col_weight"].shape == (mf.D,) and not all(torch_eq(a["state"][k], c["state"][k], 0) for k in a["state"])
    with pytest.raises(ValueError):
        mf.train(r, str(tmp_path / "x.pt"), **kw, col_weight=np.ones(3))
    s = mf.train(r, str(tmp_path / "s.pt"), **kw, swa=2)
    assert s["swa"] == 2 and np.isfinite(s["swa_val"]) and s["val_crps"] <= a["val_crps"] + 1e-6   # same run, best of epochs or the average
    mu, sd = mf.predict(s, mf.inputs(r)[:20])
    assert np.isfinite(mu).all() and (sd > 0).all()


def torch_eq(x, y, tol):
    import torch
    return bool(torch.allclose(x, y, atol=tol, rtol=0)) if tol else bool(torch.equal(x, y))


def test_b1_conv_branch_starts_as_mlp_and_trains(tmp_path):
    import torch
    D = mf.D
    net = mf._net(8 + 2 * D, 16, 2, conv=8)
    xn = torch.randn(10, 8 + 2 * D)
    with torch.no_grad():
        assert torch.allclose(net(xn), net.mlp(xn))                        # zero-initialised conv head
    assert len(net.rest) == 8 and len(mf._net(8 + 4 * D, 16, 2, conv=8).blocks) == 4
    r = fake_rows(1500)
    ck = mf.train(r, str(tmp_path / "c.pt"), width=16, depth=2, epochs=2, device="cpu", log=lambda *_: None, conv=8)
    assert ck["conv"] == 8
    mu, sd = mf.predict(ck, mf.inputs(r)[:20])
    assert np.isfinite(mu).all() and (sd > 0).all()
    kw = dict(width=16, depth=2, epochs=1, device="cpu", log=lambda *_: None)
    for bad in (dict(conv=8, init=ck, freeze=1), dict(conv=4, init=ck), dict(init=ck)):   # freeze with conv, conv size or plain vs conv
        with pytest.raises(ValueError):
            mf.train(r, str(tmp_path / "x.pt"), **kw, **bad)
    s = mf.train(r, str(tmp_path / "s.pt"), **kw, conv=8, init=ck)          # B1+C1 stack: same-conv checkpoint
    assert s["conv"] == 8 and np.array_equal(s["xm"], ck["xm"])
    p = mf.train(r, str(tmp_path / "p.pt"), **kw)                          # plain MLP checkpoint into a conv net
    net = mf._net(p["n_in"], 16, 2, conv=8)
    net.mlp.load_state_dict(p["state"])
    with torch.no_grad():
        assert torch.allclose(net(xn), net.mlp(xn))                        # starts exactly as the plain init
    q = mf.train(r, str(tmp_path / "q.pt"), **kw, conv=8, init=p)
    assert q["conv"] == 8 and np.isfinite(q["val_crps"])


def test_f1_tail_pinball(tmp_path):
    import torch
    mu, sd = torch.zeros(20000, 1), torch.ones(20000, 1)
    y = torch.randn(20000, 1, generator=torch.Generator().manual_seed(0))
    good = float(mf._tail_pinball(mu, sd, y))
    assert good < float(mf._tail_pinball(mu, 0.5 * sd, y)) and good < float(mf._tail_pinball(mu, 2 * sd, y))   # true sd scores best
    r = fake_rows(2000)
    kw = dict(width=16, depth=2, epochs=2, device="cpu", log=lambda *_: None, seed=3)
    ck = mf.train(r, str(tmp_path / "t.pt"), **kw, tail_weight=0.5)
    assert ck["tail_weight"] == 0.5
    assert "tail_weight" not in mf.train(r, str(tmp_path / "p.pt"), **kw)


def test_b4_censored_crps_and_rh_bounded_train(tmp_path):
    import torch
    rng = np.random.default_rng(3)
    mu, sd, lo, hi = rng.normal(0, 1, 6), rng.uniform(0.3, 2, 6), np.full(6, -1.0), np.full(6, 1.5)
    y = rng.uniform(-1, 1.5, 6)
    c = mf.crps_cgauss(mu, sd, y, lo, hi)
    for k in range(6):                                                     # Monte-Carlo fair CRPS of the clipped normal
        x = np.clip(rng.normal(mu[k], sd[k], 400000), lo[k], hi[k])
        mc = np.abs(x - y[k]).mean() - 0.5 * np.abs(x - rng.permutation(x)).mean()
        assert abs(c[k] - mc) < 0.01, (k, c[k], mc)
    inf = np.full(6, np.inf)
    assert np.allclose(mf.crps_cgauss(mu, sd, y, -inf, inf), mf.crps_gauss(mu, sd, y), atol=1e-12)
    assert np.all(c <= mf.crps_gauss(mu, sd, y) + 1e-12)                  # censoring never costs when y is inside the bounds
    T = lambda a: torch.as_tensor(a, dtype=torch.float64)
    assert np.allclose(mf.crps_cgauss(T(mu), T(sd), T(y), T(lo), T(hi)).numpy(), c, atol=1e-10)
    r = fake_rows(1500)
    rh = slice(mf.PROFILE.index("RH") * len(mf.HEIGHTS), (mf.PROFILE.index("RH") + 1) * len(mf.HEIGHTS))
    for k in ("fc", "obs"):
        r[k] = r[k].copy(); r[k][:, rh] = np.clip(50 + 30 * r[k][:, rh], 0, 100)
    kw = dict(width=16, depth=2, epochs=1, device="cpu", log=lambda *_: None)
    ck = mf.train(r, str(tmp_path / "b.pt"), **kw, rh_bounded=True)
    assert ck["rh_bounded"] and np.isfinite(ck["val_crps"])
    assert "rh_bounded" not in mf.train(r, str(tmp_path / "p.pt"), **kw)
    with pytest.raises(ValueError):
        mf.train(r, str(tmp_path / "e.pt"), **kw, rh_bounded=True, engression=4)
