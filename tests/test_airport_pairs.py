import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "global"))
import airport_pairs as A


def test_same_quality_codes_as_the_judge():
    import v3_mr18_lowlevel_judge as J
    assert A.OKQ == J.OKQ


def test_match_nearest_within_half_an_hour():
    r = np.array(["2010-01-01T00:20", "2010-01-01T00:55", "2010-01-01T03:31"], "datetime64[m]")
    h = np.array(["2010-01-01T00", "2010-01-01T01", "2010-01-01T02", "2010-01-01T03", "2010-01-01T04"], "datetime64[h]")
    assert A.match(r, h).tolist() == [0, 1, -1, -1, 2]
    assert A.match(r[:0], h).tolist() == [-1] * 5
    assert A.match(r[:1], h[:2]).tolist() == [0, -1]


def test_nearest_land_skips_sea_and_wraps_the_date_line():
    plat, plon = np.array([0., 0., 0.]), np.array([179.9, -179.0, 170.0])
    k, km = A.nearest_land(np.array([0.]), np.array([179.95]), plat, plon, np.array([0., 1., 1.]))
    assert k[0] == 1 and km[0] == pytest.approx(1.05 * 111.19, rel=1e-3)


def test_no_year_after_2021(tmp_path):
    with pytest.raises(SystemExit):
        A.main(["--role", "judge", "--first-year", "2019", "--last-year", "2022", "--out", str(tmp_path / "x.npz")])
