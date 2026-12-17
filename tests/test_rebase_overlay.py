"""rebase_overlay keeps the overlay's metadata keys (0oi: the C8 table lost GX19 ple_edges, so the bench could not rebuild the PLE columns)."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "global"))
import rebase_overlay as RO


def _base(path, target):
    np.savez(path, row_point=np.arange(4), row_time=np.arange(4), year=np.full(4, 2020), cond=np.ones((4, 2), np.float32),
             target=target, target_names=np.array(["a", "b"]))


def test_rebase_keeps_metadata(tmp_path):
    old, new, ov, dst = (str(tmp_path / f) for f in ("old.npz", "new.npz", "ov.npz", "dst.npz"))
    _base(old, np.zeros((4, 2), np.float32))
    _base(new, np.ones((4, 2), np.float32))
    np.savez(ov, base_npz=np.array(old), cond=np.full((4, 3), 2.0, np.float32), cond_names=np.array(["x", "y", "ple_0"]), ple_edges=np.array("[1, 2]"))
    RO.main([ov, new, dst])
    d = np.load(dst)
    assert str(d["base_npz"]) == os.path.abspath(new)
    assert str(d["ple_edges"]) == "[1, 2]" and np.array_equal(d["cond"], np.load(ov)["cond"])
    with pytest.raises(SystemExit):   # never overwrites
        RO.main([ov, new, dst])


def test_rebase_without_metadata_unchanged(tmp_path):
    old, new, ov, dst = (str(tmp_path / f) for f in ("old.npz", "new.npz", "ov.npz", "dst.npz"))
    _base(old, np.zeros((4, 2), np.float32))
    _base(new, np.ones((4, 2), np.float32))
    np.savez(ov, base_npz=np.array(old), cond=np.zeros((4, 2), np.float32), cond_names=np.array(["x", "y"]))
    RO.main([ov, new, dst])
    assert sorted(np.load(dst).files) == ["base_npz", "cond", "cond_names"]
