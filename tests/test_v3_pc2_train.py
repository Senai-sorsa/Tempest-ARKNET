"""PC2 trainer opt-ins: ema_lag_steps takes the share of the step T-k average out of the final EMA; ft_anchor_zmin = 0 is a fine-tune without any
splice; balloon_top.py masks u, v and T above each sounding's own top."""
import os
import sys

import numpy as np
import pytest
import torch

from tempest.generator import train as T
from tempest.profiles.to_heights import HEIGHTS
from test_v3_mr30_mr31_train import fit, same

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global"))
EMA = dict(ema_decay=.7, keep_last=True)


def test_ema_lag_is_the_brief_formula(tmp_path):
    off = fit(tmp_path, "a.pt", **EMA)
    assert same(off, fit(tmp_path, "b.pt", ema_lag_steps=0, **EMA))
    early = fit(tmp_path, "c.pt", eval_every=1, snapshot_steps=[4], **EMA)      # the average as it stood at step 4 of 6
    assert same(off, early)                                                    # more checks do not change the run
    e4 = torch.load(tmp_path / "c_step4.pt", weights_only=False)["state"]
    lag = fit(tmp_path, "d.pt", ema_lag_steps=2, **EMA)
    w = .7 ** 2
    n = 0
    for k, v in lag["state"].items():
        if v.is_floating_point() and not torch.equal(off["state"][k], e4[k]):
            torch.testing.assert_close(v, (off["state"][k] - w * e4[k]) / (1 - w), rtol=1e-4, atol=1e-6)
            n += 1
    assert n > 3
    assert abs(.999 ** 500 - .6064) < 1e-4                                      # the brief's numbers: 500 steps at .999


@pytest.mark.parametrize("kw", [dict(ema_lag_steps=2), dict(ema_lag_steps=6, **EMA), dict(ema_lag_steps=-1, **EMA),
                                dict(ema_lag_steps=2, ema_decay=.7), dict(ema_lag_steps=2, ema_warmup=True, **EMA)])
def test_ema_lag_refuses_what_it_cannot_do(tmp_path, kw):
    with pytest.raises(ValueError, match="ema_lag_steps"):
        fit(tmp_path, "x.pt", **kw)


def test_ema_lag_survives_a_resume():
    m = torch.nn.Linear(2, 2)
    opt = torch.optim.AdamW(m.parameters())
    M = dict(model=m, opt=opt, sched=torch.optim.lr_scheduler.LambdaLR(opt, lambda s: 1.0), g=torch.Generator(), best=0.0, best_state=None, bad=0,
             history=[], done=False, snaps={}, logsig=None, ema=None, aux=None, ema_lag=[torch.ones(2), torch.zeros(3)])
    st = T._member_state(M)
    M["ema_lag"] = None
    T._member_load(M, st)
    assert torch.equal(M["ema_lag"][0], torch.ones(2)) and len(M["ema_lag"]) == 2


def test_no_splice_when_the_seam_is_zero(tmp_path):
    base = fit(tmp_path, "i.pt")
    log = []
    from test_v3_mr30_mr31_train import CFG, data, target_names, FEATURES
    for z in (11000.0, 0.0):
        lines = []
        cond, tgt, year = data()
        T.train(cond, tgt, year, dict(CFG, init=str(tmp_path / "i.pt"), ft_anchor_zmin=z), device="cpu", log=lines.append, members=1,
                meta=dict(cond_names=list(FEATURES), target_names=target_names()))
        log.append(any("take the init model's sampled levels" in str(x) for x in lines))
    assert log == [True, False] and base


def test_balloon_top_rows():
    from balloon_top import tops
    H = np.asarray(HEIGHTS, float)
    n = len(H)
    era = np.zeros((4, 4, n), np.float32)
    obs = np.full((4, 4, n), np.nan, np.float32)
    k12 = int(np.searchsorted(H, 12000))
    obs[0] = 1.0                                     # full column
    obs[1, :, :k12 + 1] = 1.0                        # ends at 12 km
    obs[2, :, :k12 + 1] = 1.0; obs[2, 2, k12] = 99.0   # its last T is a bad report
    obs[3, :, :k12 + 1] = 1.0                        # second report of row 1's hour and place, ends 600 m lower in the grid frame
    pt, tm = np.array([5, 5, 6, 5]), np.array(["2001-01-01T00", "2001-01-02T00", "2001-01-01T00", "2001-01-02T00"], "datetime64[h]")
    t = tops(era, obs, pt, tm, np.array([5, 6, 5]), tm[[1, 2, 0]], np.array([-600.0, 0.0, 0.0]))
    assert t.shape == (3, 3) and t.dtype == np.int8
    assert list(t[0]) == [k12, k12, k12 - 2]         # station 600 m below the grid orography: T top 11.4 km -> 11 km level
    assert list(t[1]) == [k12, k12, k12 - 1]
    assert list(t[2]) == [n - 1] * 3
    assert tops(era, obs, pt, tm, np.array([5]), tm[:1], np.array([-40.0]))[0, 2] == n - 1     # 40 m short of 18 km still counts
    with pytest.raises(SystemExit):
        tops(era, obs, pt, tm, np.array([7]), tm[:1], np.zeros(1))


def test_wind_top_overlay_moves_only_wind(tmp_path):
    import wind_top_overlay as W
    top = np.array([[30, 32, 20], [43, 43, 43], [43, 43, 10]], np.int8)
    old = np.array([[43] * 4, [43] * 4, [25] * 4], np.int8)
    iT, iRH = [i for i in range(4) if i not in W.UV]
    new = W.wind_fill(old, top)
    assert new.dtype == np.int8 and new[:, W.UV].tolist() == [[30, 32], [43, 43], [25, 25]]     # never above the old top
    assert np.array_equal(new[:, [iT, iRH]], old[:, [iT, iRH]]) and (old[:2] == 43).all()       # T, RH and the input stay
    done = tmp_path / "there.npz"; done.write_bytes(b"x")
    with pytest.raises(SystemExit, match="never overwritten"):
        W.main([str(tmp_path / "src.npz"), str(done)])
