"""V3 s2.06 (R-B2): OpenRocket wind-CSV height axis. The CSV carries no reference; OpenRocket's multi-level wind model reads
the levels as MSL (default) or AGL (setting). Round-trip through a Python mirror of its importer and level lookup
(MultiLevelPinkNoiseWindModel.importLevelsFromCSV / getWindVelocity, OpenRocket 24.12 source): wind at 500 m AGL agrees."""
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tempest_arknet" / "tests"))
import tempest_arknet as ta  # noqa: E402
from test_tempest_arknet import SITE, with_fake  # noqa: E402


def or_import(path):
    """Importer defaults: header row, columns altitude / speed / direction / stddev, SI units, degrees."""
    d = pd.read_csv(path)
    return d["altitude"].to_numpy(float), d["speed"].to_numpy(float), np.radians(d["direction"].to_numpy(float))


def or_wind(levels, ref, alt_msl, ground):
    """getWindVelocity(t, altitudeMSL, altitudeAGL): pick the altitude by the reference, linear interpolation of the level
    velocity vectors (speed sin d, speed cos d), clamped to the end levels."""
    a, s, d = levels
    z = alt_msl if ref == "msl" else alt_msl - ground
    return np.array([np.interp(z, a, s * np.sin(d)), np.interp(z, a, s * np.cos(d))])


def test_openrocket_agl_and_msl_agree_at_500m_agl():
    p, _ = with_fake(lambda: ta.profile(SITE, "2026-06-15 18:00", "UTC", top_m=3000, n=3))
    m = p.mean
    assert m["alt_m"].iloc[0] == pytest.approx(SITE.elev_m)          # the frame's lowest row is the site ground
    with tempfile.TemporaryDirectory() as tmp:
        msl = or_import(ta.openrocket_wind_csv(m, Path(tmp) / "msl.csv"))
        agl = or_import(ta.openrocket_wind_csv(m, Path(tmp) / "agl.csv", altitude_ref="agl"))
        agl_g = or_import(ta.openrocket_wind_csv(m, Path(tmp) / "agl_g.csv", altitude_ref="agl", ground_m=SITE.elev_m))
        default = Path(tmp) / "d.csv"
        ta.openrocket_wind_csv(m, default)
        assert default.read_bytes() == (Path(tmp) / "msl.csv").read_bytes()     # default unchanged = msl
    assert agl[0][0] == 0.0 and np.allclose(agl[0], msl[0] - SITE.elev_m, atol=2e-3)
    assert np.array_equal(agl[0], agl_g[0])
    z = SITE.elev_m + 500.0
    w_msl = or_wind(msl, "msl", z, SITE.elev_m)
    w_agl = or_wind(agl, "agl", z, SITE.elev_m)
    assert np.allclose(w_msl, w_agl, atol=1e-6)
    # the profile itself at 500 m AGL, as a vector (dir_from: wind comes from d, OpenRocket's convention for the level direction)
    sp = np.interp(z, m["alt_m"], m["speed"])
    assert np.hypot(*w_msl) == pytest.approx(sp, rel=0.05)
    # the bug R-B2 guards against: MSL heights read with the AGL setting put the 500 m AGL wind 900 m too high
    wrong = or_wind(msl, "agl", z, SITE.elev_m)
    assert not np.allclose(wrong, w_msl, atol=1e-3)


def test_openrocket_altitude_ref_validated():
    df = pd.DataFrame({"alt_m": [900.0, 1000.0], "speed": [1.0, 2.0], "dir_from": [90.0, 90.0]})
    with tempfile.TemporaryDirectory() as tmp, pytest.raises(ValueError):
        ta.openrocket_wind_csv(df, Path(tmp) / "x.csv", altitude_ref="asl")
