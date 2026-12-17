"""V3 E7: stability climatology feature (scripts/global/add_stability_clim_feature.py)."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import add_stability_clim_feature as ST  # noqa: E402


def test_selftest():
    ST._selftest()


def _tab(last=2020):
    mu = np.zeros((2, 35, 2), np.float32); mu[:, 0] = [[0.2, 0.1], [0.4, -0.1]]   # constant terms only
    lv = np.zeros_like(mu); lv[:, 0] = np.log(0.01)
    return {"mu": mu, "logvar": lv, "lat": np.array([0.0, 50.0]), "lon": np.array([0.0, 10.0]), "last": np.array(last)}


def test_overlay_on_overlay_keeps_base(tmp_path):
    from tempest.generator.train import _load
    n = 5
    base = tmp_path / "base.npz"
    np.savez(base, cond=np.zeros((n, 2), np.float32), cond_names=np.array(["lat", "lon"]), year=np.full(n, 2001),
             row_time=np.array(["2001-01-01T00"] * n, "datetime64[s]"), target=np.zeros((n, 3), np.float32))
    ov1 = tmp_path / "ov1.npz"
    c1 = np.stack([np.array([0, 0, 50, 50, 1.0]), np.array([0, 0, 10, 10, 1.0]), np.arange(n)], 1).astype(np.float32)
    np.savez(ov1, base_npz=np.array(str(base)), cond=c1, cond_names=np.array(["lat", "lon", "x"]))
    tabf = tmp_path / "tab.npz"
    np.savez(tabf, **_tab())
    dst = tmp_path / "ov2.npz"
    ST.overlay(str(ov1), str(dst), str(tabf))
    with np.load(dst) as h:
        assert str(h["base_npz"]) == str(base)
        assert list(h["cond_names"]) == ["lat", "lon", "x"] + ST.ST_NAMES
    z = _load(str(dst))
    assert np.array_equal(z["cond"][:, :3], c1)                       # the earlier overlay's columns are kept
    assert np.allclose(z["cond"][:, 3], [0.2, 0.2, 0.4, 0.4, 0.2]) and np.allclose(z["cond"][:, 5], [0.1, 0.1, -0.1, -0.1, 0.1])
    assert np.allclose(z["cond"][:, 4], 0.5 * np.log(0.01))
    with pytest.raises(SystemExit):
        ST.overlay(str(ov1), str(dst), str(tabf))                      # never overwrites


def test_refuses_fit_past_2020():
    with pytest.raises(SystemExit):
        ST.values(_tab(last=2021), np.array([0.0]), np.array([0.0]), np.array(["2010-01-01T00"], "datetime64[s]"))
