"""V3 s1.19 (H1): init_widen together with train_only loads (widen first, then missing zero-init heads allowed);
each one alone behaves as before."""
import numpy as np
import pytest
import torch

from tempest.generator import train as T
from tempest.generator.build_dataset import target_names
from tempest.generator.features import FEATURES
from test_v3_resume import data

CFG = dict(width=16, depth=2, noise_dim=4, batch=128, steps=10, eval_every=5, val_years=2, lr=2e-3, val_rows=500)


def fit(tmp, name, cond, names, **extra):
    torch.manual_seed(0)
    _, base, year = data()
    return T.train(cond, base, year, dict(CFG, **extra), out=str(tmp / name), device="cpu", log=lambda *_: None, members=1,
                   meta=dict(cond_names=names, target_names=target_names()))


@pytest.fixture(scope="module")
def start(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("h1")
    cond, _, _ = data()
    fit(tmp, "start.pt", cond, list(FEATURES))
    return tmp, cond


def wide(cond):
    return np.concatenate([cond, np.random.default_rng(1).normal(size=(len(cond), 1)).astype(np.float32)], 1)


def test_widen_plus_train_only_loads_and_freezes(start):
    tmp, cond = start
    init = str(tmp / "start.pt")
    s0 = torch.load(init, map_location="cpu", weights_only=True)["state"]
    ck = fit(tmp, "both.pt", wide(cond), list(FEATURES) + ["x_new"], init=init, init_widen=True, train_only=["inp."])
    st = ck["state"]
    assert st["inp.weight"].shape[1] == s0["inp.weight"].shape[1] + 1
    frozen = [k for k in s0 if not k.startswith("inp.") and s0[k].dtype.is_floating_point and k in st and st[k].shape == s0[k].shape]
    assert frozen and all(torch.equal(st[k], s0[k]) for k in frozen)
    assert not torch.equal(st["inp.weight"][:, :-4], torch.zeros_like(st["inp.weight"][:, :-4]))


def test_each_alone_unchanged(start):
    tmp, cond = start
    init = str(tmp / "start.pt")
    a = fit(tmp, "w.pt", wide(cond), list(FEATURES) + ["x_new"], init=init, init_widen=True)
    b = fit(tmp, "t.pt", cond, list(FEATURES), init=init, train_only=["inp."])
    assert a["state"]["inp.weight"].shape[1] == b["state"]["inp.weight"].shape[1] + 1
