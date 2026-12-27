"""mr.30 op_mask and mr.31 site_effect (train.py, both opt-in): off = the same weights whatever the new arguments hold; the report operator
and the station codes do what the comments say; no station table reaches the checkpoint."""
import numpy as np
import pytest
import torch

from tempest.generator import train as T
from tempest.generator.build_dataset import target_names
from tempest.generator.features import FEATURES
from tempest.profiles.to_heights import HEIGHTS
from test_v3_resume import data

CFG = dict(width=16, depth=2, noise_dim=12, noise_t_dims=4, noise_t_nu=4.0, batch=128, steps=6, eval_every=3, val_years=2, lr=2e-3, val_rows=500, m=4)
Z = np.asarray(HEIGHTS, float)
H = len(Z)


def fit(tmp, name, rows=True, **extra):
    torch.manual_seed(0)
    cond, base, year = data()
    kw = dict(fill_top_idx=np.full((len(cond), 4), H - 1, np.int8), row_point=np.arange(len(cond)) % 7) if rows else {}
    return T.train(cond, base, year, dict(CFG, **extra), out=str(tmp / name), device="cpu", log=lambda *_: None, members=1,
                   meta=dict(cond_names=list(FEATURES), target_names=target_names()), **kw)


def same(a, b):
    return a["state"].keys() == b["state"].keys() and all(torch.equal(a["state"][k], b["state"][k]) for k in a["state"])


def test_off_is_bit_for_bit_and_on_changes(tmp_path):
    ref = fit(tmp_path, "a.pt", rows=False)
    assert same(ref, fit(tmp_path, "b.pt", op_mask=False, site_effect=0))
    c = fit(tmp_path, "c.pt", site_effect=6)
    assert not same(ref, c)
    assert c["state"].keys() == ref["state"].keys()                      # no station table in the checkpoint
    assert not any("site" in k for k in c if k not in ("cfg", "config"))
    assert all(torch.isfinite(v).all() for v in c["state"].values() if v.is_floating_point())
    d = fit(tmp_path, "d.pt", op_mask=True, site_effect=6)
    assert all(torch.isfinite(v).all() for v in d["state"].values() if v.is_floating_point())


def test_resume_carries_the_station_codes():
    p = torch.nn.Parameter(torch.randn(3, 2))
    m = torch.nn.Linear(2, 2)
    opt = torch.optim.AdamW(m.parameters())
    M = dict(model=m, opt=opt, sched=torch.optim.lr_scheduler.LambdaLR(opt, lambda s: 1.0), g=torch.Generator(), best=0.0, best_state=None, bad=0,
             history=[], done=False, snaps={}, logsig=None, ema=None, aux=None, site=p)
    st = T._member_state(M)
    old = p.detach().clone()
    with torch.no_grad():
        p.zero_()
    T._member_load(M, st)
    assert torch.equal(p.detach(), old)


@pytest.mark.parametrize("kw", [dict(op_mask=True, fill_mask=True), dict(site_effect=9), dict(site_effect=4, antithetic=True), dict(op_mask=True, deep_sup_weight=.1)])
def test_bad_combinations_raise(tmp_path, kw):
    with pytest.raises(ValueError):
        fit(tmp_path, "x.pt", **kw)


def test_missing_arrays_raise(tmp_path):
    for kw in (dict(op_mask=True), dict(site_effect=4)):
        with pytest.raises(ValueError):
            fit(tmp_path, "x.pt", rows=False, **kw)


def rough(b=2, seed=0):
    x = torch.from_numpy(np.random.default_rng(seed).normal(0, 3, (b, 4, H))).float()
    return x


def test_flags_find_joint_lines_only():
    x = rough()
    a, b = 20, 25
    w = torch.from_numpy((Z[a:b + 1] - Z[a]) / (Z[b] - Z[a])).float()
    x[0, :3, a:b + 1] = x[0, :3, a:a + 1] * (1 - w) + x[0, :3, b:b + 1] * w
    x[1, :2, a:b + 1] = x[1, :2, a:a + 1] * (1 - w) + x[1, :2, b:b + 1] * w          # wind only: no joint fill
    f = T.fill_flags(x)
    assert f[0, :3, a + 1:b].all() and f[0, :3].sum() == 3 * (b - a - 1) and not f[0, 3].any() and not f[1].any()
    assert not T.fill_flags(x, zmax=Z[a + 1])[0].any()


def test_low_wind_rule_masks_wind_not_temperature():
    x = rough(1)
    z = torch.from_numpy(Z).float()
    k = int(np.searchsorted(Z, 1000.0))
    x[0, 0, :k] = 2 + .01 * z[:k]
    x[0, 1, :k] = 1 - .002 * z[:k]
    x[0, 0, k] = 40.0                                                                # the first height off the line
    f = T.fill_flags(x)
    assert f[0, :2, 1:k].all() and not f[0, :2, 0].any() and not f[0, :2, k:].any() and not f[0, 2:].any()


def test_operator_is_the_line_between_measured_neighbours_and_keeps_the_rest():
    x = rough(3)
    fl = torch.zeros(3, 4, H, dtype=torch.bool)
    fl[1, 0, 5:9] = True
    f = T.fill_operator(fl)
    y = f(x)
    assert torch.equal(y[~fl], x[~fl])
    np.testing.assert_allclose(y[1, 0, 4:10].numpy(), np.interp(Z[4:10], Z[[4, 9]], x[1, 0, [4, 9]].numpy()), atol=1e-4)
    m = x[:, None].repeat(1, 5, 1, 1)
    assert torch.allclose(f(m), y[:, None].expand_as(m))
    n = T.N_PROF
    t = torch.randn(3, n + 3)
    tm, ts = torch.zeros(n + 3), torch.full((n + 3,), 2.0)
    out = T.fill_apply(t, f, tm, ts)
    assert torch.equal(out[[0, 2]], t[[0, 2]]) and torch.equal(out[:, n:], t[:, n:])
    lv = lambda q: (q[:, :n] * 2).view(3, 4, H).cumsum(-1)
    assert torch.allclose(lv(out), f(lv(t)), atol=1e-4)


def test_site_codes_match_the_prior_moments():
    tab = torch.randn(50, 4) * 7 + 3
    e = T.site_eps(tab, torch.arange(50).repeat(400), 4, 12, 4, .3)
    assert e.shape == (20000, 4, 12)
    q = e.reshape(-1, 12)
    assert (q.mean(0).abs() < .03).all() and ((q.std(0) - 1).abs() < .03).all()
    c = e[:50, :, 4:8].mean(1)                                                        # one station's members share their code
    assert torch.corrcoef(torch.stack([c[:, 0], tab[:, 0]]))[0, 1] > .9
