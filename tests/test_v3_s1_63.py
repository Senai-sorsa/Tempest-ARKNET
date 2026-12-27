"""V3 s1.63: opt-in smoke flags on train main (--max-rows, --steps, --eval-every, --no-amp); defaults unchanged."""
import sys

import numpy as np
import pytest

import tempest.generator.train as T
from tempest.generator import features, sample


@pytest.fixture(autouse=True)
def _keep_active_columns():
    """loading a data file switches the global column list; later tests in the same process need the old one back"""
    names, rh = list(features.FEATURES), sample.RH_TARGET
    yield
    features.set_active(names); sample.set_rh_target(rh)


def _run(tmp_path, monkeypatch, *extra):
    year = np.r_[np.full(30, 2019), np.full(30, 2023)]                    # DEV rows after the fit years, as in the real npz
    np.savez(tmp_path / "d.npz", cond=np.arange(120.0).reshape(60, 2), target=np.zeros((60, 3)), year=year,
             cond_names=np.array(["a", "b"]), target_names=np.array(["x", "y", "z"]))
    (tmp_path / "c.toml").write_text("steps = 3000\neval_every = 250\n")
    got = {}
    monkeypatch.setattr(T, "train", lambda cond, target, year, cfg, **k: got.update(cond=np.asarray(cond), year=year, cfg=dict(cfg)))
    monkeypatch.setattr(sys, "argv", ["train", "--data", str(tmp_path / "d.npz"), "--out", str(tmp_path / "o.pt"),
                                      "--config", str(tmp_path / "c.toml"), "--max-year", "2021", *extra])
    T.main()
    return got


def test_defaults_untouched(tmp_path, monkeypatch):
    g = _run(tmp_path, monkeypatch)
    assert len(g["cond"]) == 30 and g["cfg"] == {"steps": 3000, "eval_every": 250}   # no amp key added: DEFAULTS amp=True applies
    assert T.DEFAULTS["amp"] is True


def test_smoke_flags(tmp_path, monkeypatch):
    g = _run(tmp_path, monkeypatch, "--max-rows", "10", "--steps", "50", "--eval-every", "1", "--no-amp")
    assert np.array_equal(g["cond"], np.arange(20.0).reshape(10, 2)) and (g["year"] == 2019).all()   # first 10 kept rows, year filter first
    assert g["cfg"] == {"steps": 50, "eval_every": 1, "amp": False}


def test_autocast_reads_amp():
    src = open(T.__file__, encoding="utf-8").read()
    # V3 s1.134: the patches add a third site (no-grad forward); every bf16 autocast must read cfg["amp"]
    n = src.count('torch.bfloat16, enabled=gpu and cfg["amp"])')
    assert n >= 2 and n == src.count("torch.bfloat16, enabled=") and "enabled=gpu)" not in src
