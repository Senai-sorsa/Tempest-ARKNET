"""Contract & regression tests for Track 5B (DC-LEO UnifiedTrack5BGenerator + Collision C1 + Downloads Gate)."""
import torch
import pytest

from tempest.generator.model import make_generator
from tempest.generator.track5b_dcleo import (
    UnifiedTrack5BGenerator,
    build_tempest_channel_specs,
    ttf_forward_safe,
)
from tempest.generator.train import HEIGHTS, PROFILE
from scripts.track5b.claude3_downloads_gate import evaluate_gate


def test_track5b_forward_and_train_loss_finite():
    torch.manual_seed(101)
    n_h = len(HEIGHTS)
    D = len(PROFILE) * n_h
    B, C_in, M = 4, 12, 6
    gen = make_generator("track5b_dcleo", n_cond=C_in, n_out=D, cond_dim=32)
    assert isinstance(gen, UnifiedTrack5BGenerator)
    c = torch.randn(B, C_in)
    t = torch.randn(B, D)
    s = gen(c, M)
    assert s.shape == (B, M, D)
    assert torch.isfinite(s).all()

    loss = gen.train_loss(c, t, {"cfg": {"m": M}, "kind": torch.zeros(B, dtype=torch.int8)})
    assert torch.isfinite(loss)
    loss.backward()
    grads = [p.grad for p in gen.parameters() if p.grad is not None]
    assert len(grads) > 0 and all(torch.isfinite(g).all() for g in grads)


def _gen179(**kw):
    """The 179-output model with step norms of realistic size (m/s and K per layer)."""
    n_h = len(HEIGHTS)
    dz = torch.diff(torch.tensor(HEIGHTS, dtype=torch.float32))
    tm = torch.zeros(4 * n_h + 3)
    tm[2 * n_h] = 288.0
    tm[2 * n_h + 1:3 * n_h] = -0.0065 * dz
    torch.manual_seed(101)
    return make_generator("track5b_dcleo", n_cond=6, n_out=4 * n_h + 3, cond_dim=16, step_mean=tm.tolist(), step_sd=[2.0] * len(tm), **kw)


def _loss(gen, kind=None, top=None, **kw):
    torch.manual_seed(5)
    c, t = torch.randn(6, 6), torch.randn(6, gen.n_out)
    torch.manual_seed(7)
    return gen.train_loss(c, t, dict(cfg={"m": 4}, kind=kind, top=top), **kw)


def test_179_wiring_reaches_the_loss():
    """Each of the three parts, the ground-swap kind and the profile top must reach the loss (none of them did in the first version)."""
    import dataclasses
    gen = _gen179()
    base = _loss(gen)
    assert torch.isfinite(base)
    base.backward()
    for part in (gen.ri_heads["2"].weight, gen.dip_bases["2"], gen.dip_heads["2"].weight):
        assert part.grad is not None and part.grad.abs().sum() > 0
    for i, off in ((0, dict(hr_partner=None)), (2, dict(epigraph_src=None)), (2, dict(dipole_rank=0))):
        old = gen.specs[i]
        gen.specs[i] = dataclasses.replace(old, **off)
        assert _loss(gen) != base, off
        gen.specs[i] = old
    assert _loss(gen) == base
    assert _loss(gen, kind=torch.zeros(6, dtype=torch.int8)) == base
    for k in (1, 2, 3, 4):
        assert _loss(gen, kind=torch.tensor([0, 0, 0, k, k, k], dtype=torch.int8)) != base
    with pytest.raises(ValueError, match="partly filled"):
        _loss(gen, top=torch.zeros(6, 4))
    with pytest.raises(ValueError, match="step_mean"):
        make_generator("track5b_dcleo", n_cond=6, n_out=179)


def test_ground_swap_levels_get_no_error():
    """kind 2: only the levels below 100 m count, so the target above 100 m does not move the loss."""
    n_h = len(HEIGHTS)
    gen = _gen179()
    c, t = torch.randn(4, 6), torch.randn(4, gen.n_out)
    t2 = t.clone()
    k0 = int((torch.tensor(HEIGHTS) < 100).sum())
    for v in range(len(PROFILE)):
        t2[:, v * n_h + k0 + 1:(v + 1) * n_h] += 3.0
    out = []
    for y in (t, t2):
        torch.manual_seed(7)
        out.append(gen.train_loss(c, y, dict(cfg={"m": 4}, kind=torch.full((4,), 2, dtype=torch.int8))))
    assert torch.allclose(out[0], out[1], rtol=1e-3)


def test_ri_margin_is_physical():
    """An isothermal layer with weak shear is stable; a dry-adiabatic one with strong shear is not."""
    n_h = len(HEIGHTS)
    gen = _gen179()
    dz = torch.diff(torch.tensor(HEIGHTS, dtype=torch.float32))
    x = torch.zeros(2, gen.n_out)
    x[0, 1:n_h] = 0.002 * dz
    x[1, 1:n_h] = 0.03 * dz
    x[:, 2 * n_h] = 288.0
    x[1, 2 * n_h + 1:3 * n_h] = -0.0098 * dz
    z = (x - gen.step_mean) / gen.step_sd
    r = gen._ri_margin(z, 2, gen._shear2(z, (0, 1)))
    assert (r[0] < 0.01).all() and (r[1] > 0.95).all()


def test_ttf_forward_safe_bounded_under_extreme_z():
    z = torch.tensor([-100.0, -5.0, 0.0, 5.0, 100.0])
    y = ttf_forward_safe(z, torch.tensor(0.3), torch.tensor(0.3), max_expo=6.0)
    assert torch.isfinite(y).all()
    assert (y[1:] >= y[:-1]).all()  # monotonic non-decreasing (clamped at extreme saturation)
    assert y[3] > y[2] > y[1]       # strictly increasing in active range


def test_claude3_downloads_gate_pass_and_fail():
    diag = {"real_lam99": 0.42, "real_lam995": 0.38, "real_ri_hi_shear": 0.08}
    noise = {"lam99_noise": 0.02, "lam995_noise": 0.02, "ri_hi_shear_noise": 0.01}
    m_pass = {
        "delta_crps_pct": 0.4,
        "baseline_lam99": 0.12, "after_lam99": 0.34,
        "baseline_lam995": 0.09, "after_lam995": 0.28,
        "baseline_ri_hi_shear": 0.22, "after_ri_hi_shear": 0.11,
        "nan_steps": 0, "grad_p99": 4.2, "peak_vram_gib": 8.4, **noise,
    }
    ok, reasons = evaluate_gate(diag, m_pass)
    assert ok is True and reasons == []

    m_fail = dict(m_pass, delta_crps_pct=1.8, peak_vram_gib=10.6)
    ok2, reasons2 = evaluate_gate(diag, m_fail)
    assert ok2 is False and len(reasons2) >= 2

    # a missing or non-finite value, an overshoot past the balloons and a gain inside the training noise must all fail
    for k in m_pass:
        for bad in ({q: v for q, v in m_pass.items() if q != k}, dict(m_pass, **{k: float("nan")})):
            ok3, r3 = evaluate_gate(diag, bad)
            assert not ok3 and k in r3[0]
    assert not evaluate_gate({}, m_pass)[0]
    assert not evaluate_gate(diag, dict(m_pass, after_lam99=0.95, after_lam995=0.95))[0]
    assert not evaluate_gate(diag, dict(m_pass, after_lam99=0.13, after_lam995=0.10))[0]
    assert not evaluate_gate(diag, dict(m_pass, after_ri_hi_shear=0.205))[0]

    # the base recipe trained a second time (real 2019-21 numbers): no new model in it, so it must fail on tails and Ri
    twin = {"delta_crps_pct": 0.029, "baseline_lam99": 0.2805, "after_lam99": 0.2754, "baseline_lam995": 0.2515, "after_lam995": 0.2425, "baseline_ri_hi_shear": 0.2435,
            "after_ri_hi_shear": 0.2413, "lam99_noise": 0.0051, "lam995_noise": 0.009, "ri_hi_shear_noise": 0.0022, "nan_steps": 0, "grad_p99": 0.6, "peak_vram_gib": 2.0}
    ok4, r4 = evaluate_gate({"real_lam99": 0.2286, "real_lam995": 0.1756, "real_ri_hi_shear": 0.1945}, twin)
    assert not ok4 and len(r4) == 2


def test_members_are_independent():
    """One member's draw must not depend on the other members' noise: the fair scores assume independent members (v2 diverged on this)."""
    gen = _gen179().eval()
    torch.manual_seed(3)
    c, e1, e2 = torch.randn(4, 6), torch.randn(4, 4, gen.noise_dim), torch.randn(4, 4, gen.noise_dim)
    e2[:, 0] = e1[:, 0]
    with torch.no_grad():
        a, b, one = gen(c, 4, eps=e1), gen(c, 4, eps=e2), gen(c, 1, eps=e1[:, :1])
    assert not torch.allclose(a[:, 1:], b[:, 1:], atol=1e-2)
    assert torch.allclose(a[:, 0], b[:, 0], atol=1e-4)
    assert torch.allclose(a[:, :1], one, atol=1e-4)


def test_level_score_and_height_heads():
    """v4: train.py's score on the summed levels reaches the loss, also on ground-swap rows; the per-height heads start as no change."""
    a, b = _gen179(), _gen179(level_score=2.0, height_heads=True)
    b.load_state_dict(a.state_dict(), strict=False)
    c, t = torch.randn(6, 6), torch.randn(6, a.n_out)
    score = lambda s, y, mixed=None: ((s.mean(1) - y) ** 2).mean()
    for kind in (None, torch.tensor([0, 0, 0, 2, 2, 2], dtype=torch.int8)):
        torch.manual_seed(7)
        la = a.train_loss(c, t, dict(cfg={"m": 4}, kind=kind))
        torch.manual_seed(7)
        lb = b.train_loss(c, t, dict(cfg={"m": 4}, kind=kind, score=score))
        assert lb > la / 2
    lb.backward()
    assert b.height_heads.weight.grad.abs().sum() > 0
    with pytest.raises(ValueError, match="level_score"):
        b.train_loss(c, t, {"cfg": {"m": 4}})
