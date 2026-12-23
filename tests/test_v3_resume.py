"""V3 s1.12 / s1.13: resume checkpoints in train(). A run killed right after its step-N checkpoint and rerun with the
same arguments must give the same weights and history as an unbroken run; SAVE_NOW (set by SIGUSR1) writes one."""
import os
import signal

import numpy as np
import pytest
import torch

from tempest.generator import train as T
from tempest.generator.build_dataset import target_names
from tempest.generator.features import FEATURES


class Killed(Exception):
    pass


def data():
    rng = np.random.default_rng(7)
    n = 3000
    cond = rng.normal(size=(n, len(FEATURES))).astype(np.float32)
    cond[:, FEATURES.index("year")] = np.repeat(np.arange(2000, 2012), n // 12)
    base = rng.normal(size=(n, 4 * 44 + 3)).astype(np.float32) * 0.3
    base[:, :176] += cond[:, :1] * 0.5
    base[:, 2 * 44] += 280
    return cond, base, cond[:, FEATURES.index("year")].astype(np.int16)


def run(tmp, extra=None, log=lambda *_: None, **kw):
    cond, base, year = data()
    cfg = {**dict(width=16, depth=2, noise_dim=4, batch=128, steps=40, eval_every=10, val_years=2, lr=2e-3, val_rows=500), **(extra or {})}
    torch.manual_seed(0)
    ck = T.train(cond, base, year, cfg, out=str(tmp / "m.pt"), device="cpu", log=log, members=2,
                 meta=dict(cond_names=list(FEATURES), target_names=target_names()), **kw)
    return [(m["history"], {k: v.clone() for k, v in m["state"].items()}) for m in ck["members"]]


def same(a, b):
    assert len(a) == len(b)
    for (ha, sa), (hb, sb) in zip(a, b):
        assert ha == hb
        assert sa.keys() == sb.keys() and all(torch.equal(sa[k], sb[k]) for k in sa)


def killer(at):
    def log(msg):
        if str(msg).startswith(f"resume checkpoint step {at} "):
            raise Killed
    return log


@pytest.mark.parametrize("extra", [None, dict(ema_decay=0.9)])
def test_s1_12_kill_and_resume_matches_straight_run(tmp_path, extra):
    for d in "abc":
        (tmp_path / d).mkdir()
    straight = run(tmp_path / "a", extra)
    flag_on = run(tmp_path / "b", extra, resume="auto", ckpt_every=20)
    same(straight, flag_on)                                 # writing checkpoints changes nothing
    c = tmp_path / "c"
    with pytest.raises(Killed):
        run(c, extra, log=killer(20), resume="auto", ckpt_every=20)
    assert os.path.exists(c / "m.pt.resume") and not os.path.exists(c / "m.pt.resume.tmp")
    msgs = []
    resumed = run(c, extra, log=msgs.append, resume="auto", ckpt_every=20)
    assert any(str(m).startswith("resumed from") and m.endswith("step 20") for m in msgs)
    same(straight, resumed)


def test_s1_12_resume_refuses_other_run(tmp_path):
    with pytest.raises(Killed):
        run(tmp_path, log=killer(20), resume="auto", ckpt_every=20)
    with pytest.raises(ValueError, match="another run"):
        run(tmp_path, dict(seed=5), resume="auto", ckpt_every=20)
    with pytest.raises(ValueError, match="needs resume"):
        run(tmp_path, ckpt_every=20)


def test_s1_13_save_now_writes_checkpoint(tmp_path):
    def log(msg):
        if "step     10 " in str(msg) and not T.SAVE_NOW.is_set():
            if hasattr(signal, "SIGUSR1"):
                signal.raise_signal(signal.SIGUSR1)     # the real Slurm path (POSIX)
            else:
                T.SAVE_NOW.set()                        # Windows has no SIGUSR1: set what the handler sets
        if str(msg).startswith("resume checkpoint step 10 "):
            raise Killed
    with pytest.raises(Killed):
        run(tmp_path, log=log, resume="auto")          # no ckpt_every: only the signal saves
    assert torch.load(tmp_path / "m.pt.resume", weights_only=False)["step"] == 10


def _killed_at_20(tmp, extra=None):
    with pytest.raises(Killed):
        run(tmp, extra, log=killer(20), resume="auto", ckpt_every=20)


@pytest.mark.parametrize("change", [dict(lr=1e-3), dict(layer_weight=0.3), dict(cross_tie_weight=0.3)])
def test_s1_133_resume_refuses_changed_config(tmp_path, change):
    """V3 s1.133: a changed learning rate or a changed new loss key (pregrace / tie patches) used to continue without a word"""
    _killed_at_20(tmp_path)
    with pytest.raises(ValueError, match="another run"):
        run(tmp_path, change, resume="auto", ckpt_every=20)


def test_s1_133_resume_refuses_changed_init(tmp_path):
    for d in "abc":
        (tmp_path / d).mkdir()
    run(tmp_path / "a"); run(tmp_path / "b", dict(seed=5))           # two start files with different weights
    _killed_at_20(tmp_path / "c", dict(init=str(tmp_path / "a" / "m.pt")))
    with pytest.raises(ValueError, match="another run"):
        run(tmp_path / "c", dict(init=str(tmp_path / "b" / "m.pt")), resume="auto", ckpt_every=20)
    msgs = []                                                         # the same init file still resumes
    run(tmp_path / "c", dict(init=str(tmp_path / "a" / "m.pt")), log=msgs.append, resume="auto", ckpt_every=20)
    assert any(str(m).startswith("resumed from") for m in msgs)


def test_s1_133_old_resume_file_without_hash(tmp_path):
    _killed_at_20(tmp_path)
    f = tmp_path / "m.pt.resume"
    rs = torch.load(f, weights_only=False)
    rs["fingerprint"] = {k: v for k, v in rs["fingerprint"].items() if k not in ("cfg_sha256", "init_sha256")}
    torch.save(rs, f)
    with pytest.raises(ValueError, match="written before s1.133"):
        run(tmp_path, resume="auto", ckpt_every=20)
