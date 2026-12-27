"""V4 pass 2: invariants INV-P2-01 .. INV-P2-07 of the integration brief, and the modules around them. CPU only, no data files (the full-batch GPU
check at the end runs only with TEMPEST_GPU_SMOKE=1)."""
import json
import math
import os
import subprocess
import sys
import zipfile

import numpy as np
import pytest
import torch

from tempest.eval import low_level_metrics as ll
from tempest.generator import obs_tokens as otk
from tempest.generator import train as tr
from tempest.generator.features import FEATURES
from tempest.generator.loc_head import LocHead, abl_depth_loss
from tempest.geo import holdout, sh, statics
from tempest.geo.solar import solar_clock
from tempest.ingest import igra_to_heights as ig
from tempest.output import site_shift as ss
from tempest.physics import abl, obs_operators as op
from tempest.physics import censoring_frank_cg as cg
from tempest.profiles.to_heights import HEIGHTS
from tests.test_flags_off import run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "global"))
import add_solar_feature  # noqa: E402
import build_lc100_z0  # noqa: E402
import build_obs_token_store as bts  # noqa: E402
import refit_clim_columns  # noqa: E402
import v3_mr18_lowlevel_judge as judge  # noqa: E402

SINGLE = ("b5_01_raw1", "b5_01_raw0", "b3_01_p1", "b3_01_full")
STACKS = ("stack_a", "stack_b", "stack_c")
H = len(HEIGHTS)


@pytest.fixture(autouse=True)
def _keep_features():
    """train.load_npz switches the module list FEATURES in place; the next test needs the default back."""
    old = list(FEATURES)
    yield
    FEATURES[:] = old


def _cfg(name):
    return tr.load_config(os.path.join(ROOT, "configs", "v4", name + ".toml"))


# ---- INV-P2-01: surface-layer closure
def test_p2_01_most_sweep_180_regimes():
    z = np.array([0.0, 0.5, 2, 5, 10, 20, 30, 50])
    n = bad = 0
    for z0 in (2e-4, 0.03, 0.1, 1.0):
        for us in (0.0, 0.05, 0.2, 0.5, 1.0):
            for L in (-1.0, -10, -200, 1.0, 10, 50, 200, 1000, np.inf):
                U, T = ss.most_safe_0_50m_closure(z, z0, us, L, theta0=290.0, thstar=0.0 if np.isinf(L) else 0.05 * np.sign(L))
                n += 1
                bad += not (np.isfinite(U).all() and np.isfinite(T).all() and (U >= 0).all() and (np.diff(U) >= -1e-9).all() and (np.abs(T - 290) < 30).all())
    assert (n, bad) == (180, 0)


def test_p2_01_most_neutral_ratio_and_lower_limit():
    U, _ = ss.most_safe_0_50m_closure(np.array([2.0, 10.0]), 0.03, 0.3, np.inf)
    assert U[0] / U[1] == pytest.approx(0.72295, abs=1e-5)
    assert -float(ss.psi_m(1.0)) * 0.3 / 0.4 == pytest.approx(3.2117, abs=1e-4)  # m/s too high at u* = 0.3, z0 = 1, L = 1 when + psi_m(z0 / L) is left out
    assert float(ss.psi_m(0.0)) == pytest.approx(0, abs=1e-12) and float(ss.psi_h(0.0)) == pytest.approx(0, abs=1e-12)
    for p in (ss.psi_m, ss.psi_h):
        assert abs(float(p(1e-7) - p(-1e-7))) < 1e-5 and float(p(-1.0)) > 0 > float(p(1.0))
    z, z0, L = 10.0, 0.1, 20.0
    u = float(ss.most_safe_0_50m_closure(z, z0, 0.3, L, clamp=False)[0])
    assert u == pytest.approx(0.3 / 0.4 * (math.log(z / z0) - float(ss.psi_m(z / L)) + float(ss.psi_m(z0 / L))), rel=1e-12)


# ---- INV-P2-02: decoupled Sobolev shrink
def test_p2_02_sobolev_factor():
    f = sh.sobolev_factor(24, 4e-4, 1.0, 1.5)
    d = np.array(sh.degrees(24))
    assert len(f) == 625 and f[0] == 1 and f[-1] == pytest.approx(1 - 4e-4 * 12)
    per = [f[d == l] for l in range(25)]
    assert all(np.ptp(p) == 0 for p in per) and (np.diff([p[0] for p in per]) < 0).all()
    assert (sh.sobolev_factor(24, 10.0) >= 0).all()
    w = torch.ones(3, 625, requires_grad=True)
    sh.sobolev_shrink_(w, 24, 4e-4)
    assert torch.allclose(w[0].detach(), torch.tensor(f, dtype=torch.float32)) and w.grad is None


def test_p2_02_batched_harmonics_match():
    la, lo = np.random.default_rng(0).uniform(-90, 90, 50), np.random.default_rng(1).uniform(-180, 360, 50)
    got = sh.sh_batched(torch.tensor(la), torch.tensor(lo), 40).numpy()
    assert np.abs(got - sh.sh(la, lo, 40)).max() < 1e-11 and got.shape == (50, 1681)


def _loc_cfg(**k):
    return dict(loc_head_l=24, decoupled_sobolev_lambda=1.0, b5_abl_data=0.08, **k)


def test_p2_02_no_adamw_decay_on_the_harmonics(monkeypatch):
    seen, orig = [], torch.optim.AdamW

    class Spy(orig):
        def __init__(self, params, **k):
            super().__init__(params, **k)
            seen.append(self)
    monkeypatch.setattr(torch.optim, "AdamW", Spy)
    out = run(_loc_cfg(weight_decay=1e-2))
    v = out["member0"]["train"] + out["member0"]["val"]
    assert np.isfinite(v).all()
    groups = [g for o in seen for g in o.param_groups]
    sh_g = [g for g in groups if any(p.ndim == 2 and p.shape[-1] == 625 for p in g["params"])]
    assert sh_g and all(g["weight_decay"] == 0 and len(g["params"]) == 1 for g in sh_g)
    assert any(g["weight_decay"] == 1e-2 for g in groups)


def test_p2_02_shrink_acts_in_training():
    assert run(_loc_cfg())["member0"]["sha"] != run({**_loc_cfg(), "decoupled_sobolev_lambda": 0.0})["member0"]["sha"]


# ---- INV-P2-03: boundary-layer depth and gate
def test_p2_03_abl_depth_and_gate():
    h = abl.h_bl_softplus(torch.tensor([-50.0, 0.0, 3.4], dtype=torch.float64))
    assert float(h[0]) == pytest.approx(100, abs=1e-6) and float(h[2]) > 3400
    z = np.linspace(0, 6000, 60001)
    w = abl.w_abl(z, np.float64(3500.0))
    assert w[z <= 3300].min() == 1 and w[z >= 3700].max() < 1e-12 and (np.diff(w) <= 1e-12).all()
    g = np.gradient(w, z)
    assert np.abs(np.diff(g)).max() < 1e-4                                       # slope without a jump
    assert np.allclose(w, abl.w_abl(torch.tensor(z), torch.tensor(3500.0, dtype=torch.float64)).numpy(), atol=1e-12)


def test_p2_03_bulk_ri_depth():
    z = np.asarray(HEIGHTS, float)
    th = np.where(z < 2500, 300.0, 300 + (z - 2500) * 0.01)
    T = th - 9.80665 / 1004.68 * z
    d = abl.bulk_ri_depth(z, np.full(H, 5.0), np.zeros(H), T)
    assert 2400 < d < 3100
    T2 = T.copy(); T2[3] = np.nan
    assert np.isnan(abl.bulk_ri_depth(z, np.full(H, 5.0), np.zeros(H), T2))
    assert np.isnan(abl.bulk_ri_depth(z, np.full(H, 5.0), np.zeros(H), 300 - 0.012 * z))


def test_p2_03_gram_cap_is_opt_in():
    from tempest_arknet import gram_output as go
    assert go.BL_UNCAPPED is False and go.BL_H_MAX_M == 1500


# ---- INV-P2-04: solar clock
def _clock(lat, doy, hour):
    d, h = 2 * np.pi * np.asarray(doy, float) / 365.25, 2 * np.pi * np.asarray(hour, float) / 24
    return solar_clock(np.asarray(lat, float), np.sin(d), np.cos(d), np.sin(h), np.cos(h))


def test_p2_04_clock_is_finite_everywhere():
    la, dy, hr = (a.ravel() for a in np.meshgrid(np.linspace(-90, 90, 37), np.arange(0, 366, 7), np.arange(0, 24, 1.5)))
    x = _clock(la, dy, hr)
    assert np.isfinite(x).all() and x[..., 0].min() >= -1 and x[..., 0].max() <= 2 and (x[..., 3] * x[..., 4] == 0).all()
    d, h = 2 * np.pi * dy / 365.25, 2 * np.pi * hr / 24
    t = solar_clock(*(torch.tensor(a) for a in (la, np.sin(d), np.cos(d), np.sin(h), np.cos(h))))
    assert np.allclose(t.numpy(), x, atol=1e-9)


def test_p2_04_clock_values():
    assert _clock(45, 172, 12)[0] == pytest.approx(0.5) and _clock(0, 80, 6)[0] == pytest.approx(0, abs=0.01) and _clock(0, 80, 18)[0] == pytest.approx(1, abs=0.01)
    assert tuple(_clock(85, 355, 12)[[0, 3, 4]]) == (0.0, 1.0, 0.0) and tuple(_clock(85, 172, 3)[[0, 3, 4]]) == (0.5, 0.0, 1.0)
    la = torch.tensor([90.0, -90.0, 66.5, 0.0], requires_grad=True)
    o = torch.ones(4)
    solar_clock(la, 0 * o, o, 0 * o, o).sum().backward()                         # the head has no gradient to lat, but nothing here may be NaN
    assert add_solar_feature.clock_from_cond(np.zeros((3, 5)) + [45, 0, 1, 0, -1], ["lat", "doy_sin", "doy_cos", "hour_sin", "hour_cos"]).shape == (3, 5)


# ---- INV-P2-05: Frank copula-graphic
def test_p2_05_frank_round_trip():
    s = np.r_[1e-6, np.linspace(1e-3, 1 - 1e-3, 400), 1 - 1e-6]
    for tau in np.r_[np.linspace(-0.90, 0.0, 46), -1e-6, -1e-4]:
        th = cg.theta_of_tau(tau)
        assert th <= 0 and np.abs(cg.phi_inv(cg.phi(s, th), th) - s).max() < 1e-12
        assert cg.tau_of_theta(th) == pytest.approx(tau, abs=1e-9)
    assert cg.theta_of_tau(-0.90) == pytest.approx(-38.281210, abs=1e-6)              # the brief's -38.281218 is tau = -0.90000002


def test_p2_05_independent_censoring_is_kaplan_meier():
    r = np.random.default_rng(0)
    x, c = r.normal(size=400), r.normal(0.5, 1, 400)
    t, e = np.minimum(x, c), x <= c
    v, S = cg.cg_survival(t, e, 0.0)
    o = np.argsort(t)
    km = np.cumprod(1 - e[o] / (400 - np.arange(400)))[e[o]]
    assert np.allclose(S, km, atol=1e-12) and np.array_equal(v, np.sort(x[e]))
    with pytest.raises(ValueError):
        cg.cg_survival(t, np.zeros(400, bool), 0.0)


def test_p2_05_tail_routing():
    r = np.random.default_rng(1)
    x, ro = r.normal(230, 5, 500), r.normal(260, 1, 300)
    q = [0.1, 0.65, 0.6501, 0.9]
    v = cg.tail_quantile(q, 25_000, x, np.ones(500, bool), -5.0, ro)
    assert (v[:2] < 245).all() and np.allclose(v[2:], np.quantile(ro, q[2:]))
    for z in (19_999, 35_001):
        with pytest.raises(ValueError):
            cg.tail_quantile(q, z, x, np.ones(500, bool), -5.0, ro)
    with pytest.raises(ValueError):
        cg.tail_quantile([0.7], 25_000, x, np.ones(500, bool), -5.0, None)
    assert np.isfinite(cg.tail_quantile([0.5], 25_000, x, np.ones(500, bool), -5.0, None)).all()


def test_p2_05_tau_pools():
    r = np.random.default_rng(2)
    x = r.normal(size=600)
    c = -x + r.normal(size=600)
    st, la, se = np.repeat([0, 1], [50, 550]), np.repeat([45.0, 50.0], [50, 550]), np.zeros(600, int)
    t, name, n = cg.pooled_tau(x, c, st, la, se, (1, 50.0, 0))
    assert name == "station" and n == 550 and -0.9 <= t < -0.3
    assert cg.pooled_tau(x, c, st, la, se, (0, 45.0, 0))[1:] == ("lat_band x season", 600)
    assert cg.pooled_tau(x, c, st, la, se, (0, 45.0, 3))[1] == "global"
    assert cg.empirical_tau(x, x) == 0.0 and cg.empirical_tau(x, -x) == -0.90


# ---- INV-P2-06: sonde rounding and release minute
def test_p2_06_dequantisation_variance():
    torch.manual_seed(0)
    n = 20_000
    ts = torch.linspace(0.5, 2.0, 4 * H)
    t = torch.zeros(n, 4 * H + 3)
    out = tr.dequantise_levels(t, 0.05, ts, 4 * H, H)
    lev = (out[:, :3 * H] * ts[:3 * H]).view(n, 3, H).cumsum(-1)
    assert float(lev.abs().max()) <= 0.05 + 1e-5
    assert float(lev.var()) == pytest.approx(8.333e-4, rel=0.01) and float(lev.var(0).min()) > 7.5e-4
    assert torch.equal(out[:, 3 * H:], t[:, 3 * H:])                             # RH and surface untouched
    rows = torch.arange(n) % 2 == 0
    out = tr.dequantise_levels(t, 0.05, ts, 4 * H, H, rows)
    assert torch.equal(out[~rows], t[~rows]) and bool((out[rows][:, :3 * H] != 0).any(1).all())


def test_p2_06_release_minute():
    assert [ig.release_minute(x) for x in (2315, 5, 0, 9999, 1199, 2400)] == [23 * 60 + 15, 5, 0, -1, -1, -1]
    nom = np.array(["2018-01-01T00", "2018-01-01T12", "2018-01-01T00", "2018-01-01T12"], "datetime64[h]")
    got = ig.release_time(nom, np.array([1395, 11 * 60 + 4, 20, -1]))
    assert list(got.astype(str)) == ["2017-12-31T23:15", "2018-01-01T11:04", "2018-01-01T00:20", "2018-01-01T12:00"]


def test_p2_06_convert_keeps_the_minute_only_on_request(tmp_path):
    txt = "\n".join(["#USM00072364 2017 07 01 12 1104    3 ncdc-nws ncdc-gts  318728 -1066980",
                     "21     0  87398B 1254   210B  390   145   270    50 ", "10    43  85000  1498B  287B   62   407   270    50 ",
                     "10   547  70000  3179B  149B  115   296   270    50 "])
    src = tmp_path / "USM00072364-data.txt.zip"
    with zipfile.ZipFile(src, "w") as z:
        z.writestr("USM00072364-data.txt", txt)
    out = {}
    for k in (False, True):
        d = tmp_path / str(k)
        d.mkdir()
        assert ig.convert(str(src), str(d), 2010, 2018, keep_release=k)[1] == 1
        with np.load(d / "USM00072364.npz") as f:
            out[k] = {i: f[i] for i in f.files}
    assert set(out[True]) - set(out[False]) == {"release_minute"} and int(out[True]["release_minute"][0]) == 664
    assert all(np.array_equal(out[False][k], out[True][k], equal_nan=out[False][k].dtype.kind == "f") for k in out[False])


# ---- INV-P2-07: options off = the numbers as before; every new option trains
def test_p2_07_flags_off_parity():
    keys = ("loc_head_l", "roughness", "satclip", "raw_mode", "decoupled_sobolev_lambda", "sobolev_s", "sh_proj_weight_decay_in_adamw", "b5_abl_data", "obs_tokens",
            "obs_modalities", "obs_drop", "obs_max_tok", "dequant_igra", "no_splice", "lso", "allow_missing_assets")
    assert all(not tr.DEFAULTS[k] for k in ("loc_head_l", "roughness", "raw_mode", "decoupled_sobolev_lambda", "b5_abl_data", "obs_tokens", "dequant_igra", "no_splice", "lso"))
    assert run({k: tr.DEFAULTS[k] for k in keys}) == run()


def test_p2_07_new_options_train():
    base = run()
    for extra in (_loc_cfg(), dict(dequant_igra=0.05), dict(obs_tokens="self", obs_drop=0.0, obs_max_tok=8, decoupled_sobolev_lambda=1.0, allow_missing_assets=True)):
        got = run(extra)
        assert np.isfinite(got["member0"]["train"] + got["member0"]["val"]).all() and got != base, extra


@pytest.mark.parametrize("bad", [dict(loc_head_l=12), dict(loc_head_l=41), dict(raw_mode="raw2"), dict(b5_abl_data=0.1), dict(decoupled_sobolev_lambda=1.0),
                                 dict(loc_head_l=24, satclip="l40"), dict(loc_head_l=24, sh_proj_weight_decay_in_adamw=1e-4), dict(loc_head_l=24, geo_sh=4)])
def test_p2_07_bad_options_are_refused(bad):
    with pytest.raises((ValueError, AssertionError)):
        run(bad)


def test_p2_07_missing_files_stop_a_real_run(monkeypatch, tmp_path):
    for k in ("FSR_NC", "LC100_Z0", "SATCLIP_L10"):
        monkeypatch.setattr(statics, k, str(tmp_path / k))
    for extra in (dict(roughness="era5_fsr"), dict(roughness="cgls_lc100"), dict(satclip="l10")):
        with pytest.raises(statics.MissingAsset):
            run(_loc_cfg(**extra))
    assert np.isfinite(run(_loc_cfg(roughness="cgls_lc100", satclip="l10", allow_missing_assets=True))["member0"]["val"]).all()
    with pytest.raises(FileNotFoundError):
        run(dict(obs_tokens=str(tmp_path / "none.npz")))


def test_p2_07_configs():
    for n in SINGLE + STACKS:
        c = _cfg(n)
        assert not set(c) - set(tr.DEFAULTS) - {"members"}, n
        assert c["seed"] == 101 and not c.get("allow_missing_assets") and c["sh_proj_weight_decay_in_adamw"] == 0 and c["decoupled_sobolev_lambda"] == 1.0
        assert c.get("obs_tokens", "") != "self" and (not c.get("loc_head_l") or 24 <= c["loc_head_l"] <= 40)
        if n in STACKS:
            assert (c["b101_weight"], c["chart_loss_weight"], c["data_weight"], c["s25"]["cfg"]) == (1.0, 0.05, 0.85, 1.0), n
    assert all(_cfg(n)["b5_abl_data"] == 0.08 for n in ("b5_01_raw1", "b5_01_raw0", "stack_a", "stack_c"))
    core = _cfg("stack_core_s2")
    for n in STACKS:
        assert all(_cfg(n)[k] == v for k, v in core.items() if k not in ("seed", "init")), n
    assert _cfg("b5_01_raw0")["ft_anchor_zmin"] == 0 and all(_cfg(n)["no_splice"] for n in ("b3_01_p1", "b3_01_full", "stack_b", "stack_c"))


@pytest.mark.skipif(os.environ.get("TEMPEST_GPU_SMOKE") != "1" or not torch.cuda.is_available(), reason="full-batch GPU check: TEMPEST_GPU_SMOKE=1 on a free GPU, with the datasets")
@pytest.mark.parametrize("name", SINGLE + STACKS)
def test_p2_07_gpu_step_fits(name, tmp_path):
    out = tmp_path / "peak.json"
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "global", "v4p2_gpu_smoke.py"), "--configs", name, "--out", str(out)], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout[-1500:]
    assert json.loads(out.read_text())[name]["reserved"] <= 10.0


# ---- B5-01 local head
def _head(n_cond=20, rough=None, clip=None, mask=(6, 7), L=24):
    names = ["doy_sin", "doy_cos", "hour_sin", "hour_cos", "elev_site", "elev_grid", "lat", "lon"]
    kw = dict(L=L, cols={k: [names.index(k), 0.0, 100.0 if k in ("lat", "lon") else 1.0] for k in ("lat", "lon", "doy_sin", "doy_cos", "hour_sin", "hour_cos")},
              statics=[4, 5], n_prof=4 * H, z=[float(h) for h in HEIGHTS], ts=[1.0] * (4 * H), mask=list(mask), rough=rough, satclip=clip)
    return LocHead(n_cond, 4 * H + 3, kw)


def test_loc_head_starts_at_zero_and_hides_lat_lon():
    torch.manual_seed(0)
    s0 = torch.get_rng_state()
    m = _head()
    assert torch.equal(torch.get_rng_state(), s0)                                # building it does not move the random stream
    c = torch.randn(5, 20)
    r, h = m(c)
    assert not r.any() and r.shape == (5, 4 * H + 3) and torch.isfinite(h).all() and float(h.min()) > 100
    assert not m.hide(c)[:, 6:8].any() and torch.equal(m.hide(c)[:, :6], c[:, :6])
    nn_ = m.net[-1]
    torch.nn.init.normal_(nn_.weight, std=0.1)
    r, h = m(c)
    lev = r[:, :4 * H].view(5, 4, H).cumsum(-1)
    top = torch.tensor(HEIGHTS, dtype=torch.float32) > float(h.max()) + 200
    assert top.any() and lev[..., top].abs().max() < 1e-4 and lev[..., 0].abs().max() > 0
    abl_depth_loss(h, torch.tensor([500.0, float("nan"), 800, 900, 1000])).backward()
    assert all(torch.isfinite(p.grad).all() for p in m.parameters() if p.grad is not None)
    assert float(abl_depth_loss(h, torch.full((5,), float("nan")))) == 0


def test_loc_head_size():
    n = [sum(p.numel() for p in _head(168, L=L).parameters()) for L in (24, 40)]
    assert 90_000 < n[0] < 120_000 and 150_000 < n[1] < 185_000


def test_loc_head_grids():
    at = [45.0, -135.0, -90.0, 90.0]                                             # 2 x 4 cells
    m = _head(rough=dict(shape=[2, 4], at=at))
    g = np.arange(8.0).reshape(2, 4)
    m.set_grids(rough=g)
    v = m._at("rough", torch.tensor([50.0, 50.0, -40.0, 89.0]), torch.tensor([-130.0, 230.0, 100.0, 181.0]))
    assert v.tolist() == [0.0, 0.0, 7.0, 0.0]                                    # -130 and 230 are the same meridian
    for bad in (dict(), dict(rough=np.zeros((3, 4))), dict(rough=g, satclip=np.zeros((2, 2, 256)))):
        with pytest.raises(ValueError):
            m.set_grids(**bad)


def test_grid_loaders(tmp_path):
    import xarray as xr
    p = str(tmp_path / "f.nc")
    f = np.stack([np.full((3, 4), 0.1), np.full((3, 4), 0.4)])
    xr.Dataset({"fsr": (("t", "latitude", "longitude"), f)}, dict(latitude=[90.0, 0, -90], longitude=[0.0, 90, 180, 270])).to_netcdf(p, engine="h5netcdf")
    g = statics.roughness_grid("era5_fsr", p)
    assert np.allclose(g[0], np.log(0.2)) and g[1:] == (90.0, 0.0, -90.0, 90.0)
    assert np.allclose(statics.grid_nearest(g, [0, 88], [-90, 359]), np.log(0.2))
    q = str(tmp_path / "s.npz")
    np.savez(q, emb=np.ones((3, 4, 256)), lat=[90.0, 0, -90], lon=[-180.0, -90, 0, 90])
    assert statics.satclip_grid(q)[0].shape == (3, 4, 256)
    with pytest.raises(statics.MissingAsset):
        statics.roughness_grid("era5_fsr", str(tmp_path / "no"))
    with pytest.raises(ValueError):
        statics.roughness_grid("other")


def test_lc100_block_means(tmp_path):
    import tifffile
    x = np.zeros((8, 16), np.uint8)
    x[:4, :4], x[4:, 12:] = 50, 40                                               # one built-up block, one cropland block, the rest unknown = sea
    x[:2, 4:8] = 50
    src, out = str(tmp_path / "c.tif"), str(tmp_path / "z.npz")
    tifffile.imwrite(src, np.kron(x, np.ones((8, 8), np.uint8)), tile=(16, 16), compression="deflate")
    build_lc100_z0.build(src, out, block=32, lat0=80.0, lon0=-180.0, px=1 / 32)
    g = statics.roughness_grid("cgls_lc100", out)
    sea = np.log(2e-4)
    assert g[0].shape == (2, 4) and g[1:] == (79.5, -179.5, -1.0, 1.0)
    assert np.allclose(g[0], [[0.0, sea / 2, sea, sea], [sea, sea, sea, np.log(0.1)]], atol=1e-5)
    assert statics.grid_nearest(g, 0.0, 0.0) == sea
    with pytest.raises(SystemExit):
        build_lc100_z0.build(src, out, block=32)


@pytest.mark.parametrize("tiled", [True, False])
def test_glo30_reads_the_nearest_pixel(tmp_path, tiled):
    import tifffile
    x = np.arange(48 * 32, dtype=np.float32).reshape(48, 32)
    tifffile.imwrite(str(tmp_path / "Copernicus_DSM_COG_10_N46_00_E007_00_DEM.tif"), x, **(dict(tile=(16, 16)) if tiled else dict(rowsperstrip=7)), compression="deflate")
    for i, j in ((0, 0), (20, 17), (47, 31), (14, 3)):
        assert statics.glo30_elevation(47 - (i + 0.5) / 48, 7 + (j + 0.5) / 32, str(tmp_path)) == x[i, j]
    with pytest.raises(statics.MissingAsset):
        statics.glo30_elevation(-1.0, -1.0, str(tmp_path))


def test_regional_block_keeps_50_km():
    r = np.random.default_rng(0)
    la, lo = np.r_[r.uniform(-60, 70, 300), r.uniform(50, 51, 60)], np.r_[r.uniform(-180, 180, 300), r.uniform(7, 8.5, 60)]
    held = holdout.regional_block_50km(la, lo)
    assert 0.05 < held.mean() <= 0.13 and holdout.min_dist_to_bank(la[held], lo[held], la[~held], lo[~held]).min() >= 50.0
    assert np.array_equal(held, holdout.regional_block_50km(la, lo)) and not held[300:].all()
    assert holdout.min_dist_to_bank([0.0], [0.0], [0.0], [1.0])[0] == pytest.approx(111.2, abs=0.2)


# ---- B3-01 tokens
def _tokens(n, lat=40.0):
    r = np.random.default_rng(0)
    x = np.c_[r.normal(size=(n, 2)) * 5, r.normal(260, 10, n), np.full((n, 2), np.nan)]
    return dict(mod=np.zeros(n), z=np.linspace(100, 9000, n), lnp=np.full(n, 11.0), dt=np.zeros(n), tau=np.zeros(n), x=x, sig=np.full((n, 5), np.nan),
                lat=np.full(n, lat), lon=np.full(n, 10.0), coast=np.zeros(n), tpi=np.zeros(n))


def test_token_store_and_encoder(tmp_path):
    f = _tokens(9)
    f["mod"][5:] = 1
    p = str(tmp_path / "s.npz")
    otk.write_store(p, [0, 5, 5, 9], **f)
    s = otk.Store(p, max_tok=3)
    b = s.batch([0, 1, 2], np.random.default_rng(0), drop=0.0)
    assert b["ok"].sum(1).tolist() == [3, 0, 3] and len(s) == 3
    assert otk.Store(p, ("igra2",)).batch([0, 1, 2], np.random.default_rng(0), 0.0)["ok"].sum(1).tolist() == [5, 0, 0]
    assert not s.batch([0, 1, 2], np.random.default_rng(0), 1.0)["ok"].any()
    m = otk.ObsTokenEncoder(12, dict(d=24, heads=2, layers=1, L=4, off=[0]))
    assert not m(b).any()                                                        # starts at 0
    torch.nn.init.normal_(m.out.weight)
    y = m(b)
    assert not y[1].any() and not y[:, 0].any() and y[0, 1:].abs().sum() > 0 and torch.isfinite(y).all()
    wide = {k: (torch.cat([v, torch.full_like(v[:, :2], 1) if k != "ok" else torch.zeros_like(v[:, :2])], 1)) for k, v in b.items()}
    assert torch.allclose(m(wide), y, atol=1e-5)                                 # padding has no effect
    with pytest.raises(ValueError):
        otk.write_store(p, [0, 5], **f)


def test_token_encoder_size():
    assert 1.38e6 < sum(p.numel() for p in otk.ObsTokenEncoder(168, {}).parameters()) < 1.45e6


def test_store_neighbours():
    la, lo, t, i = np.array([50.0, 50.5, 50.0, 80.0]), np.array([8.0, 8.0, 8.0, 8.0]), np.array([0.0, 1.0, 9.0, 0.0]), np.array([1, 2, 3, 4])
    x = bts.unit(la, lo)
    r, s = bts.neighbours(x, t, i, x, t, i, 500, 3, 5, np.random.default_rng(0))
    assert sorted(zip(r.tolist(), s.tolist())) == [(0, 1), (1, 0)]
    r, _ = bts.neighbours(x[:1], t[:1], i[:1], np.repeat(x[:1], 9, 0), np.zeros(9), np.full(9, 7), 500, 3, 5, np.random.default_rng(0))
    assert len(r) == 5


def test_store_builder(tmp_path, monkeypatch):
    names = ["lat", "lon", "coast_km", "tpi_m", "doy_sin", "doy_cos", "hour_sin", "hour_cos"]
    lat = np.array([50.0, 50.5, 50.2, 50.0, 50.5, 50.0])
    pt = np.array([0, 1, 2, 0, 1, 0])
    tm = np.array(["2018-06-01T00", "2018-06-01T01", "2018-06-01T02", "2018-06-01T02", "2019-06-01T00", "2019-06-01T00"], "datetime64[h]")
    cond = np.zeros((6, 8), np.float32)
    cond[:, 0], cond[:, 1], cond[:, 5], cond[:, 7] = lat, 8.0, -1, 1
    tgt = np.zeros((6, 4 * H + 3), np.float32)
    tgt[:, 0] = np.arange(6)                                                     # u of every level = the row number
    d, out, obs = (str(tmp_path / k) for k in ("d.npz", "o.npz", "ro.npz"))
    np.savez(d, cond=cond, target=tgt, year=np.array([2018] * 4 + [2019] * 2, np.int16), row_time=tm, row_point=pt, cond_names=np.array(names))
    np.savez(obs, mod=np.ones(2, int), time=np.array(["2018-06-01T00:30", "2019-06-01T00:30"], "datetime64[m]"), lat=[50.1, 50.1], lon=[8.0, 8.0], z=[9000.0, 9000.0],
             lnp=[10.3, 10.3], x=np.array([[np.nan] * 4 + [4.5]] * 2), sig=np.full((2, 5), np.nan))
    monkeypatch.setattr(sys, "argv", ["b", "--data", d, "--out", out, "--last-year", "2018", "--obs", obs, "--profiles", "9", "--levels", "4"])
    bts.main()
    with np.load(out) as f:
        ptr, u, mod = f["row_ptr"], f["x"][:, 0], f["mod"]
    src = [set(u[ptr[i]:ptr[i + 1]][mod[ptr[i]:ptr[i + 1]] == 0].tolist()) for i in range(6)]
    assert src == [{1.0, 2.0}, {0.0, 2.0, 3.0}, {0.0, 1.0, 3.0}, {1.0, 2.0}, set(), set()]    # never the own station, nothing from or for 2019
    assert [(mod[ptr[i]:ptr[i + 1]] == 1).sum() for i in range(6)] == [1, 1, 1, 1, 0, 0]
    with pytest.raises(SystemExit):
        bts.main()


def test_no_splice():
    c = dict(ft_anchor_zmin=11000.0)
    tr.apply_no_splice(c, "x/rebuild_uvrhTdb18.npz")
    assert c["ft_anchor_zmin"] == 0 and c["ft_anchor_taper"] == 0 and c["no_splice"]
    with pytest.raises(SystemExit):
        tr.apply_no_splice({}, "T1kdir/rebuild_uvrhT1kdb.npz")
    tr.apply_no_splice({}, "T1kdir/rebuild_uvrhTdb18.npz")


@pytest.mark.parametrize("last, ok", [(None, False), (2023, False), (2018, True)])
def test_raw1_needs_a_split_clean_table(tmp_path, monkeypatch, last, ok):
    d = str(tmp_path / "d.npz")
    np.savez(d, cond=np.zeros((4, 2), np.float32), target=np.zeros((4, 4 * H + 3), np.float32), year=np.array([2017, 2018, 2018, 2020], np.int16),
             row_group=np.zeros(4, int), row_point=np.arange(4), cond_names=np.array(["lat", "lon"]), **({} if last is None else dict(clim_last=np.array(last))))
    called = []
    monkeypatch.setattr(tr, "train", lambda *a, **k: called.append(1))
    monkeypatch.setattr(sys, "argv", ["train", "--data", d, "--out", str(tmp_path / "o.pt"), "--max-year", "2018", "--config", os.path.join(ROOT, "configs", "v4", "b5_01_raw1.toml")])
    if ok:
        tr.main()
        assert called
    else:
        with pytest.raises(SystemExit, match="raw1"):
            tr.main()


def test_clim_column_rewrite(tmp_path, monkeypatch):
    from tempest.generator.build_global import CLIM_INPUTS, SFC_INPUTS
    from tempest.geo import clim_global
    from tempest.scoring import clim_blend
    cols = list(CLIM_INPUTS) + list(SFC_INPUTS)
    names = ["lat", "lon", "oro_m", "ztrop_clim"] + cols
    src, dst = str(tmp_path / "s.npz"), str(tmp_path / "d.npz")
    cond = np.random.default_rng(0).normal(size=(7, len(names))).astype(np.float32)
    np.savez(src, cond=cond, target=np.zeros((7, 3), np.float32), year=np.full(7, 2018), row_time=np.array(["2018-01-01T00"] * 7, "datetime64[h]"), cond_names=np.array(names))
    tab = dict(last=np.array(2018))
    monkeypatch.setattr(clim_global, "load", lambda p: tab)
    monkeypatch.setattr(clim_blend, "grids", lambda t: (None,))
    monkeypatch.setattr(refit_clim_columns, "columns", lambda t, sp, la, *a: np.repeat(la[:, None], len(cols), 1).astype(np.float32))
    monkeypatch.setattr(sys, "argv", ["r", src, dst, "--clim", "x", "--last", "2018"])
    refit_clim_columns.main()
    with np.load(dst) as f:
        assert int(f["clim_last"]) == 2018 and np.array_equal(f["cond"][:, :4], cond[:, :4]) and np.array_equal(f["cond"][:, 4:], np.repeat(cond[:, :1], len(cols), 1))
    with pytest.raises(SystemExit):
        refit_clim_columns.main()                                                # never overwrites
    tab["last"] = np.array(2023)
    monkeypatch.setattr(sys, "argv", ["r", src, str(tmp_path / "e.npz"), "--clim", "x", "--last", "2018"])
    with pytest.raises(SystemExit, match="2023"):
        refit_clim_columns.main()


def test_observation_operators():
    assert op.refractivity(1000.0, 300.0, 20.0) == pytest.approx(77.6 * 1000 / 300 + 3.73e5 * 20 / 9e4)
    assert op.dry_temperature(200.0, op.dry_refractivity(200.0, 220.0)) == pytest.approx(220.0)
    T = torch.tensor([250.0], requires_grad=True)
    op.refractivity(500.0, T, 1.0).backward()
    assert float(T.grad) == pytest.approx(-77.6 * 500 / 250 ** 2 - 2 * 3.73e5 / 250 ** 3, rel=1e-5)
    x, xa = np.random.default_rng(0).normal(size=(2, 3, 6))
    assert np.allclose(op.akm(x, xa, np.eye(6)), x) and np.allclose(op.akm(x, xa, np.zeros((6, 6))), xa)
    A = np.random.default_rng(1).normal(size=(4, 6))
    assert op.akm(x, xa, A, np.zeros((3, 4))).shape == (3, 4)
    with pytest.raises(ValueError):
        op.akm(x, xa, A)


# ---- B5-02 low-level diagnostics
def _low(n=1600, m=8):
    r = np.random.default_rng(0)
    hour, site = np.tile(np.arange(8) * 3.0, n // 8), np.repeat(np.arange(4), n // 4)
    day = 1 + 0.5 * np.cos(2 * np.pi * (hour - 13.5) / 24)
    sp = np.array([3.0, 5, 7, 9, 10])
    a = np.radians(np.array([0.0, 2, 5, 12, 20]))                                # wind turns with height
    u_o, v_o = day[:, None] * sp * np.cos(a), day[:, None] * sp * np.sin(-a)      # veering: clockwise from above
    night = (hour < 6) | (hour > 18)
    T_o = 285 - 0.0098 * np.array([2.0, 10, 30, 100, 200]) + np.where(night, 1.5, 0)[:, None] * np.array([0, 0.5, 1, 1.5, 1])
    e = lambda s: r.normal(0, s, (n, m, 5))
    return hour, site, night, u_o, v_o, T_o, u_o[:, None] + e(0.01), v_o[:, None] + e(0.01), T_o[:, None] + e(0.01)


def test_low_level_metrics_on_a_perfect_ensemble():
    hour, site, night, uo, vo, To, u, v, T = _low()
    d = ll.diurnal_amplitude_ratio(np.hypot(u, v)[..., 1], np.hypot(uo, vo)[:, 1], hour, site)
    assert d["sites"] == 4 and d["ratio"] == pytest.approx(1, abs=0.02) and d["harmonic"] == pytest.approx(1, abs=0.02)
    half = np.hypot(u, v)[..., 1]
    half = half.mean() + 0.21 * (half - half.mean())
    assert ll.diurnal_amplitude_ratio(half, np.hypot(uo, vo)[:, 1], hour, site)["ratio"] == pytest.approx(0.21, abs=0.02)
    inv = ll.night_inversion(T[..., ll.I30] - T[..., ll.I2], To[:, ll.I30] - To[:, ll.I2], night)
    assert inv["rate_obs"] == pytest.approx(1) and inv["rate_pred"] == pytest.approx(1) and inv["n"] == night.sum()
    for la in (50.0, -50.0):
        e = ll.ekman_turning_error(u, v, uo, vo, np.full(len(uo), la))
        assert e["bias"] == pytest.approx(0, abs=0.2) and e["mae"] < 1 and np.sign(e["obs"]) == np.sign(la)
    rep = ll.report(u, v, T, uo, vo, To, hour, site, night, np.full(len(uo), 50.0), np.zeros(len(uo), bool))
    assert {"diurnal_10m", "diurnal_30m", "calm", "inversion", "most", "turning"} <= set(rep)


def test_low_level_calm_and_sanity():
    obs = np.r_[np.full(30, 1.0), np.full(70, 5.0)]
    c = ll.calm_calibration(np.repeat(obs[:, None], 4, 1), obs)
    assert (c["pred"], c["obs"], c["ratio"], c["brier"]) == (pytest.approx(0.3), pytest.approx(0.3), pytest.approx(1), pytest.approx(0))
    assert ll.calm_calibration(np.full((100, 4), 5.0), obs)["ratio"] == 0
    z = np.array(ll.LEVELS, float)
    U = np.broadcast_to(np.log(z / 0.03), (6, 3, 5)).copy()
    T = np.broadcast_to(290 - 0.0098 * z, (6, 3, 5)).copy()
    s = ll.most_sanity(U, T, T[:, 0], np.ones(6, bool))
    assert s["negative"] == 0 and s["nonfinite"] == 0 and s["neutral_u2_u10"] == pytest.approx(0.72295, abs=1e-5)
    U[0, 0, 0] = -1
    assert ll.most_sanity(U, T, T[:, 0], np.ones(6, bool))["negative"] > 0


def test_judge_most_safe_is_opt_in():
    x = np.zeros((2, 19))
    x[:, :6], x[:, 12:18], x[:, 18] = [3, 5, 6, 7, 8, 9], [10, 10, 11, 12, 13, 14], [10.1, 8]           # neutral and stable
    for h in (10, 30, 100):
        assert np.array_equal(judge.at_wind_most(x, h), judge.at_wind(x, h))
    w = judge.at_wind_most(x, 2)
    assert (judge.at_wind(x, 2) == 3).all() and w[0] == pytest.approx(3 * 0.72295, rel=0.03) and w[1] < w[0]


def test_cno_net_takes_the_local_head_and_tokens():
    from tempest.generator.cno_haart import CnoHaarT
    c = _cfg("stack_c")["s25"]
    names = list(FEATURES)
    kw = dict(L=24, cols={k: [names.index(k), 0.0, 1.0] for k in ("lat", "lon", "doy_sin", "doy_cos", "hour_sin", "hour_cos")}, statics=[2], n_prof=4 * H,
              z=[float(h) for h in HEIGHTS], ts=[1.0] * (4 * H), mask=[0, 1])
    torch.manual_seed(0)
    a = CnoHaarT(len(names), 179, cno={**c, "base_ch": 32})
    torch.manual_seed(0)
    b = CnoHaarT(len(names), 179, cno={**c, "base_ch": 32}, loc_head=kw, obs_tok=dict(off=[0]))
    sa, sb = a.state_dict(), b.state_dict()
    assert all(torch.equal(v, sb[k]) for k, v in sa.items()) and any(k.startswith("loc_head.") for k in sb)
