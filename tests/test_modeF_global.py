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
