"""C8 (row 0oe) lat-aware IGRA retrain helpers: scripts/global/c8_pairs.py swap and the kit c8_truth fill."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "global"))
import c8_pairs as CP  # noqa: E402


def test_swap_keeps_validity_mask():
    ob = np.full((3, 4, CP.NH), np.nan); ob[0, :, :3] = 1.0; ob[2, 1, 5] = 7.0
    nw = np.full((3, 4, CP.NH), 2.0); nw[1] = np.nan; nw[2, 1, 5] = np.nan
    s = CP.swap(ob, nw)
    assert (s[0, :, :3] == 2).all()
    assert s[2, 1, 5] == 7.0                                    # no new value: old kept
    assert np.array_equal(np.isfinite(s), np.isfinite(ob))      # never adds or drops a valid value
    assert np.isnan(ob[0, :, 3:]).all() and ob[0, 0, 0] == 1.0  # input not modified


def test_main_refuses_overwrite(tmp_path):
    out = tmp_path / "x.npz"; out.write_bytes(b"")
    with pytest.raises(SystemExit, match="never overwritten"):
        CP.main(["--igra", str(tmp_path), "--out", str(out)])


def test_c8_truth_fill():
    kit = os.path.join(ROOT, "data", "kit", "rebuild", "c8")
    if not os.path.exists(os.path.join(kit, "c8_truth.py")):
        pytest.skip("C8 kit not present")
    sys.path.insert(0, kit)
    import c8_truth  # noqa: E402
    cs = pd.DataFrame(dict(station=["A", "A", "B"], time_utc=["2022-01-01 00:00", "2022-01-02 12:00", "2022-01-01 00:00"]))
    t = {"A": pd.DatetimeIndex(["2022-01-02 12:00", "2022-01-01 00:00"])}
    p = {"A": {"T": np.array([[2.0, 2.0], [1.0, 1.0]])}}
    o = c8_truth.fill(cs, t, p, 2)
    assert o["T"][0].tolist() == [1, 1] and o["T"][1].tolist() == [2, 2] and np.isnan(o["T"][2]).all()
