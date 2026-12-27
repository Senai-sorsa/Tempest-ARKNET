"""PC2 V4 opt-ins: ASH-L temperature chart, N-scaled shear and the joint (u, v, T) loss: the algebra, the warm start, and off = the same weights."""
import math

import numpy as np
import pytest
import torch

from tempest.generator import ashl
from tempest.generator.model import Generator, afcrps, energy_score
from tempest.profiles.to_heights import HEIGHTS
from test_v3_mr30_mr31_train import fit, same

H = len(HEIGHTS)
Z = torch.tensor(np.asarray(HEIGHTS, float))


def profiles(n, seed=0, dtype=torch.float64):
    g = torch.Generator().manual_seed(seed)
    T = 288 - 6.5e-3 * Z.clamp(max=11000) + 4 * torch.randn(n, 1, generator=g, dtype=torch.float64)
    return (T + torch.randn(n, H, generator=g, dtype=torch.float64).cumsum(-1) * .3).to(dtype)


def test_decode_inverts_encode_and_meets_any_anchor():
    T, gz = profiles(200), ashl.geopotential_z(Z, torch.linspace(-50, 4000, 200, dtype=torch.float64))
    Ta, s = ashl.encode(T, gz)
    back, lam = ashl.decode(Ta, s, gz)
    assert (back - T).abs().max() < 1e-9 and lam.abs().max() < 1e-9            # a real profile needs no shift
    odd, lam = ashl.decode(Ta + 3 * torch.randn_like(Ta), s + torch.randn_like(s), gz)
    assert torch.isfinite(odd).all() and lam.abs().max() > .1
    Tb = Ta + 3
    odd, _ = ashl.decode(Tb, s + torch.randn_like(s), gz)
    assert (odd[:, ashl.anchor_index()] - Tb).abs().max() < 1e-9               # closed form: the anchors are met whatever s is


def test_log_mean_pressure_is_exact_for_a_linear_layer():
    a = torch.tensor([250., 250., 250., 300.], dtype=torch.float64)
    b = torch.tensor([250., 250.0001, 240., 200.], dtype=torch.float64)
    want = torch.where(a == b, a, (a - b) / torch.log(a / b).where(a != b, torch.ones_like(a)))
    torch.testing.assert_close(ashl.log_mean(a, b), want, rtol=1e-9, atol=0)
    lapse, gz = 6.5e-3, ashl.geopotential_z(Z)
    Tv = 288.15 - lapse * gz
    lnp = ashl.ln_pressure(Tv[None], gz[None], torch.tensor([math.log(1000.)], dtype=torch.float64))[0]
    exact = math.log(1000.) + ashl.G0 / (ashl.RD * lapse) * torch.log(Tv / Tv[0])
    torch.testing.assert_close(lnp, exact, rtol=0, atol=1e-10)


def nets(**on):
    """A plain net and the same weights with a chart. Targets: u, v, T, RH steps + 3 surface columns."""
    T = profiles(500, dtype=torch.float32)
    d = torch.cat([T[:, :1], T.diff(dim=-1)], 1)
    tm, ts = torch.zeros(4 * H), torch.full((4 * H,), 2.)
    tm[2 * H:3 * H], ts[2 * H:3 * H] = d.mean(0), d.std(0)
    kw = dict(cols=[0, H, 2 * H], tm=tm.tolist(), ts=ts.tolist(), elev=[1, 300., 400.])
    if "ashl" in on:
        kw["ashl"] = dict(sd=[5.] * 9)
    if "nshear" in on:
        kw["nshear"] = dict(ref=[2e-4] * (H - 1), zmin=1000., floor=.2, cap=9.)
    kw["stable"] = "stable" in on
    torch.manual_seed(1)
    a = Generator(5, 4 * H + 3, 8, 32, 2)
    torch.manual_seed(1)
    b = Generator(5, 4 * H + 3, 8, 32, 2, chart=kw)
    miss, extra = b.load_state_dict(a.state_dict(), strict=False)
    assert bool(miss) == bool(kw.keys() & {"ashl", "nshear"}) and all(k.startswith("chart.") for k in miss) and not extra
    return a, b, torch.randn(6, 5), torch.randn(6 * 4, 8)


@pytest.mark.parametrize("on", [("ashl",), ("nshear",), ("ashl", "nshear")])
def test_a_warm_start_gives_the_same_samples_and_the_same_noise(on):
    a, b, c, e = nets(**dict.fromkeys(on))
    torch.testing.assert_close(b(c, 4, eps=e), a(c, 4, eps=e), rtol=0, atol=2e-3)
    torch.manual_seed(3); x = a(c, 4)
    torch.manual_seed(3); y = b(c, 4)
    torch.testing.assert_close(y, x, rtol=0, atol=2e-3)
    assert torch.equal(y[..., 3 * H:], x[..., 3 * H:])                        # RH and the surface columns are not touched
    if on == ("ashl",):
        assert torch.equal(y[..., :2 * H], x[..., :2 * H]) and b.chart.lam_sd < 1e-2


def test_the_chart_moves_t_and_keeps_its_closure():
    a, b, c, e = nets(ashl=1)
    with torch.no_grad():
        b.chart.b[9:] = torch.randn(H - 1) * .3                               # layer numbers only: the anchors stay
    f = lambda x: (x[..., 2 * H:3 * H] * b.chart.ts[2 * H:3 * H] + b.chart.tm[2 * H:3 * H]).cumsum(-1)
    x, y = f(a(c, 4, eps=e)), f(b(c, 4, eps=e))
    assert (y - x).abs().max() > .05
    assert (y - x)[..., ashl.anchor_index()].abs().max() < 5e-3
    with torch.no_grad():
        b.chart.b[:9] = .2                                                    # .2 sd of 5 K at every anchor = +1 K
    assert ((f(b(c, 4, eps=e)) - x)[..., ashl.anchor_index()] - 1).abs().max() < 5e-3


def test_stable_law_keeps_block_thickness_ground_and_stable_layers():
    a, b, c, e = nets(stable=1)
    x, y = a(c, 4, eps=e), b(c, 4, eps=e)
    keep = [i for i in range(x.shape[-1]) if not 2 * H + 9 <= i < 3 * H]      # all but the T steps above 1 km
    assert torch.equal(x[..., keep], y[..., keep])
    dz, ix = Z.diff(), ashl.anchor_index()
    T = profiles(200)
    D = T.diff(dim=-1) + ashl.GAMMA_D * dz + .4 * torch.randn(200, H - 1, dtype=torch.float64)
    new = ashl.stable_law(D, dz, ix)
    for i, j in zip(ix[:-1], ix[1:]):
        torch.testing.assert_close(new[:, i:j].sum(-1), D[:, i:j].sum(-1), rtol=0, atol=1e-5)
    assert (D[:, 8:] < 0).any() and (new[:, 8:] < 0).sum() < .5 * (D[:, 8:] < 0).sum()   # above 1 km, where the net uses it
    calm = (ashl.GAMMA_D - 6e-3) * dz                                         # lapse 6 K/km everywhere
    assert (ashl.stable_law(calm[None], dz, ix) - calm).abs().max() < 1e-4


def test_shear_gain_floor_ground_and_detached_n2():
    a, b, c, e = nets(nshear=1)
    n = torch.rand(7, H - 1) * 2e-3 - 5e-4
    with torch.no_grad():
        b.chart.a.fill_(50.)                                                  # tanh -> 1: a = 1 - floor
    g2 = b.chart.shear_gain(n) ** 2
    low = np.asarray(HEIGHTS)[:-1] < 1000
    assert torch.equal(g2[:, low], torch.ones_like(g2[:, low]))
    up = g2[:, ~low]
    assert up.min() >= .2 - 1e-6 and up.max() <= 1 + .8 * 8 + 1e-5
    assert (g2[:, ~low][n[:, ~low] <= 0] - .2).abs().max() < 1e-6             # no stability left: the floor
    x = b(c, 4, eps=e)
    x[..., :2 * H].pow(2).sum().backward()
    gT = b.head[1].weight.grad[2 * H:3 * H]
    assert gT.abs().max() == 0                                                # the wind loss gives the T outputs no gradient
    with pytest.raises(ValueError):
        ashl.ThermoChart(8, dict(cols=[0, H, 2 * H], tm=[0.] * 4 * H, ts=[1.] * 4 * H, nshear=dict(ref=[1.] * (H - 1), zmin=0, floor=0., cap=9)))


def test_chart_loss_masks_and_is_smallest_for_the_truth():
    T = profiles(4000, dtype=torch.float32)
    d = torch.cat([T[:, :1], T.diff(dim=-1)], 1)
    sgz = ashl.GAMMA_D * ashl.geopotential_z(Z).diff().float()
    y, s = d[:800], d[800:4000].reshape(800, 4, H)
    crps = lambda a, b: afcrps(a, b, 1.)
    good = ashl.chart_loss(s, y, sgz, crps, 0.)
    assert good < ashl.chart_loss(s * torch.tensor([1.] + [1.3] * (H - 1)), y, sgz, crps, 0.)
    s = s.clone().requires_grad_()
    keep = torch.arange(H - 1)[None].expand(800, -1) < 10
    ashl.chart_loss(s, y, sgz, crps, .05, keep).backward()
    assert s.grad[..., 11:].abs().max() == 0 and s.grad[..., 1:11].abs().max() > 0


def joint(n, seed, rho=.8):
    """(n, 3, H) standardised levels with u-T correlation rho and smooth columns, and their steps."""
    g = torch.Generator().manual_seed(seed)
    w = torch.randn(n, 3, H, generator=g).cumsum(-1) / torch.arange(1, H + 1).sqrt()
    w[:, 2] = rho * w[:, 0] + math.sqrt(1 - rho ** 2) * w[:, 2]
    return w, torch.cat([w[..., :1], w.diff(dim=-1)], -1)


@pytest.mark.parametrize("which", ["w_es", "w_slice", "w_vs"])
def test_joint_terms_prefer_the_true_joint(which):
    z, d = joint(4000, 0)
    J = ashl.JointLoss([0, 1, 2], z, d, "cpu")
    w = {**dict(w_es=0., w_slice=0., w_vs=0.), which: 1.}
    crps = lambda a, b: afcrps(a, b, 1.)
    f = lambda rho: J.terms(joint(12000, 1, rho)[0].view(3000, 4, 3, H), joint(3000, 2)[0], joint(12000, 1, rho)[1].view(3000, 4, 3, H), joint(3000, 2)[1],
                            crps, energy_score, **w)
    right, wrong = f(.8), f(0.)                                                # same marginals, only the u-T link differs
    assert right < wrong
    assert f(.8) == right


def test_joint_variogram_term_has_no_member_count_bias():
    z, d = joint(4000, 0)
    J = ashl.JointLoss([0, 1, 2], z, d, "cpu")
    y, dy = joint(2000, 2)
    def f(m):
        s, ds = joint(2000 * m, 5 + m)
        return float(J.terms(s.view(2000, m, 3, H), y, ds.view(2000, m, 3, H), dy, None, energy_score, 0., 0., 1.))
    assert abs(f(2) / f(16) - 1) < .04
    with pytest.raises(ValueError):
        f(1)


NSH = dict(nshear=True, nshear_floor=.3)


def test_off_is_bit_for_bit_and_every_option_trains(tmp_path):
    ref = fit(tmp_path, "a.pt")
    assert same(ref, fit(tmp_path, "b.pt", ashl=False, chart_loss_weight=0., nshear=False, joint_es_weight=0., joint_slice_weight=0., joint_vs_weight=0.))
    assert "chart" not in ref["model_kw"]
    for i, kw in enumerate([dict(stable_law=True), dict(ashl=True), dict(ashl=True, chart_loss_weight=.25, **NSH), NSH, dict(joint_es_weight=.3),
                            dict(joint_slice_weight=.5), dict(joint_vs_weight=.5), dict(ashl=True, chart_loss_weight=.25, fill_mask=True, joint_es_weight=.3, joint_vs_weight=.5, joint_slice_weight=.5)]):
        r = fit(tmp_path, f"o{i}.pt", **kw)
        assert all(torch.isfinite(v).all() for v in r["state"].values() if v.is_floating_point()), kw
        shared = [k for k in ref["state"] if ref["state"][k].is_floating_point()]
        assert any(not torch.equal(ref["state"][k], r["state"][k]) for k in shared), kw
        assert any(k.startswith("chart.") for k in r["state"]) == ("ashl" in kw or "nshear" in kw)


def test_a_plain_checkpoint_starts_a_chart_run_and_the_sampler_rebuilds_it(tmp_path):
    from tempest.generator.sample import Sampler
    fit(tmp_path, "a.pt")
    kw = dict(init=str(tmp_path / "a.pt"), ashl=True, **NSH)
    r = fit(tmp_path, "b.pt", **kw)
    assert r["state"]["chart.b"].abs().max() > 0 and r["state"]["chart.a"].abs().max() > 0
    assert r["model_kw"]["chart"]["nshear"]["floor"] == .3
    Sampler(str(tmp_path / "b.pt"), device="cpu")


@pytest.mark.parametrize("kw", [dict(chart_loss_weight=.2), dict(ashl=True, anom_clim=True), dict(nshear=True, nshear_floor=0.),
                                dict(joint_vs_weight=.5, m=1), dict(ashl=True, arch="tokens")])
def test_refusals(tmp_path, kw):
    with pytest.raises(ValueError):
        fit(tmp_path, "x.pt", **kw)
