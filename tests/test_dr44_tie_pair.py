"""V3 dr.44: depart_retie (departure shear follows the stability of row + departure), tie_pair_weight (T step with wind step size), and their judge"""
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

from tempest.generator.train import DEFAULTS, PROFILE, file_sha256, retie, tie_pair_steps, train
from tempest.profiles.to_heights import HEIGHTS

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "global"))
H, NH = np.asarray(HEIGHTS, float), len(HEIGHTS)
NT, DZ, MID = 4 * NH + 3, np.diff(H), .5 * (H[1:] + H[:-1])
BLOCKS = ((1000, 3000), (3000, 6000), (6000, 9000), (9000, 12001))


def rows(n, rng):
    """physical steps of plausible rows and of departures"""
    T = np.maximum(290 - .0065 * H, 215) + rng.normal(0, .4, (n, NH)).cumsum(1) * .3
    t = np.concatenate([np.diff(x, axis=1, prepend=0) for x in (rng.normal(0, 1.5, (n, NH)).cumsum(1), rng.normal(0, 1.5, (n, NH)).cumsum(1), T, np.full((n, NH), .5))] + [np.zeros((n, 3))], 1)
    d = rng.normal(0, 1, (n, NT)) * np.r_[np.full(2 * NH, 1.5), np.full(NH, .6), np.zeros(NH + 3)]
    return t, d


def n2(T):
    return 9.80665 / (.5 * (T[:, 1:] + T[:, :-1])) * (np.diff(T, axis=1) / DZ + 9.80665 / 1004.7)


def reference(t, d, on, p):
    x, iT = d.copy(), PROFILE.index("T") * NH
    T0 = t[:, iT:iT + NH].cumsum(1); r = np.clip(n2(T0 + d[:, iT:iT + NH].cumsum(1)) / np.maximum(n2(T0), 2e-5), .1, 4) ** p
    for c in (PROFILE.index("u") * NH, PROFILE.index("v") * NH):
        s = d[:, c + 1:c + NH]; q = s * r; q = q * np.sqrt((s[on] ** 2).mean(0) / (q[on] ** 2).mean(0))
        for lo, hi in BLOCKS:
            i = np.flatnonzero((MID >= lo) & (MID < hi)); q[:, i] += (s[:, i] - q[:, i]).sum(1, keepdims=True) * DZ[i] / DZ[i].sum()
        i = (MID < 1000) | (MID >= 12000); q[:, i] = s[:, i]; x[:, c + 1:c + NH] = q
    return x


def test_retie():
    rng = np.random.default_rng(0); t, d = rows(1500, rng); on = rng.random(1500) < .7
    tm, ts = rng.normal(0, .3, NT), rng.uniform(.5, 2, NT); f = lambda x: torch.as_tensor(x, dtype=torch.float32)
    go = lambda p, o=on: retie(f((t - tm) / ts), f(d / ts).half(), torch.as_tensor(o), f(tm), f(ts), p).double().numpy() * ts
    d = f(d / ts).half().double().numpy() * ts                                    # the bank is float16
    out = go(.25)
    assert abs(out - reference(t, d, on, .25)).max() < 2e-3
    u, iT = PROFILE.index("u") * NH, PROFILE.index("T") * NH
    assert (out[:, iT:] == d[:, iT:]).all()                                       # T, RH, surface untouched
    lev = lambda x: x[:, u:u + NH].cumsum(1)
    keep = np.isin(H, (1000, 3000, 6000, 9000, 12000)) | (H < 1000) | (H > 12000)
    assert abs(lev(out) - lev(d))[:, keep].max() < 5e-3 and abs(lev(out) - lev(d))[:, ~keep].max() > .1
    N = n2((t + d)[:, iT:iT + NH].cumsum(1)); k = (MID >= 1000) & (MID < 12000)

    def tie(x):                                                                   # shear in the least stable tenth over all rows
        s2 = ((t + x)[:, 1:NH] ** 2 + (t + x)[:, NH + 1:2 * NH] ** 2)[on]
        return np.mean([np.sqrt(s2[N[on][:, i] <= np.quantile(N[on][:, i], .1), i].mean() / s2[:, i].mean()) for i in np.flatnonzero(k)])
    assert tie(go(.5)) < tie(out) < tie(d)
    assert abs(go(1e-9) - d).max() < 2e-3                                         # power to 0 = no change
    assert np.isfinite(go(.25, np.zeros(1500, bool))).all()                       # a batch with no such row


def test_pair_score():
    p = torch.randn(5, 3, 4, NH, dtype=torch.float64).cumsum(-1).requires_grad_()
    T, w = tie_pair_steps(p)
    k = np.flatnonzero((MID >= 1000) & (MID < 12000)); x = np.diff(p.detach().numpy(), axis=-1)[..., k]
    assert np.allclose(T.detach(), x[:, :, PROFILE.index("T")]) and np.allclose(w.detach(), np.hypot(x[:, :, PROFILE.index("u")], x[:, :, PROFILE.index("v")]), atol=1e-3)
    tie_pair_steps(p * 0)[1].sum().backward()
    assert torch.isfinite(p.grad).all()


def setup(tmp_path):
    rng = np.random.default_rng(3); m, n = 2160, 4000
    np.savez(tmp_path / "b.npz", depart=(rng.normal(size=(m, 4, NH)) * .5).astype(np.float16), lat=np.tile(np.linspace(-85, 85, 30), m // 30).astype(np.float32),
             month=np.repeat(np.arange(1, 13), m // 12).astype(np.int8), var=np.array(PROFILE), heights=H)
    np.savez(tmp_path / "n.npz", nlow=rng.integers(0, 9, m).astype(np.int16), heights=H, bank_sha256=file_sha256(tmp_path / "b.npz"), year_max=2018)
    lat, doy, year = rng.uniform(-60, 60, n), rng.uniform(0, 365, n), np.repeat(np.arange(2000, 2010), n // 10)
    cond = np.stack([lat, np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), year], 1).astype(np.float32); target = rows(n, rng)[0].astype(np.float32)
    meta = dict(cond_names=["lat", "doy_sin", "doy_cos", "year"], target_names=[f"c{i}" for i in range(NT)])
    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=10, eval_every=5, val_years=2, layer_weight=.3, depart_prob=.7, depart_bank=str(tmp_path / "b.npz"))

    def go(**k):
        torch.manual_seed(0)
        return np.asarray(train(cond, target, year, {**cfg, **k}, device="cpu", log=lambda *_: None, meta=meta)["history"], float)
    return go, dict(depart_swap=3, depart_pick_count=str(tmp_path / "n.npz"))


def test_train(tmp_path):
    assert DEFAULTS["depart_retie"] == 0 and DEFAULTS["tie_pair_weight"] == 0
    go, swap = setup(tmp_path); A, B = dict(depart_retie=.25), dict(tie_pair_weight=.3)
    r = [go(**k) for k in ({}, A, B, {**A, **B}, swap, {**swap, **A}, {**swap, **B}, {**swap, **A, **B})]
    assert (go(depart_retie=0, tie_pair_weight=0) == r[0]).all() and all(np.isfinite(x).all() for x in r)
    assert all(not np.array_equal(x, y) for i, x in enumerate(r) for y in r[:i])  # every combination does something of its own
    assert (go(**swap, **A, **B) == r[-1]).all()
    for bad in (dict(depart_retie=-.1), dict(depart_retie=1.5), dict(depart_retie=.25, depart_bank=""), dict(depart_retie=.25, depart_vars=["u", "v"]),
                dict(depart_retie=.25, depart_stab_n2=1e-5), dict(depart_retie=.25, depart_flow_scale=.5), dict(tie_pair_weight=.3, ft_anchor_pair=True)):
        with pytest.raises((ValueError, AssertionError)):
            go(**bad)


def test_judge():
    import v3_tie_pair_judge as J
    rng = np.random.default_rng(1); t, _ = rows(400 * 9, rng); st = np.repeat([f"s{i}" for i in range(40)], 10)
    p = {v: t[:, PROFILE.index(v) * NH:(PROFILE.index(v) + 1) * NH].cumsum(1).reshape(400, 9, NH) for v in "uvT"}
    y = {v: x[:, 0].copy() for v, x in p.items()}; base = {v: x[:, 1:] for v, x in p.items()}; y["u"][:30, 20:] = np.nan
    arm = {**base, "u": base["u"] * 3, "v": base["v"] * 3, "T": base["T"] + 1}
    R = J.read({"base": base, "same": base, "arm": base}, y, H, st)["against"]["same"]
    assert R["t_step_sd"] == R["shear_rms"] == 1 and R["t_mean"] == 0 and R["peak_crps_pct"] == [0, 0, 0] and all(R["met"].values())
    R = J.read({"base": base, "arm": arm}, y, H, st); q = R["against"]["base"]
    assert R["cases_peak"] == 370 and abs(q["shear_rms"] - 3) < 1e-6 and abs(q["t_mean"] - 1) < 1e-6 and q["peak_crps_pct"][1] > 1
    assert [v for v in q["met"].values()] == [True, True, False, False, False]
    s = np.random.default_rng(0).normal(size=(4, 6)); w = np.zeros(4)
    assert np.allclose(J.fair_crps(s, w), abs(s).mean(1) - abs(s[:, :, None] - s[:, None]).sum((1, 2)) / 60)
