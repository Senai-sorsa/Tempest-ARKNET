"""FC5a: opt-in engression (sample-based, non-Gaussian) residual head for global Mode F."""
import numpy as np
import pytest

torch = pytest.importorskip("torch")
from tempest.forecast import modeF_global as mf  # noqa: E402
from tempest.forecast import modeF_global_eval as ev  # noqa: E402
from tests.test_modeF_global import fake_rows  # noqa: E402


def test_fair_crps_matches_eval_form():
    rng = np.random.default_rng(0)
    x, y = rng.normal(size=(7, 9, 5)).astype(np.float32), rng.normal(size=(7, 5)).astype(np.float32)
    a = mf._ens_crps_t(torch.as_tensor(x), torch.as_tensor(y)).numpy()
    assert np.allclose(a, ev.crps_ens(x, y, fair=True), atol=1e-5)


def test_engression_trains_samples_and_scores(tmp_path):
    r = fake_rows(3000)
    ck = mf.train(r, str(tmp_path / "e.pt"), width=32, depth=2, epochs=2, device="cpu", log=lambda *_: None, engression=8)
    assert ck["engression"] == 8 and np.isfinite(ck["val_crps"])
    X = mf.inputs({k: r[k][:50] for k in ("valid", "lat", "lon", "lead_h", "oro", "fc")})
    s = mf.sample(ck, X, m=6, seed=3)
    assert s.shape == (50, 6, mf.D) and np.all(np.isfinite(s)) and s.std(1).mean() > 0      # noise moves the samples
    assert np.array_equal(s, mf.sample(ck, X, m=6, seed=3))                                   # seeded
    c, mu, sd = mf.ens_stats(ck, X, r["obs"][:50] - r["fc"][:50], m=6, chunk=16)
    assert c.shape == mu.shape == sd.shape == (50, mf.D) and np.all(np.isfinite(c))
    with pytest.raises(ValueError):
        mf.predict(ck, X)
    with pytest.raises(ValueError):
        mf.train(r, str(tmp_path / "x.pt"), epochs=1, device="cpu", engression=4, nll_weight=0.3)


def test_default_checkpoint_is_gaussian(tmp_path):
    ck = mf.train(fake_rows(1500), str(tmp_path / "g.pt"), width=16, depth=1, epochs=1, device="cpu", log=lambda *_: None)
    assert ck["engression"] == 0
    with pytest.raises(ValueError):
        mf.sample(ck, np.zeros((2, ck["n_in"]), np.float32))


def test_engression_frozen_base(tmp_path):
    r = fake_rows(3000)
    q = lambda *_: None
    g = mf.train(r, str(tmp_path / "g.pt"), width=16, depth=1, epochs=1, device="cpu", log=q)
    w0 = {k: v.clone() for k, v in g["state"].items()}
    ck = mf.train(r, str(tmp_path / "c.pt"), width=16, depth=1, epochs=1, device="cpu", log=q, engression=4, engression_base=g)
    assert ck["base"]["n_in"] == g["n_in"] and all(torch.equal(w0[k], g["state"][k]) for k in w0)   # base untouched
    X = mf.inputs({k: r[k][:20] for k in ("valid", "lat", "lon", "lead_h", "oro", "fc")})
    s = mf.sample(torch.load(str(tmp_path / "c.pt"), map_location="cpu", weights_only=False), X, m=5, seed=1)
    assert s.shape == (20, 5, mf.D) and np.all(np.isfinite(s))
    with pytest.raises(ValueError):                                     # base fit on other rows
        mf.train(r, str(tmp_path / "x.pt"), epochs=1, device="cpu", log=q, engression=4,
                 engression_base=mf.train(fake_rows(2000), str(tmp_path / "o.pt"), width=8, depth=1, epochs=1, device="cpu", log=q))
    with pytest.raises(ValueError):                                     # base must be Gaussian
        mf.train(r, str(tmp_path / "y.pt"), epochs=1, device="cpu", log=q, engression=4, engression_base=ck)


def test_engression_base_pre_a23_scaling(tmp_path):
    r = fake_rows(2000)
    q = lambda *_: None
    g = mf.train(r, str(tmp_path / "g.pt"), width=8, depth=1, epochs=1, device="cpu", log=q)
    c = np.flatnonzero(np.asarray(g["xs"]) == 1.0)
    assert len(c)                                                       # fake rows carry training-constant columns
    old = dict(g, xs=np.where(np.asarray(g["xs"]) == 1.0, 1e-6, g["xs"]).astype(np.float32))   # as a checkpoint from before blueprint A-23
    ck = mf.train(r, str(tmp_path / "c.pt"), width=8, depth=1, epochs=1, device="cpu", log=q, engression=4, engression_base=old)
    assert np.array_equal(ck["xs"], old["xs"])                          # the engression net uses the base's own scaling


def test_br13g_inflate_scales_spread_and_default_is_unchanged(tmp_path):
    r = fake_rows(1500)
    ck = mf.train(r, str(tmp_path / "e.pt"), width=16, depth=1, epochs=1, device="cpu", log=lambda *_: None, engression=4)
    X = mf.inputs({k: r[k][:30] for k in ("valid", "lat", "lon", "lead_h", "oro", "fc")})
    s = mf.sample(ck, X, m=8, seed=2)
    assert np.array_equal(s, mf.sample(dict(ck, inflate=1.0), X, m=8, seed=2))        # a = 1 is bit-for-bit
    w = mf.sample(dict(ck, inflate=1.1), X, m=8, seed=2)
    assert np.allclose(w.mean(1), s.mean(1), atol=1e-5) and np.allclose(w.std(1), 1.1 * s.std(1), rtol=1e-4, atol=1e-6)


def test_rk2c_rep_sd_widens_gaussian_and_engression_default_unchanged(tmp_path):
    r = fake_rows(1500)
    q = lambda *_: None
    X = mf.inputs({k: r[k][:30] for k in ("valid", "lat", "lon", "lead_h", "oro", "fc")})
    rep = np.full(mf.D, 0.5, np.float32)
    g = mf.train(r, str(tmp_path / "g.pt"), width=16, depth=1, epochs=1, device="cpu", log=q)
    mu, sd = mf.predict(g, X)
    mu2, sd2 = mf.predict(dict(g, rep_sd=rep), X)
    assert np.array_equal(mu, mu2) and np.allclose(sd2, np.sqrt(sd ** 2 + 0.25), rtol=1e-5)
    assert all(np.array_equal(a, b) for a, b in zip(mf.predict(dict(g, rep_sd=None), X), (mu, sd)))     # None = off
    e = mf.train(r, str(tmp_path / "e.pt"), width=16, depth=1, epochs=1, device="cpu", log=q, engression=4)
    s = mf.sample(e, X, m=400, seed=2)
    w = mf.sample(dict(e, rep_sd=rep), X, m=400, seed=2)
    assert np.allclose(w.var(1).mean(), s.var(1).mean() + 0.25, rtol=0.1)                 # adds the rep variance
