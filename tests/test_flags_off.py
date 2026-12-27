"""Flags-off guard: a tiny fixed-seed training run must give exactly the numbers recorded before the Phase 2 changes.

`tests/golden_train.json` was written by the code of commit aa2e009 (before any Phase 2 edit) with
`python tests/test_flags_off.py --write`. If a later change moves these numbers while every new flag is off, that
change broke the old behaviour.
"""
import hashlib
import json
import os
import sys

import numpy as np
import torch

from tempest.generator.features import BASE_FEATURES, FEATURES, set_active
from tempest.generator.build_dataset import target_names
from tempest.generator.train import train

GOLDEN = os.path.join(os.path.dirname(__file__), "golden_train.json")


def run(extra_cfg=None, steep=False, **train_kw):
    set_active(BASE_FEATURES)                               # an earlier test may have loaded a model with other columns
    rng = np.random.default_rng(7)
    n = 6000
    cond = rng.normal(size=(n, len(FEATURES))).astype(np.float32)
    cond[:, FEATURES.index("year")] = np.repeat(np.arange(2000, 2012), n // 12)
    d = 4 * 44 + 3
    base = rng.normal(size=(n, d)).astype(np.float32) * 0.3
    base[:, :176] += cond[:, :1] * 0.5                      # something to learn
    base[:, 2 * 44] += 280                                   # T surface ~ 280 K so physical() is sane
    if steep:  # temperature falling 12 K/km above 2 km (all layers super-adiabatic), so the hinge has something to push on
        from tempest.profiles.to_heights import HEIGHTS
        base[:, 2 * 44 + 1:3 * 44] = (-12.0 * np.diff(HEIGHTS) / 1000.0)[None, :]
    year = cond[:, FEATURES.index("year")].astype(np.int16)
    cfg = dict(width=32, depth=2, noise_dim=4, batch=256, steps=40, eval_every=20, val_years=2, lr=2e-3, step_weight=0.5,
               val_rows=1000, **(extra_cfg or {}))
    torch.manual_seed(0)
    ck = train(cond, base, year, cfg, device="cpu", log=lambda *_: None, members=2,
               meta=dict(cond_names=list(FEATURES), target_names=target_names()), **train_kw)
    out = {}
    for k, m in enumerate(ck["members"]):
        h = hashlib.sha256()
        for name in sorted(m["state"]):
            h.update(m["state"][name].numpy().tobytes())
        out[f"member{k}"] = dict(val=[x[2] for x in m["history"]], train=[x[1] for x in m["history"]], sha=h.hexdigest()[:16])
    return out


def test_flags_off_matches_golden():
    got = run()
    want = json.load(open(GOLDEN, encoding="utf-8"))
    assert got == want


if __name__ == "__main__":
    if "--write" in sys.argv:
        with open(GOLDEN, "w", encoding="utf-8") as f:
            json.dump(run(), f, indent=1)
        print("wrote", GOLDEN)


def test_phase2_loss_flags_run_and_change_results():
    base = run()
    for extra in (dict(step_strides=[1, 2, 4, 8, 16]), dict(ema_decay=0.9)):
        got = run(extra)
        v = got["member0"]["val"] + got["member0"]["train"]
        assert np.isfinite(v).all(), extra
        assert got != base, extra
    steep0, steep1 = run(steep=True), run(dict(superadiabatic_weight=1.0), steep=True)
    assert np.isfinite(steep1["member0"]["val"]).all() and steep1 != steep0  # the hinge acts when layers are too steep
    assert run(dict(superadiabatic_weight=0.01)) == base                       # and does nothing when none are
    mean1 = run(dict(superadiabatic_weight=1.0, superadiabatic_on="mean"), steep=True)  # RA23f
    assert np.isfinite(mean1["member0"]["val"]).all() and mean1 != steep1


def test_shear_tail_flag_runs_changes_results_and_off_is_golden():
    got = run(dict(shear_tail_weight=0.3))
    assert np.isfinite(got["member0"]["val"]).all() and got != run()
    assert run(dict(shear_tail_weight=0.0)) == json.load(open(GOLDEN, encoding="utf-8"))


def test_bwind_flag_runs_changes_results_and_off_is_golden():        # T18
    got = run(dict(bwind_weight=0.3))
    assert np.isfinite(got["member0"]["val"]).all() and got != run()
    assert run(dict(bwind_weight=0.0)) == json.load(open(GOLDEN, encoding="utf-8"))


def test_spd_tail_flag_runs_changes_results_and_off_is_golden():     # T45
    got = run(dict(spd_tail_weight=0.5))
    assert np.isfinite(got["member0"]["val"]).all() and got != run()
    assert run(dict(spd_tail_weight=0.0)) == json.load(open(GOLDEN, encoding="utf-8"))


def test_low_level_flags_run_change_results_and_off_is_golden():       # C4b
    for extra in (dict(low_weight=3.0), dict(wind_vec_weight=0.5), dict(low_weight=3.0, wind_vec_weight=0.5, m=6)):
        got = run(extra)
        assert np.isfinite(got["member0"]["val"] + got["member0"]["train"]).all(), extra
        assert got != run(), extra
    assert run(dict(low_weight=1.0, wind_vec_weight=0.0)) == json.load(open(GOLDEN, encoding="utf-8"))


def test_conv_refinement_flag_runs_changes_results_and_off_is_golden():     # L26
    got = run(dict(conv_c=8, conv_layers=2, conv_k=3))
    assert np.isfinite(got["member0"]["val"] + got["member0"]["train"]).all() and got != run()
    assert run(dict(conv_c=0)) == json.load(open(GOLDEN, encoding="utf-8"))


def test_conv_refinement_starts_as_the_plain_network():
    import torch
    from tempest.generator.model import Generator
    torch.manual_seed(0)
    a = Generator(10, 3 * 5 + 2, noise_dim=4, width=16, depth=1)
    torch.manual_seed(0)
    b = Generator(10, 3 * 5 + 2, noise_dim=4, width=16, depth=1, conv=dict(C=4, layers=2, k=3, n_var=3, n_h=5))
    b.load_state_dict({k: v for k, v in a.state_dict().items()}, strict=False)
    x = torch.randn(6, 10)
    torch.manual_seed(1)
    ya = a(x, 3)
    torch.manual_seed(1)
    yb = b(x, 3)
    assert ya.shape == yb.shape == (6, 3, 17) and torch.allclose(ya, yb, atol=1e-6)         # zero-initialised output layer: identical at the start
    with torch.no_grad():
        b.conv_out.weight.add_(0.1)
    torch.manual_seed(1)
    yc = b(x, 3)
    assert not torch.allclose(yc[..., :15], ya[..., :15]) and torch.allclose(yc[..., 15:], ya[..., 15:])        # only the profile part changes, the surface columns do not


def test_br4_attention_refinement_starts_plain_sees_all_heights_and_trains():
    import torch
    from tempest.generator.model import Generator
    torch.manual_seed(0)
    a = Generator(10, 3 * 5 + 2, noise_dim=4, width=16, depth=1)
    torch.manual_seed(0)
    b = Generator(10, 3 * 5 + 2, noise_dim=4, width=16, depth=1, conv=dict(C=8, layers=2, k=3, n_var=3, n_h=5, attn=2))
    b.load_state_dict(a.state_dict(), strict=False)
    x = torch.randn(6, 10)
    torch.manual_seed(1); ya = a(x, 3)
    torch.manual_seed(1); yb = b(x, 3)
    assert torch.allclose(ya, yb, atol=1e-6)                                                  # zero-init output: the plain network at the start
    with torch.no_grad():
        b.conv_out.weight.normal_()
        h = torch.randn(2, 16); out = torch.zeros(2, 17); out2 = out.clone(); out2[:, 0] = 5.0     # change var 0 at the lowest height only
        d = (b._conv(h, out2) - b._conv(h, out)).reshape(2, -1)[:, :15].reshape(2, 3, 5)
    assert d[:, :, 4].abs().max() > 1e-4                                                      # reaches the top height (k=3 conv would not)
    got = run(dict(conv_c=8, conv_layers=1, conv_attn=2))
    assert np.isfinite(got["member0"]["val"] + got["member0"]["train"]).all() and got != run(dict(conv_c=8, conv_layers=1))


def test_lowrank_noise_starts_plain_then_adds_smooth_level_correlated_noise():     # REBUILD T3
    from tempest.generator.model import Generator
    kw = dict(noise_dim=4, width=16, depth=1)
    torch.manual_seed(0)
    a = Generator(10, 3 * 5 + 2, **kw)
    torch.manual_seed(0)
    b = Generator(10, 3 * 5 + 2, **kw, lowrank=dict(K=2, L=3, n_var=3, height=[0, 100, 300, 1000, 3000]))
    b.load_state_dict(a.state_dict(), strict=False)
    x = torch.randn(6, 10)
    torch.manual_seed(1)
    ya = a(x, 3)
    torch.manual_seed(1)
    yb = b(x, 3)
    assert torch.allclose(ya, yb, atol=1e-6)                       # zero-initialised: the plain network at the start
    with torch.no_grad():
        b.lr_net.bias.normal_()
    d = b._lowrank(torch.zeros(6, 3, 16), 17)
    assert d.shape == (6, 3, 17) and (d[..., 15:] == 0).all()        # only the profile columns move
    prof = d[..., :15].view(6, 3, 3, 5).cumsum(-1)                   # step columns back to the profile
    assert torch.linalg.matrix_rank(prof.reshape(-1, 15)) <= 2       # K = 2 noise numbers -> rank-2 perturbation
    assert run(dict(lowrank_k=0)) == json.load(open(GOLDEN, encoding="utf-8"))


def test_inv_tail_flag_runs_changes_results_and_off_is_golden():     # RA78d
    got = run(dict(inv_tail_weight=0.5))
    assert np.isfinite(got["member0"]["val"] + got["member0"]["train"]).all() and got != run()
    assert run(dict(inv_tail_weight=0.0)) == json.load(open(GOLDEN, encoding="utf-8"))


def test_ri_flag_runs_changes_results_and_off_is_golden():     # BR5
    got = run(dict(ri_weight=0.3))
    assert np.isfinite(got["member0"]["val"] + got["member0"]["train"]).all() and got != run()
    assert run(dict(ri_weight=0.0)) == json.load(open(GOLDEN, encoding="utf-8"))


def test_ri_wind_only_runs_and_differs_from_full_ri():     # BR5c
    got = run(dict(ri_weight=0.3, ri_wind_only=True))
    assert np.isfinite(got["member0"]["val"] + got["member0"]["train"]).all() and got != run(dict(ri_weight=0.3))
    assert run(dict(ri_wind_only=True)) == json.load(open(GOLDEN, encoding="utf-8"))   # inert while ri_weight = 0


def test_br2_bridge_input_starts_plain_is_constant_at_inference_and_trains():     # BR2
    from tempest.generator.model import Generator
    torch.manual_seed(0)
    a = Generator(10, 17, noise_dim=4, width=16, depth=1)
    torch.manual_seed(0)
    b = Generator(10, 17, noise_dim=4, width=16, depth=1, ddm=dict(n=17))
    b.load_state_dict(a.state_dict(), strict=False)
    x = torch.randn(6, 10)
    torch.manual_seed(1); ya = a(x, 3)
    torch.manual_seed(1); yb = b(x, 3)
    assert torch.allclose(ya, yb, atol=1e-6)                                     # zero-init: the plain network at the start
    with torch.no_grad():
        b.ddm_in.weight.normal_()
    end = torch.cat([torch.zeros(6, 17), torch.ones(6, 1)], -1)
    torch.manual_seed(1); y0 = b(x, 3)
    torch.manual_seed(1); y1 = b(x, 3, xs=end)
    torch.manual_seed(1); y2 = b(x, 3, xs=torch.cat([torch.randn(6, 17), torch.zeros(6, 1)], -1))
    assert torch.allclose(y0, y1) and not torch.allclose(y0, y2)                 # default = the s = 1 end; a target state moves the output
    got = run(dict(ddm_p=0.5))
    assert np.isfinite(got["member0"]["val"] + got["member0"]["train"]).all() and got != run()
    assert run(dict(ddm_p=0.0)) == json.load(open(GOLDEN, encoding="utf-8"))


def test_br16_regime_head_starts_plain_then_switches_per_member():     # BR16
    from tempest.generator.model import Generator
    torch.manual_seed(0)
    a = Generator(10, 17, noise_dim=4, width=16, depth=1)
    b = Generator(10, 17, noise_dim=4, width=16, depth=1, regime=dict(tau=4.0))
    miss, extra = b.load_state_dict(a.state_dict(), strict=False)
    assert not extra and sorted(miss) == ["regime_gate.bias", "regime_gate.weight", "regime_out.bias", "regime_out.weight"]
    x = torch.randn(6, 10)
    torch.manual_seed(1); ya = a(x, 3)
    torch.manual_seed(1); yb = b(x, 3)
    assert torch.allclose(ya, yb, atol=1e-6)                                     # zero-init: the plain network at the start
    with torch.no_grad():
        b.regime_gate.weight.normal_(); b.regime_out.bias.fill_(1.0)
    torch.manual_seed(1); yc = b(x, 3)
    d = (yc - ya)[..., 0]                                                        # = p per member, p in (0, 1)
    assert ((d >= -1e-6) & (d <= 1 + 1e-6)).all() and d.std() > 0.01                        # the switch differs between members


def test_br16b_lr_mult_unit_factor_is_bit_identical_and_other_factor_changes():
    want = json.load(open(GOLDEN, encoding="utf-8"))
    assert run({"lr_mult": {"no_such_prefix": 10.0}}) == want   # nothing matches: one x1 group, same order as before
    assert run({"lr_mult": {"": 1.0}}) == want
    got = run({"lr_mult": {"head": 0.0}})                        # frozen head (lr 0) must change the result
    assert got["member0"]["sha"] != want["member0"]["sha"]


def test_trop_z_flag_runs_changes_results_and_off_is_golden():       # V3 E5 / C4
    got = run(dict(trop_z_weight=0.3))
    assert np.isfinite(got["member0"]["val"]).all() and got != run()
    assert run(dict(trop_z_weight=0.0)) == json.load(open(GOLDEN, encoding="utf-8"))


def test_pair_flag_off_is_golden():                                     # V3 C5: pair_weight 0 draws nothing extra
    assert run(dict(pair_weight=0.0, pair_batch=64, pair_tau0=30.0)) == json.load(open(GOLDEN, encoding="utf-8"))


def test_cond_jitter_flag_runs_changes_results_and_off_is_golden():     # V3 s1.97e
    got = run(dict(cond_jitter_std=0.05))
    assert np.isfinite(got["member0"]["val"] + got["member0"]["train"]).all() and got != run()
    assert run(dict(cond_jitter_std=0.0)) == json.load(open(GOLDEN, encoding="utf-8"))


def test_row_weight_runs_changes_results_and_off_is_golden():     # V3 s1.97d OHEM
    from tempest.generator.train import row_weight_rows
    w = np.ones(6000); w[::5] = 2.0
    got = run(row_weight=w)
    assert np.isfinite(got["member0"]["val"] + got["member0"]["train"]).all() and got != run()
    assert run(row_weight=None) == json.load(open(GOLDEN, encoding="utf-8"))
    import tempfile, os, pytest
    f = os.path.join(tempfile.mkdtemp(), "w.npy"); np.save(f, w)
    assert (row_weight_rows(f, 6000, slice(10, 20)) == w[10:20]).all()
    with pytest.raises(AssertionError):
        row_weight_rows(f, 5999, slice(None))
