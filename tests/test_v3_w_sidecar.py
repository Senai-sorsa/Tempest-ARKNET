"""V3 E10 (0pw): the per-row w sidecar physics (scripts/global/add_w_sidecar.py)."""
import importlib.util
import os

import numpy as np

_P = os.path.join(os.path.dirname(__file__), "..", "scripts", "global", "add_w_sidecar.py")
_spec = importlib.util.spec_from_file_location("add_w_sidecar", _P)
ws = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ws)


def test_selftest():
    ws._selftest()


def test_zero_omega_gives_zero_w():
    n, NH = 2, ws.NH
    tgt = np.concatenate([np.zeros((n, 2 * NH)), np.full((n, NH), 260.0), np.full((n, NH), 40.0),
                          np.tile([[270.0, 95000.0, 50.0]], (n, 1))], 1)
    w = ws.rows_w(tgt, np.zeros((n, 4)), np.array([10000., 30000., 70000., 100000.]), np.zeros(n))
    assert np.isfinite(w).all() and np.abs(w).max() < 1e-9
