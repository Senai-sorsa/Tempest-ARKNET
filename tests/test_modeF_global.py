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
