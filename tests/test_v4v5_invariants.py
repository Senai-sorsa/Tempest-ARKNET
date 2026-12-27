"""V4 pass 1: invariants INV-01 .. INV-10 of the integration brief, and the opt-in hygiene switches. CPU only, no data files."""
import math
import os
import tomllib

import numpy as np
import pytest
import torch

from tempest.generator.b101_loss import csig_mmd2, fes1, fGVS_lin_k16, gvs_edges, ko_cosine_norm_csig_mmd_fp32, t_6dof
from tempest.generator.cno_haart import CnoHaarT, haar2, ihaar2, student_t_bounded
from tempest.generator.coupled_simformer_sda import ObsSpaceKalmanSDA_Joseph, SimformerDropoutScheduler, lat_damp, thermal_wind_shear
from tempest.generator.film_sa07 import DRIVERS, HeteroFiLM1D, RiShear, ri_shear_var
from tempest.physics import constants as K
from tempest.physics import spine_hydro_ashl as sp
from tempest.profiles.to_heights import HEIGHTS
from tests.test_flags_off import run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIGS = ("b4_01_tie", "b4_01", "b1_01", "b6_01", "b2_01_base", "b2_01", "stack_core_s2")
CNO = ("b2_01_base", "b2_01", "stack_core_s2")


def _cfg(name):
    with open(os.path.join(ROOT, "configs", "v4", name + ".toml"), "rb") as f:
        return tomllib.load(f)


# INV-01: layer mean temperature
def test_log_mean_t_value_and_gradient_at_a_tie():
    a = torch.tensor([250.0, 250.0, 220.0], dtype=torch.float64, requires_grad=True)
    b = torch.tensor([250.0, 250.0 + 5e-5, 260.0], dtype=torch.float64, requires_grad=True)
    m = sp.log_mean_t_torch_dw(a, b)
    m.sum().backward()
    assert abs(float(a.grad[0]) - 0.5) < 1e-12 and abs(float(b.grad[0]) - 0.5) < 1e-12
    assert torch.isfinite(a.grad).all() and torch.isfinite(b.grad).all()
    assert abs(float(m[2]) - 40.0 / math.log(260.0 / 220.0)) < 1e-10
    lo, hi = (sp.log_mean_t_torch_dw(torch.tensor(250.0, dtype=torch.float64), torch.tensor(250.0 + d, dtype=torch.float64)) for d in (0.99e-4, 1.01e-4))
    assert abs(float(hi - lo) - 1e-6) < 1e-6                       # no jump where the series takes over (log() roundoff at d = 1e-4 K is 1e-7 K)


# INV-02: isothermal column on the log-pressure grid and through the height adapter
def test_spine_geopotential_matches_the_isothermal_column():
    Z, p = sp.logp_grid_256()
    assert len(Z) == 256 and float(p[0]) == K.P0 and abs(float(p[-1]) - K.P0 * math.exp(-11.5)) < 1e-9
    phi = sp.spine_geopotential(torch.full((2, 256), 250.0, dtype=torch.float64), Z)
    assert torch.allclose(phi, (K.R_D * 250.0 * Z).expand(2, -1), rtol=1e-12)
    lnp = sp.z_to_zagl_adapter(torch.log(p).expand(2, -1), phi, [0.0, 5000.0, 60000.0])
    want = math.log(K.P0) - torch.tensor([0.0, 5000.0, 60000.0], dtype=torch.float64) * K.G0 / (K.R_D * 250.0)
    assert torch.allclose(lnp[0], want, atol=1e-9)


# INV-03: ASH-L chart
def test_ashl_clamp_round_trip_and_closure():
    assert math.isclose(0.1 * math.sinh(7.5), 90.4021, abs_tol=1e-3)
    x = torch.tensor([-90.0, -1.0, 0.0, 1e-3, 45.0, 90.0], dtype=torch.float64)
    assert torch.allclose(sp.ashl_fwd_inv_7p5(x), x, rtol=1e-10, atol=1e-12)
    far = sp.ashl_fwd_inv_7p5(torch.tensor([1e30, -1e30, 1e3]))
    assert torch.isfinite(far).all() and float(far.abs().max()) < 90.41
    torch.manual_seed(0)
    s = (torch.randn(16, 43, dtype=torch.float64) * 4).clamp(-7.5, 7.5)
    ix, C = [0, 7, 20, 43], torch.randn(16, 3, dtype=torch.float64) * 30
    m = 0.1 * torch.sinh(sp.ashl_close(s, C, ix))
    got = torch.stack([m[:, a:b].sum(-1) for a, b in zip(ix[:-1], ix[1:])], -1)
    assert torch.allclose(got, C, atol=1e-7)
    A, B = (0.1 * f(s[:, :7]).sum(-1) for f in (torch.sinh, torch.cosh))        # the formula of the brief, first interval
    lam = torch.asinh(C[:, 0] / torch.sqrt(B ** 2 - A ** 2)) - torch.atanh(A / B)
    ok = (A / B).abs() < 0.999
    assert ok.any() and torch.allclose((sp.ashl_close(s, C, ix) - s)[ok, 0], lam[ok], atol=1e-6)


def test_thermo_chart_uses_the_configured_clamp():
    from tempest.generator.ashl import ThermoChart
    import inspect
    assert 'get("clamp", 15)' in inspect.getsource(ThermoChart.__init__)          # default = PC2 T3
    assert all(_cfg(n)["ashl_clamp"] == 7.5 for n in ("b4_01", "b4_01_tie", "stack_core_s2"))
    assert _cfg("b4_01_tie")["chart_loss_weight"] == 0.0


def test_dequantise_stays_inside_half_a_step():
    d = sp.dequantise(torch.full((20000,), 250.0, dtype=torch.float64)) - 250.0
    assert float(d.abs().max()) <= 0.05 and abs(float(d.std()) - 0.1 / math.sqrt(12)) < 1e-3


def test_at_sm_crps_needs_its_heights_and_rewards_the_right_law():
    z = torch.arange(35000.0, 80501.0, 500.0, dtype=torch.float64)
    torch.manual_seed(0)
    wave = lambda *s: 5 * torch.sin(2 * math.pi * z / 5000.0 + 6.283 * torch.rand(*s, 1, dtype=torch.float64)) * (1 + 0.3 * torch.randn(*s, 1, dtype=torch.float64))
    y = 230 + wave(200)
    assert float(sp.at_sm_crps(230 + wave(200, 8), y, z)) < float(sp.at_sm_crps(230 + 0.2 * wave(200, 8), y, z))
    with pytest.raises(ValueError):
        sp.at_sm_crps(torch.zeros(2, 4, 44), torch.zeros(2, 44), torch.tensor(np.asarray(HEIGHTS, np.float32)))


# INV-04: signature MMD
def test_csig_mmd_bounds_and_kernel():
    torch.manual_seed(0)
    x, y = torch.randn(16, 6, 44).cumsum(-1), torch.randn(16, 44).cumsum(-1)
    for a in (x, x * 100, x + 50, torch.zeros_like(x)):
        v = float(ko_cosine_norm_csig_mmd_fp32(a, y))
        assert 0.0 <= v <= 2.0
    assert ko_cosine_norm_csig_mmd_fp32(y[:, None].expand(-1, 6, -1), y).abs() < 1e-5             # members = truth
    from tempest.generator.b101_loss import sig_kernel
    P = torch.randn(12, 11, 2, dtype=torch.float64).cumsum(1)
    i, j = torch.meshgrid(torch.arange(12), torch.arange(12), indexing="ij")
    G = sig_kernel(P[i.flatten()], P[j.flatten()]).view(12, 12)
    assert torch.allclose(G, G.T, atol=1e-9) and float(torch.linalg.eigvalsh(G).min()) > -1e-8 * float(G.max())


# INV-05: the linear graph variogram is the pair U-statistic
def test_fgvs_equals_the_pair_u_statistic():
    torch.manual_seed(0)
    x, y = torch.randn(3, 5, 44, dtype=torch.float64), torch.randn(3, 44, dtype=torch.float64)
    i, j, w = gvs_edges(1, 44, 16, cross=False)
    g = lambda a: ((a[..., i] - a[..., j]) ** 2 + 1e-6) ** 0.25
    d = g(x) - g(y)[:, None]
    U = sum(d[:, a] * d[:, b] for a in range(5) for b in range(5) if a != b) / 20
    assert torch.allclose(fGVS_lin_k16(x, y), (U * torch.as_tensor(w)).mean(), rtol=1e-12)


def test_fes1_is_fair():
    torch.manual_seed(0)
    y = torch.randn(20000, 6)
    a, b = (float(fes1(torch.randn(20000, M, 6), y)) for M in (2, 12))
    assert abs(a - b) < 0.02                                      # the mean does not depend on the member count


def test_t6dof_drift_of_a_uniform_wind():
    z = torch.tensor(np.asarray(HEIGHTS, float))
    u, T = torch.full((1, 44), 10.0, dtype=torch.float64), torch.full((1, 44), 250.0, dtype=torch.float64)
    q = t_6dof(u, u * 0, T, torch.tensor([101325.0], dtype=torch.float64), z)
    up = float(z[-1] - z[0]) / 450.0 * 10
    assert float(q[0, 0]) > up and float(q[0, 1]) < 1e-2 and torch.isfinite(q).all()
    assert abs(float(t_6dof(2 * u, u * 0, T, torch.tensor([101325.0], dtype=torch.float64), z)[0, 0]) / float(q[0, 0]) - 2) < 1e-6


# INV-06: guidance locked
@pytest.mark.parametrize("bad", [0.0, 0.99, 1.5])
def test_cfg_other_than_one_is_refused(bad):
    with pytest.raises(ValueError):
        CnoHaarT(8, 179, cno=dict(cfg=bad))


def test_configs_keep_cfg_one_and_the_split():
    for n in CONFIGS:
        c = _cfg(n)
        assert "max_year" not in c or c["max_year"] <= 2018
        assert os.path.exists(os.path.join(ROOT, c["base"]))
        if n in CNO:
            assert c["s25"]["cfg"] == 1.0 and c["s25"]["score_rows"] == 64
    assert _cfg("stack_core_s2")["b101_weight"] == 1.0 and _cfg("stack_core_s2")["chart_loss_weight"] == 0.05 and _cfg("stack_core_s2")["data_weight"] == 0.85


# INV-07: noise
def test_haar_student_t_noise():
    torch.manual_seed(0)
    x = torch.randn(5, 48, dtype=torch.float64)
    assert torch.allclose(ihaar2(*haar2(x)), x, atol=1e-12)
    assert float(student_t_bounded((400000,)).abs().max()) <= 25.0
    n = CnoHaarT(8, 179, cno=dict(base_ch=16)).noise(40000, "cpu")
    assert float(n.abs().max()) <= 25.0 and float((n.std(0) - 1).abs().max()) < 0.05


# INV-08: constants
def test_constants():
    assert K.CP == 1004.68 and K.G0 == 9.80665 and K.P0 == 1e5
    assert abs(K.GAMMA_D - K.G0 / K.CP) < 1e-15 and abs(K.KAPPA - K.R_D / K.CP) < 1e-15


# INV-09: Kalman update
def test_joseph_update():
    k = ObsSpaceKalmanSDA_Joseph(dim=16, top=10)
    z = torch.arange(16.0, dtype=torch.float64)
    P = 4 * torch.exp(-(z[:, None] - z[None]).abs() / 5)
    ix = [0, 2, 4, 6]
    P2, G, mu = k.update(P, ix, 0.5, mu=torch.zeros(16), y=torch.ones(4))
    assert torch.equal(torch.diagonal(P2)[10:], torch.diagonal(P)[10:]) and torch.equal(mu[10:], torch.zeros(6, dtype=torch.float64))   # top_var_ratio = 1
    assert float(torch.linalg.eigvalsh(P2).min()) > 0 and (torch.diagonal(P2)[:10] <= torch.diagonal(P)[:10] + 1e-12).all()
    full, G0, _ = ObsSpaceKalmanSDA_Joseph(16).update(P, ix, 0.5)
    H = torch.eye(16, dtype=torch.float64)[ix]
    assert torch.allclose(full, (torch.eye(16, dtype=torch.float64) - G0 @ H) @ P, atol=1e-10)       # optimal gain: equals the short form
    v = ObsSpaceKalmanSDA_Joseph(dim=16).posterior_diag_var(torch.ones(16), torch.arange(16) < 8)
    assert torch.allclose(v[:8], torch.full((8,), 0.1 / 1.1, dtype=torch.float64)) and torch.equal(v[8:], torch.ones(8, dtype=torch.float64))


# INV-10: memory. Bytes the backward pass keeps, counted on the real net; fp16 halves them on the GPU (measured there: 5.6 GiB peak for the base config)
def test_cno_memory_estimate():
    c = _cfg("b2_01")
    net = CnoHaarT(168, 179, cno=c["s25"])
    seen = {}

    def pack(t):
        seen[t.untyped_storage().data_ptr()] = t.untyped_storage().nbytes()
        return t
    keep = []
    with torch.autograd.graph.saved_tensors_hooks(lambda t: (keep.append(t), pack(t))[1], lambda t: t):
        net.denoise(net.noise(4, "cpu"), torch.ones(4), torch.zeros(4, 168))
    params = {p.untyped_storage().data_ptr() for p in net.parameters()}
    per_row = sum(b for a, b in seen.items() if a not in params) / 4
    calls = c["batch"] + c["s25"]["score_rows"] * 4 * (2 * c["s25"]["score_steps"] - 1)
    assert calls * per_row / 2 / 2 ** 30 + 1.0 <= 10.0


# B6-01 parts
def test_film_and_ri_shear_start_as_identity():
    torch.manual_seed(0)
    x, c = torch.randn(4, 3, 179), torch.randn(4, 12)
    assert torch.equal(HeteroFiLM1D(179, dict(cols=list(range(7))))(x, c), x)
    kw = dict(cols=[0, 44, 88], tm=np.zeros(179), ts=np.ones(179), z=np.asarray(HEIGHTS, float), ref=np.full(43, 1e-4), fcols=list(range(7)))
    r = RiShear(kw)
    assert torch.allclose(r(x, c), x, atol=0)
    n2 = torch.zeros(1, requires_grad=True)
    assert not ri_shear_var(n2, 1.0).requires_grad                                                    # N^2 carries no gradient
    assert float(ri_shear_var(torch.zeros(1), 315.7)) == pytest.approx(3.9867, abs=1e-3)


def test_dropout_and_thermal_wind():
    d = SimformerDropoutScheduler(["clim_a", "x", "pad_b"], 0.5, ramp=10)
    c = torch.ones(4000, 3)
    out = d(c, 10)
    assert torch.equal(out[:, 1], c[:, 1]) and abs(float(out[:, 0].mean()) - 0.5) < 0.05 and torch.equal(c, torch.ones(4000, 3)) and d.prob(0) == 0
    assert float(lat_damp(0.0)) == 0 and float(lat_damp(5.2)) == pytest.approx(0.3305, abs=1e-3) and float(lat_damp(-45.0)) < 0
    du, _ = thermal_wind_shear(0.0, -1e-5, 250.0, torch.tensor([0.0, 45.0]))
    f = 2 * K.OMEGA * math.sin(math.radians(45))
    assert float(du[0]) == 0 and 0.85 < float(du[1]) / (K.G0 / 250 * 1e-5 / f) < 1


# defaults: V3 numbers bit for bit with every new option written out at its default
def test_v4_options_off_is_golden():
    off = dict(b101_weight=0.0, data_weight=1.0, ashl_clamp=15.0, film_sa07=False, ri_shear=False, simformer_dropout=0.0, at_sm_crps_gw=0.0)
    assert run(off) == run()                 # tests/test_flags_off.py ties run() to the recorded numbers; those hold at one CPU thread count only


def test_at_sm_crps_weight_is_refused_on_18_km_targets():
    with pytest.raises((ValueError, SystemExit)):
        run(dict(at_sm_crps_gw=0.1))


# hygiene
def _steep_cols():
    alt = np.arange(30_000.0, 90_001.0, 1000.0)
    T = np.tile(np.linspace(230.0, 260.0, alt.size), (3, 1))
    T[1, 45] = T[1, 44] - 15.0
    p = np.tile(np.exp(-alt / 7000.0) * 1e5, (3, 1))
    return alt, {"temp": T, "p": p, "rho": p / (K.R_D * T), "sos": np.full_like(T, 300.0), "u": np.zeros_like(T)}


def test_hyg01_steep_limit_hydro(monkeypatch):
    from tempest_arknet import api
    alt, cols = _steep_cols()
    assert api.STEEP_LIMIT_HYDRO is False and api.MSIS_BLEND == "log"
    monkeypatch.setattr(api, "STEEP_LIMIT_HYDRO", True)
    o = api._t_steep_limit(cols, alt, 85_000.0)
    assert np.array_equal(o["p"][[0, 2]], cols["p"][[0, 2]]) and np.array_equal(o["rho"][0], cols["rho"][0])
    k = np.flatnonzero((alt >= 35_000) & (alt <= 85_000))
    T, p = o["temp"][1, k], o["p"][1, k]
    assert np.abs(p / (o["rho"][1, k] * api._core.RD * T) - 1).max() < 1e-6
    g = K.G0 * (K.R_EARTH / (K.R_EARTH + 0.5 * (alt[k][1:] + alt[k][:-1]))) ** 2
    d = np.diff(T)
    tm = np.where(np.abs(d) > 1e-9, d / np.log1p(d / T[:-1]), T[:-1])
    assert np.abs(np.diff(np.log(p)) / (-g * 1000.0 / (api._core.RD * tm)) - 1).max() < 1e-4
    up = alt > 85_000
    r = o["p"][1, up] / cols["p"][1, up]
    assert np.allclose(r, r[0]) and np.allclose(o["rho"][1, up] / cols["rho"][1, up], r[0])


def test_msis_tv_hydro_blend():
    pytest.importorskip("pymsis")
    from tempest.output import upper_msis as um
    alt = np.arange(60_000.0, 120_001.0, 500.0)
    T = np.tile(230.0 - 0.0015 * (alt - 60_000.0).clip(0, 25_000), (2, 1)) + np.array([[0.0], [6.0]])
    g = K.G0 * (K.R_EARTH / (K.R_EARTH + 0.5 * (alt[1:] + alt[:-1]))) ** 2
    p = 20.0 * np.exp(-np.concatenate([np.zeros((2, 1)), np.cumsum(g * 500.0 / (K.R_D * 0.5 * (T[:, 1:] + T[:, :-1])), 1)], 1))   # hydrostatic input
    cols = {"temp": T, "p": p, "rho": p / (K.R_D * T), "sos": np.sqrt(1.4 * K.R_D * T), "u": T * 0}
    a = (28.6, -80.6, np.datetime64("2017-07-01T12:00:00"))
    log, hyd = um.splice(cols, alt, *a), um.splice(cols, alt, *a, mode="tv_hydro")
    assert all(np.array_equal(um.splice(cols, alt, *a, mode="log")[k], log[k]) for k in log)
    lo, fair = alt <= um.Z0_M, (alt > um.Z0_M) & (alt <= um.Z1_M)
    assert all(np.array_equal(hyd[k][:, lo], np.asarray(cols[k])[:, lo]) for k in ("temp", "p", "rho", "sos"))
    m = um.column(alt, *a)
    tv = hyd["p"][:, fair] / (hyd["rho"][:, fair] * K.R_D)
    w = um.weight(alt[fair])
    assert np.allclose(tv, (1 - w) * T[:, fair] + w * (m["p"] / (m["rho"] * K.R_D))[fair], rtol=1e-9)
    s = np.diff(np.log(hyd["p"]), axis=1)
    assert np.abs(np.diff(s, axis=1)).max() < 2e-3                                                    # no step at 70 or 85 km
    up = alt > um.Z1_M
    assert np.allclose(hyd["temp"][:, up], m["T"][up]) and np.allclose(hyd["p"][:, up] / hyd["rho"][:, up], (m["p"] / m["rho"])[up])
    with pytest.raises(ValueError):
        um.splice(cols, alt, *a, mode="x")


def test_hyg02_rh_factor_does_not_reach_u_v_t():
    """The bench stores u, v, T only: the RH spread factor changes no stored number, also through the elevation shift."""
    from tempest.output import site_shift as ss
    from tempest.output.global_atmosphere import rh_spread_members
    rng = np.random.default_rng(0)
    x = np.concatenate([rng.normal(0, 5, (50, 88)), 288 - 6e-3 * np.asarray(HEIGHTS)[None] + rng.normal(0, 1, (50, 44)),
                        rng.uniform(20, 90, (50, 44)), np.tile([288.0, 1e5, 60.0], (50, 1))], 1).astype(np.float32)
    y = rh_spread_members(x, 1.3)
    assert not np.array_equal(x, y) and np.array_equal(x[:, :132], y[:, :132])
    a, b = (ss.apply(v.astype(np.float64), 150.0, "reindex")[:, :132] for v in (x, y))
    assert np.array_equal(a, b)


@pytest.mark.parametrize("mod", ["clim_global", "tropo_clim"])
def test_hyg10_fit_default_is_split_clean(mod):
    src = open(os.path.join(ROOT, "tempest", "geo", mod + ".py"), encoding="utf-8").read()
    assert '"--last-year", type=int, default=2018' in src
