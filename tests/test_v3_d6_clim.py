"""V3 R1 precursor (0py): MERRA-2 D6 height interpolation and fit-year filter (scripts/global/build_d6_clim.py)."""
import importlib.util
import os

import numpy as np

_P = os.path.join(os.path.dirname(__file__), "..", "scripts", "global", "build_d6_clim.py")
_spec = importlib.util.spec_from_file_location("build_d6_clim", _P)
dc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dc)


def test_selftest_synthetic(tmp_path):
    dc._selftest(str(tmp_path))                     # empty folder: synthetic part only


def test_level_order_does_not_matter():
    h = np.array([[60e3], [40e3], [20e3]])
    f = {"T": np.array([[250.0], [260.0], [210.0]])}
    z = np.array([30e3, 50e3])
    a = dc.to_heights(h, f, z=z)["T"]
    b = dc.to_heights(h[::-1].copy(), {"T": f["T"][::-1].copy()}, z=z)["T"]
    assert np.allclose(a, b) and np.allclose(a[:, 0], [235.0, 255.0])


def test_fit_years_only(tmp_path):
    for d in ("20210101", "20220101", "20231221", "20210611"):
        (tmp_path / f"{d}.nc4").write_bytes(b"")
    (tmp_path / "20210121.nc4.part").write_bytes(b"")
    f = dc.day_files(str(tmp_path))
    assert sorted(os.path.basename(p) for v in f.values() for p in v) == ["20210101.nc4", "20210611.nc4"]
