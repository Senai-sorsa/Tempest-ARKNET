"""CMP 0op: the EESC input (V2 / StackAtmosphere) runs past the table end; values inside the old range are unchanged."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "global"))
EE = pytest.importorskip("add_eesc_feature")
pytestmark = pytest.mark.skipif(not os.path.exists(EE.TABLE), reason="ODGI table not downloaded")


def test_eesc_old_range_unchanged_and_2025_extrapolates():
    ty, te = EE.table()
    t_in = np.array(["1995-03-01", "2022-07-01", "2024-12-31T18:00"], "datetime64[s]")
    y_in = 1970 + t_in.astype(float) / (365.2425 * 86400)
    assert np.array_equal(EE.values(t_in), np.interp(y_in, ty, te).astype(np.float32))   # the pre-0op formula, bit for bit
    v = EE.values(np.array(["2025-01-02", "2025-07-01", "2026-06-01"], "datetime64[s]"))
    assert te[-1] - 1 < v[0] <= te[-1] and v[0] > v[1] > v[2] > te[-1] - 3 * (te[-2] - te[-1])   # continuous, falling at the last slope
    with pytest.raises(AssertionError):
        EE.values(np.array([f"{int(ty[-1] + EE.EXTRAP_YEARS + 1)}-01-01"], "datetime64[s]"))
