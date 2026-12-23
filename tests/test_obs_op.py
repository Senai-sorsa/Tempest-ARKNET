"""I7: observation-operator training (train.py obs_op; off by default)."""
import numpy as np
import torch

from tempest.generator.train import DEFAULTS, obs_op_matrix, train
from tempest.profiles.to_heights import HEIGHTS

NH = len(HEIGHTS)


def test_default_off():
    assert DEFAULTS["obs_op"] is False


def test_matrix_keeps_linear_profiles_and_smooths_noise():
    z = np.asarray(HEIGHTS, float)
    for sig in (50.0, 300.0, 2000.0):
        a = obs_op_matrix(torch.tensor(sig)).double().numpy()
        p = 3.0 + 0.002 * z                                          # linear profile -> unchanged (no boundary bias)
        d = np.r_[p[0], np.diff(p)]
        assert np.allclose(a @ d, d, atol=1e-4), sig
    rough = np.r_[0, np.diff(np.random.default_rng(0).normal(size=NH))]
    a = obs_op_matrix(torch.tensor(1000.0)).double().numpy()
    assert np.var(np.diff(np.cumsum(a @ rough))) < 0.5 * np.var(np.diff(np.cumsum(rough)))
    g = torch.tensor(300.0, requires_grad=True)
    obs_op_matrix(g).sum().backward()
    assert torch.isfinite(g.grad)


def test_train_with_obs_op_runs(tmp_path):
    rng = np.random.default_rng(1)
    n = 4000
    year = np.repeat(np.arange(2000, 2010), n // 10)
    cond = np.stack([rng.uniform(-60, 60, n), year], 1).astype(np.float32)
    target = rng.normal(size=(n, 4 * NH + 3)).astype(np.float32)
    meta = dict(cond_names=["lat", "year"], target_names=[f"c{i}" for i in range(4 * NH + 3)])
    flag = rng.random(n) < 0.4
    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=20, eval_every=10, val_years=2, obs_op=True)
    log = []
    ck = train(cond, target, year, cfg, device="cpu", log=log.append, meta=meta, obs_era5=flag)
    assert any("obs_op: " in s for s in log) and any("obs_op widths" in s for s in log)
    assert set(ck["obs_op_sigma_m"]) == {"u", "v", "RH"} and np.isfinite(np.asarray(ck["history"][-1], float)).all()
    try:
        train(cond, target, year, cfg, device="cpu", log=log.append, meta=meta)
        assert False, "obs_op without obs_era5 must fail"
    except ValueError:
        pass


def test_obs_op_zmin_default_off_and_runs():
    assert DEFAULTS["obs_op_zmin"] == 0.0
    rng = np.random.default_rng(2)
    n = 4000
    year = np.repeat(np.arange(2000, 2010), n // 10)
    cond = np.stack([rng.uniform(-60, 60, n), year], 1).astype(np.float32)
    target = rng.normal(size=(n, 4 * NH + 3)).astype(np.float32)
    meta = dict(cond_names=["lat", "year"], target_names=[f"c{i}" for i in range(4 * NH + 3)])
    flag = rng.random(n) < 0.4
    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=20, eval_every=10, val_years=2, obs_op=True, obs_op_zmin=8000.0)
    log = []
    ck = train(cond, target, year, cfg, device="cpu", log=log.append, meta=meta, obs_era5=flag)
    line = [s for s in log if "obs_op_zmin" in s]
    k = int(np.sum(np.asarray(HEIGHTS) < 8000.0))
    assert line and f"({k} of {NH} heights)" in line[0], line
    assert np.isfinite(np.asarray(ck["history"][-1], float)).all()


def test_obs_op_zmin_masks_low_heights():
    # the I7g where(): ERA5 rows' masked columns equal the target, so a per-column score sees no error there and no gradient
    B, m, n = 3, 4, 2 * NH + 3
    t = torch.randn(B, n)
    s = torch.randn(B, m, n, requires_grad=True)
    low = torch.zeros(n, dtype=torch.bool); low[:5] = True; low[NH:NH + 5] = True; low[2 * NH:] = True
    fl = torch.tensor([True, False, True])
    so = torch.where((fl[:, None] & low)[:, None], t[:, None], s)
    ((so - t[:, None]) ** 2).sum().backward()
    g = s.grad.abs().sum(1)                                           # (B, n)
    assert (g[0][low] == 0).all() and (g[2][low] == 0).all() and (g[1][low] > 0).all() and (g[0][~low] > 0).all()


def test_ft_anchor_zmin_default_off_needs_init_and_runs(tmp_path):
    import pytest
    assert DEFAULTS["ft_anchor_zmin"] == 0.0
    rng = np.random.default_rng(3)
    n = 2000
    year = np.repeat(np.arange(2000, 2010), n // 10)
    cond = np.stack([rng.uniform(-60, 60, n), year], 1).astype(np.float32)
    target = rng.normal(size=(n, 4 * NH + 3)).astype(np.float32)
    meta = dict(cond_names=["lat", "year"], target_names=[f"c{i}" for i in range(4 * NH + 3)])
    cfg = dict(width=16, depth=1, noise_dim=4, batch=128, steps=4, eval_every=2, val_years=2, members=2)
    with pytest.raises(ValueError, match="needs init"):
        train(cond, target, year, {**cfg, "ft_anchor_zmin": 12000.0}, device="cpu", log=lambda s: None, meta=meta)
    torch.save(train(cond, target, year, cfg, device="cpu", log=lambda s: None, meta=meta), tmp_path / "a.pt")
    log = []
    ck = train(cond, target, year, {**cfg, "init": str(tmp_path / "a.pt"), "ft_anchor_zmin": 12000.0}, device="cpu", log=log.append, meta=meta)
    k = 4 * int(np.sum(np.asarray(HEIGHTS) >= 12000.0))
    assert any(f"ft_anchor_zmin: {k} profile columns" in s for s in log), [s for s in log if "anchor" in s]
    assert np.isfinite(np.asarray(ck["members"][0]["history"][-1] if "members" in ck else ck["history"][-1], float)).all()


def test_anchor_splice_levels():
    """SB11b: above the seam the spliced profile's levels are the anchor's, below they are the data's."""
    import torch
    from tempest.generator.train import anchor_splice
    g = torch.Generator().manual_seed(0)
    nv, nh, seam = 2, 6, 3
    tm, ts = torch.rand(nv * nh + 1, generator=g), torch.rand(nv * nh + 1, generator=g) + 0.5   # + a non-profile column
    t, ta = torch.randn(5, nv * nh + 1, generator=g), torch.randn(5, nv * nh + 1, generator=g)
    out = anchor_splice(t, ta, seam, tm, ts, nv, nh)
    lev = lambda y: (y * ts + tm)[:, :nv * nh].reshape(5, nv, nh).cumsum(-1)
    assert torch.allclose(lev(out)[..., seam:], lev(ta)[..., seam:], atol=1e-5)
    assert torch.allclose(lev(out)[..., :seam], lev(t)[..., :seam], atol=1e-5)
    assert torch.equal(out[:, -1], t[:, -1])


def test_anchor_splice_var_subset():
    """SB11d: var_idx anchors only the listed profile variables; var_idx = all reproduces the default."""
    import torch
    from tempest.generator.train import anchor_splice
    g = torch.Generator().manual_seed(1)
    nv, nh, seam = 3, 5, 2
    tm, ts = torch.rand(nv * nh, generator=g), torch.rand(nv * nh, generator=g) + 0.5
    t, ta = torch.randn(4, nv * nh, generator=g), torch.randn(4, nv * nh, generator=g)
    out = anchor_splice(t, ta, seam, tm, ts, nv, nh, [0, 2])
    assert torch.equal(out[:, nh:2 * nh], t[:, nh:2 * nh])
    assert torch.equal(anchor_splice(t, ta, seam, tm, ts, nv, nh, [0, 1, 2]), anchor_splice(t, ta, seam, tm, ts, nv, nh))
    assert not torch.equal(out[:, :nh], t[:, :nh])


def test_anchor_splice_taper():
    """SB11f: w = 0 reproduces SB11b; w = 1 at the seam makes the spliced levels continuous with the data there."""
    import torch
    from tempest.generator.train import anchor_splice
    g = torch.Generator().manual_seed(2)
    nv, nh, seam = 2, 6, 3
    tm, ts = torch.rand(nv * nh, generator=g), torch.rand(nv * nh, generator=g) + 0.5
    t, ta = torch.randn(5, nv * nh, generator=g), torch.randn(5, nv * nh, generator=g)
    assert torch.allclose(anchor_splice(t, ta, seam, tm, ts, nv, nh, w=torch.zeros(nh)), anchor_splice(t, ta, seam, tm, ts, nv, nh), atol=1e-5)
    w = torch.tensor([0, 0, 0, 1.0, 0.5, 0])
    out = anchor_splice(t, ta, seam, tm, ts, nv, nh, w=w)
    lev = lambda y: (y * ts + tm).reshape(5, nv, nh).cumsum(-1)
    lo, la, ld = lev(out), lev(ta), lev(t)
    off = ld[..., seam - 1] - la[..., seam - 1]
    assert torch.allclose(lo[..., :seam], ld[..., :seam], atol=1e-5)
    assert torch.allclose(lo[..., seam], la[..., seam] + off, atol=1e-5)          # step across the seam = anchor's own step
    assert torch.allclose(lo[..., seam + 1], la[..., seam + 1] + 0.5 * off, atol=1e-5)
    assert torch.allclose(lo[..., -1], la[..., -1], atol=1e-5)


def test_anchor_fade():
    """SB11p: b = 1 keeps the splice, b = 0 gives the data, b = 0.5 the level midpoint; other variables untouched."""
    import torch
    from tempest.generator.train import anchor_fade, anchor_splice
    g = torch.Generator().manual_seed(3)
    nv, nh, seam = 2, 6, 2
    tm, ts = torch.rand(nv * nh, generator=g), torch.rand(nv * nh, generator=g) + 0.5
    t, ta = torch.randn(5, nv * nh, generator=g), torch.randn(5, nv * nh, generator=g)
    sp = anchor_splice(t, ta, seam, tm, ts, nv, nh)
    out = anchor_fade(t, sp, tm, ts, nh, [(1, torch.tensor([1, 1, 1, 0.5, 0, 0.0]))])
    lev = lambda y: (y * ts + tm).reshape(5, nv, nh).cumsum(-1)
    lo, ls, ld = lev(out), lev(sp), lev(t)
    assert torch.equal(out[:, :nh], sp[:, :nh])
    assert torch.allclose(lo[:, 1, :3], ls[:, 1, :3], atol=1e-5)
    assert torch.allclose(lo[:, 1, 3], 0.5 * (ls[:, 1, 3] + ld[:, 1, 3]), atol=1e-5)
    assert torch.allclose(lo[:, 1, 4:], ld[:, 1, 4:], atol=1e-5)


def test_anchor_mix_rows_and_run(tmp_path):
    """SB11r: a per-row 0/1 weight gives each row either its splice or its data (no averaging); the key runs and checks p."""
    import pytest
    from tempest.generator.train import anchor_fade, anchor_splice
    assert DEFAULTS["ft_anchor_mix"] == {}
    g = torch.Generator().manual_seed(4)
    nv, nh = 2, 6
    tm, ts = torch.rand(nv * nh, generator=g), torch.rand(nv * nh, generator=g) + 0.5
    t, ta = torch.randn(4, nv * nh, generator=g), torch.randn(4, nv * nh, generator=g)
    sp = anchor_splice(t, ta, 2, tm, ts, nv, nh)
    out = anchor_fade(t, sp, tm, ts, nh, [(1, torch.tensor([[1.0], [0.0], [1.0], [0.0]]))])
    assert torch.allclose(out[[0, 2]], sp[[0, 2]], atol=1e-5)
    assert torch.allclose(out[[1, 3], nh:], t[[1, 3], nh:], atol=1e-5) and torch.equal(out[:, :nh], sp[:, :nh])
    rng = np.random.default_rng(3)
    n = 2000
    year = np.repeat(np.arange(2000, 2010), n // 10)
    cond = np.stack([rng.uniform(-60, 60, n), year], 1).astype(np.float32)
    target = rng.normal(size=(n, 4 * NH + 3)).astype(np.float32)
    meta = dict(cond_names=["lat", "year"], target_names=[f"c{i}" for i in range(4 * NH + 3)])
    cfg = dict(width=16, depth=1, noise_dim=4, batch=128, steps=4, eval_every=2, val_years=2, members=2)
    torch.save(train(cond, target, year, cfg, device="cpu", log=lambda s: None, meta=meta), tmp_path / "a.pt")
    on = {**cfg, "init": str(tmp_path / "a.pt"), "ft_anchor_zmin": 12000.0}
    with pytest.raises(AssertionError, match="ft_anchor_mix"):
        train(cond, target, year, {**on, "ft_anchor_mix": {"RH": 1.0}}, device="cpu", log=lambda s: None, meta=meta)
    log = []
    ck = train(cond, target, year, {**on, "ft_anchor_mix": {"RH": 0.5}}, device="cpu", log=log.append, meta=meta)
    assert any("ft_anchor_mix: RH" in s for s in log)
    assert np.isfinite(np.asarray(ck["members"][0]["history"][-1] if "members" in ck else ck["history"][-1], float)).all()


def test_terrain_head_only_hides_cols_from_trunk(tmp_path):
    """I5o: with head_only, the head's columns change the output only through the height-decayed head (trunk sees 0)."""
    from tempest.generator.model import Generator
    assert DEFAULTS["terrain_head_only"] is False
    torch.manual_seed(0)
    th = dict(cols=[2], height=[100.0 * i for i in range(6)])
    gen = Generator(3, 6, noise_dim=4, width=16, depth=1, terrain_head=dict(th, head_only=True)).eval()
    x = torch.randn(5, 3)
    x2 = x.clone(); x2[:, 2] += 3.0
    eps = torch.randn(5, 4)
    assert torch.equal(gen(x, eps=eps), gen(x2, eps=eps))   # zero-init head: no effect at all yet
    nn_ = torch.nn
    nn_.init.normal_(gen.th_net[-1].weight)
    d = gen(x2, eps=eps) - gen(x, eps=eps)
    assert torch.allclose(d, gen._terrain(x2[:, [2]]).unsqueeze(1) - gen._terrain(x[:, [2]]).unsqueeze(1), atol=1e-5)
    plain = Generator(3, 6, noise_dim=4, width=16, depth=1, terrain_head=th).eval()
    assert "th_keep" not in dict(plain.named_buffers())
    rng = np.random.default_rng(3)
    n = 2000
    year = np.repeat(np.arange(2000, 2010), n // 10)
    cond = np.stack([rng.uniform(-60, 60, n), year, rng.normal(size=n)], 1).astype(np.float32)
    target = rng.normal(size=(n, 4 * NH + 3)).astype(np.float32)
    meta = dict(cond_names=["lat", "year", "tfu_up8"], target_names=[f"c{i}" for i in range(4 * NH + 3)])
    cfg = dict(width=16, depth=1, noise_dim=4, batch=128, steps=4, eval_every=2, val_years=2, members=2)
    import pytest
    with pytest.raises(AssertionError, match="terrain_head_only"):
        train(cond, target, year, {**cfg, "terrain_head_only": True}, device="cpu", log=lambda s: None, meta=meta)
    log = []
    train(cond, target, year, {**cfg, "terrain_head_inputs": ["tfu_up8"], "terrain_head_cumulative": True, "terrain_head_only": True}, device="cpu", log=log.append, meta=meta)
    assert any("terrain_head_only" in s for s in log)
