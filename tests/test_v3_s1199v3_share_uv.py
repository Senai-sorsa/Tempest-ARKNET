"""V3 s1.199 v3: opt-in shared u-v member order per anchor (corridor_pattern opts.json share_uv)."""
import json
import os
import shutil

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAW = os.path.join(ROOT, "data/kit/v3/s1199")
HAVE_LAW = all(os.path.exists(os.path.join(LAW, f)) for f in ("n1_law.npz", "m3_law.npz"))


def _cols(A, n, seed):
    g = np.random.default_rng(seed)
    base = np.linspace(0, 1, 44)
    return np.stack([5 + 3 * g.standard_normal((A, n, 44)) + 10 * base, 2 * g.standard_normal((A, n, 44)),
                     280 - 60 * base + g.standard_normal((A, n, 44))], 2)


def _law(tmp_path, opts):
    d = tmp_path / "law"
    d.mkdir()
    for f in ("n1_law.npz", "m3_law.npz"):
        shutil.copyfile(os.path.join(LAW, f), d / f)
    if opts is not None:
        (d / "opts.json").write_text(json.dumps(opts), encoding="utf-8")
    return str(d)


@pytest.mark.skipif(not HAVE_LAW, reason="s1199 law files missing")
def test_default_law_has_no_share():
    from tempest.output import corridor_pattern as cp
    assert cp.load(LAW)["share_uv"] is False


@pytest.mark.skipif(not HAVE_LAW, reason="s1199 law files missing")
def test_share_uv_off_is_bit_for_bit_and_on_pairs_u_v(tmp_path):
    from tempest.output import corridor_pattern as cp
    A, n = 4, 30
    X, W = _cols(A, n, 0), _cols(A, n, 1)
    D = np.abs(np.subtract.outer(np.arange(A), np.arange(A))) * 200.0
    base = cp.joint_order(X, W, D, np.zeros((A, A)), 1, cp.load(LAW))
    off = cp.joint_order(X, W, D, np.zeros((A, A)), 1, cp.load(_law(tmp_path, {"share_uv": False})))
    assert np.array_equal(base, off)
    on_dir = tmp_path / "on"
    on_dir.mkdir()
    on = cp.joint_order(X, W, D, np.zeros((A, A)), 1, cp.load(_law(on_dir, {"share_uv": True})))
    assert np.array_equal(on[:, :, 0], base[:, :, 0]) and np.array_equal(on[:, :, 2], base[:, :, 2])  # u and T unchanged
    assert np.array_equal(on[:, :, 1], on[:, :, 0])                                                    # v follows u
    for a in range(A):
        new = np.take_along_axis(X[a], on[a], 0)
        assert np.array_equal(np.sort(new, 0), np.sort(X[a], 0))     # each anchor keeps its own values per height
        m = on[a][:, 0]                                              # member taken into each slot, per height
        for k in (0, 20, 43):
            assert np.array_equal(new[:, 0, k], X[a][m[:, k], 0, k]) and np.array_equal(new[:, 1, k], X[a][m[:, k], 1, k])
