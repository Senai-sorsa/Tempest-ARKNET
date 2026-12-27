"""V3 dr.43 noise_local (free, input-sized noise on the wind steps above 1 km) and mr.44 airport_hour_mean (mean 10 m speed per 3-hour bin)"""
import numpy as np
import pytest
import torch

from tempest.export_onnx import Wrapped, export
from tempest.generator.model import Generator
from tempest.generator.sample import Sampler
from tempest.generator.train import DEFAULTS, hour_mean_term, solar_bin3, train
from tempest.profiles.to_heights import HEIGHTS

NH, NT = len(HEIGHTS), 4 * len(HEIGHTS) + 3
COLS = [v * NH + i for v in (0, 1) for i in range(1, NH) if HEIGHTS[i - 1] >= 1000]
KW = dict(noise_dim=6, width=32, depth=2, linear_cols=[3], noise_t=dict(dims=3, nu=4.0, head=2))


def pair():
    torch.manual_seed(0)
    a = Generator(9, NT, **KW)
    ra = torch.rand(3)
    torch.manual_seed(0)
    b = Generator(9, NT, **KW, noise_local=dict(cols=COLS))
    assert torch.equal(ra, torch.rand(3))                                        # the draws after the init are the same too
    torch.nn.init.normal_(b.nl_net[-1].weight, std=.3)
    return a, b


def test_model():
    assert len(COLS) == 70
    a, b = pair()
    sa, sb = a.state_dict(), b.state_dict()
    assert set(sb) - set(sa) == {f"nl_net.{i}.{k}" for i in (0, 2) for k in ("weight", "bias")} and all(torch.equal(sa[k], sb[k]) for k in sa)
    assert b.noise_dim == 6 + 70
    c, e, g, chi = torch.randn(50, 9), torch.randn(50 * 8, 6), torch.randn(50 * 8, 70), torch.rand(50 * 8, 3) * 4 + .5
    ref = a(c, 8, eps=e, chi=chi)
    assert torch.equal(ref, b(c, 8, eps=torch.cat([e, 0 * g], 1), chi=chi))      # its numbers at 0 = the net without it
    d = b(c, 8, eps=torch.cat([e, g], 1), chi=chi) - ref
    rest = [i for i in range(NT) if i not in COLS]
    assert (d[..., rest] == 0).all() and (d[..., COLS] != 0).any()
    lev = d[..., :4 * NH].reshape(50, 8, 4, NH).cumsum(-1)
    assert (lev[..., np.asarray(HEIGHTS) <= 1000] == 0).all()                    # no level at or below 1 km moves
    size = d[..., COLS] / g.view(50, 8, 70)
    assert (size.std(1) < 1e-3).all() and size.mean(1).std() > .01               # one size per state, whatever the member's own noise
    assert b(c, 2).shape == (50, 2, NT)
    with pytest.raises(RuntimeError):
        b(c, 8, eps=e, chi=chi)                                                  # a caller that still draws the old width stops


def test_hour_term():
    h = np.arange(0, 24, .5) + .25
    assert (solar_bin3(np.sin(h * np.pi / 12), np.cos(h * np.pi / 12)) == h // 3).all()
    g = torch.Generator().manual_seed(0)
    y, hb = torch.randn(6000, 2, generator=g) * 4, torch.randint(-1, 8, (6000,), generator=g)
    assert float(hour_mean_term(y[:, None].expand(-1, 4, -1), y, hb)) == 0       # members equal to the truth
    own = torch.randn(6000, 4, 2, generator=g) * 4
    assert abs(float(hour_mean_term(own, y, hb))) < .002                         # the right climate, other days: no bias from scatter
    assert float(hour_mean_term(own * 1.3, y, hb)) > .1
    x = own.clone().requires_grad_()
    hour_mean_term(x, y, hb).backward()
    assert torch.isfinite(x.grad).all() and (x.grad[hb < 0] == 0).all() and (x.grad[hb >= 0] != 0).any()
    assert float(hour_mean_term(own[:5], y[:5], torch.full((5,), -1))) == 0      # a batch with no airport row
    z = torch.zeros(4, 2, 2, requires_grad=True)
    hour_mean_term(z, y[:4], torch.zeros(4, dtype=torch.long)).backward()
    assert torch.isfinite(z.grad).all()                                          # calm member


CFG = dict(width=16, depth=1, noise_dim=4, batch=256, steps=20, eval_every=10, val_years=2, layer_weight=.3, noise_t_dims=2, noise_t_head=1)


def go(kind=None, n=4000, **k):
    rng = np.random.default_rng(1)
    year, doy, hr = np.repeat(np.arange(2000, 2010), n // 10), rng.uniform(0, 365, n), rng.uniform(0, 2 * np.pi, n)
    cond = np.stack([rng.uniform(-60, 60, n), np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), np.sin(hr), np.cos(hr), year], 1).astype(np.float32)
    meta = dict(cond_names=["lat", "x", "doy_cos", "hour_sin", "hour_cos", "year"], target_names=[f"c{i}" for i in range(NT)])
    logs = []
    torch.manual_seed(0)
    r = train(cond, rng.normal(size=(n, NT)).astype(np.float32), year, {**CFG, **k}, device="cpu", log=lambda *x: logs.append(" ".join(map(str, x))), meta=meta, ground_swap=kind)
    return r, np.asarray(r["history"], float), logs


def test_train_noise_local(tmp_path):
    assert DEFAULTS["noise_local"] is False
    r, h, logs = go(noise_local=True)
    assert np.isfinite(h).all() and any("noise_local: 70 free" in x for x in logs)
    assert r["state"]["nl_net.2.weight"].abs().max() > 0                         # it learns
    assert not np.array_equal(h, go()[1])
    torch.save(r, tmp_path / "m.pt")
    s = Sampler(str(tmp_path / "m.pt"), "cpu")
    w = Wrapped(str(tmp_path / "m.pt"))
    assert s.members[0][0].noise_dim == w.noise_dim == 74                        # sampler and export find the width in the checkpoint
    assert torch.isfinite(w(torch.randn(4, 6), torch.randn(4, 74), torch.ones(4, w.chi_dims))).all()
    ort = pytest.importorskip("onnxruntime")
    w, f = export(str(tmp_path / "m.pt"), str(tmp_path / "x"), 6)
    c, e, chi = torch.randn(7, 6), torch.randn(7, 74), torch.rand(7, w.chi_dims) * 4 + .5      # 7 rows, the trace had 2
    y = ort.InferenceSession(f, providers=["CPUExecutionProvider"]).run(None, dict(cond=c.numpy(), eps=e.numpy(), chi=chi.numpy()))[0]
    with torch.no_grad():
        assert np.abs(y - w(c, e, chi).numpy()).max() < 1e-4
    with pytest.raises(ValueError, match="arch mlp"):
        go(noise_local=True, arch="tokens")


def test_train_hour_mean():
    assert DEFAULTS["airport_hour_mean"] == 0.0
    kind = (np.arange(4000) % 3).astype(np.int8)
    (a, ha, la), (b, hb, lb) = go(kind, airport_low_boost=9.0), go(kind, airport_low_boost=9.0, airport_hour_mean=1e-30)
    # a weight too small to act: same weights, same train loss, same val; so the printed term is not in val and takes no draw from it
    assert np.array_equal(ha, hb) and all(torch.equal(a["state"][k], b["state"][k]) for k in a["state"])
    assert sum("airport_hour_mean on" in x for x in lb) == 2 and not any("airport_hour_mean on" in x for x in la)
    r, h, _ = go(kind, airport_low_boost=9.0, airport_hour_mean=1.0)
    assert np.isfinite(h).all() and any(not torch.equal(a["state"][k], r["state"][k]) for k in a["state"])
    with pytest.raises(ValueError, match="needs ground_swap_array"):
        go(airport_hour_mean=1.0)
