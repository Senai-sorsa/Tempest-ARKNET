"""V3 s1.16: a cloud overlay chained on another overlay equals the flat overlay row for row; off by default."""
import importlib.util
import os

import numpy as np
import pytest

from tempest.generator.train import _load
from tempest.geo import clim

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("acc", os.path.join(ROOT, "scripts", "global", "add_cloud_clim_feature.py"))
acc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(acc)


def test_chain_equals_flat(tmp_path):
    rng = np.random.default_rng(0)
    t = np.arange("2001-01-01T00", "2004-01-01T00", 25, dtype="datetime64[h]")
    c = clim.fit(t, np.full(len(t), 30.0), rng.normal(0, 1, (len(t), 3)), last_year=2003)
    tabf = str(tmp_path / "tab.npz")
    np.savez(tabf, mu=np.stack([c["mu"]] * 2), logvar=np.stack([c["logvar"]] * 2), lat=np.array([10.0, 40.0]),
             lon=np.array([30.0, -90.0]), last=np.array(2003))
    n = 50
    lat, lon = rng.uniform(0, 50, n), rng.uniform(-100, 40, n)
    s1 = rng.normal(0, 1, n)
    rt = np.arange("2022-01-01T00", n, dtype="datetime64[h]")
    base, flat, ov1 = (str(tmp_path / f) for f in ("base.npz", "flat.npz", "ov1.npz"))
    np.savez(base, year=np.full(n, 2022), row_time=rt, cond=np.stack([lat, lon], 1).astype(np.float32),
             cond_names=np.array(["lat", "lon"]))
    np.savez(flat, year=np.full(n, 2022), row_time=rt, cond=np.stack([lat, lon, s1], 1).astype(np.float32),
             cond_names=np.array(["lat", "lon", "s1"]))
    np.savez(ov1, base_npz=np.array(os.path.abspath(base)), cond=np.stack([lat, lon, s1], 1).astype(np.float32),
             cond_names=np.array(["lat", "lon", "s1"]))
    with pytest.raises(SystemExit, match="itself an overlay"):     # default unchanged
        acc.overlay(ov1, str(tmp_path / "no.npz"), tabf)
    acc.overlay(flat, str(tmp_path / "a.npz"), tabf)
    acc.overlay(ov1, str(tmp_path / "b.npz"), tabf, chain=True)
    a, b = _load(str(tmp_path / "a.npz")), _load(str(tmp_path / "b.npz"))
    assert np.array_equal(np.asarray(a["cond"]), np.asarray(b["cond"]))
    assert list(a["cond_names"]) == list(b["cond_names"])
    with np.load(str(tmp_path / "b.npz")) as h:
        assert str(h["base_npz"]) == os.path.abspath(base)            # root base kept: _load resolves one level


def test_two_deep_chain_refused(tmp_path):
    """V3 s1.20: _load resolves one overlay level; an overlay on an overlay fails with a clear message, not a KeyError."""
    n = 4
    base, ov1, ov2 = (str(tmp_path / f) for f in ("base.npz", "ov1.npz", "ov2.npz"))
    np.savez(base, year=np.full(n, 2022), cond=np.zeros((n, 1), np.float32), cond_names=np.array(["a"]))
    np.savez(ov1, base_npz=np.array(base), cond=np.zeros((n, 2), np.float32), cond_names=np.array(["a", "b"]))
    np.savez(ov2, base_npz=np.array(ov1), cond=np.zeros((n, 3), np.float32), cond_names=np.array(["a", "b", "c"]))
    assert np.asarray(_load(ov1)["cond"]).shape == (n, 2)
    with pytest.raises(ValueError, match="points at another overlay"):
        _load(ov2)
