"""s1.227 (peer F9, F10): tempest_arknet.corridor.
F10: anchors of a track crossing 180 stay on the track (unwrapped interpolation); a track without a crossing is unchanged.
F9: opt-in CORRIDOR_PAD_ELEVATION samples the pad at the track's first altitude, as api.monte_carlo samples a site."""
import os

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAVE_BUNDLE = os.path.isdir(os.path.join(ROOT, "models/global/bundle_v3"))


@pytest.fixture(scope="module")
def runtime():
    if not HAVE_BUNDLE:
        pytest.skip("no global bundle")
    cwd = os.getcwd()
    os.chdir(ROOT)
    from tempest_arknet.api import _global_runtime
    yield _global_runtime("models/global/bundle_v3")
    os.chdir(cwd)


def test_dateline_anchors_stay_on_track(runtime):
    from tempest_arknet.corridor import Corridor
    lon = np.linspace(177.86, 187.0, 7)                       # 177.86 E -> 173 W (given as 187 and as -173)
    lat = np.full(7, -15.0)
    alt, ts = np.linspace(0.0, 30000.0, 7), np.linspace(0.0, 600.0, 7)
    for lo in (lon, (lon + 180.0) % 360.0 - 180.0):
        c = Corridor(lat, lo, alt, ts, "2021-03-01 00:00", tz="UTC", n=8, seed=1, anchor_km=200.0, runtime=runtime)
        d = np.abs(((c.alon - 182.43) + 180.0) % 360.0 - 180.0)
        assert (d <= 4.6 + 1e-6).all(), c.alon                # every anchor within the track's span around 182.4
        assert ((c.alon >= -180.0) & (c.alon < 180.0)).all()


def test_no_crossing_anchors_bit_for_bit(runtime):
    from tempest_arknet.corridor import Corridor
    lat, lon = np.linspace(28.0, 31.0, 9), np.linspace(-80.5, -70.0, 9)
    alt, ts = np.linspace(0.0, 30000.0, 9), np.linspace(0.0, 600.0, 9)
    c = Corridor(lat, lon, alt, ts, "2021-03-01 00:00", tz="UTC", n=8, seed=1, anchor_km=200.0, runtime=runtime)
    old = np.interp(c.sa, c.s, (lon + 180.0) % 360.0 - 180.0)  # the formula before s1.227
    assert np.array_equal(c.alon, old)


def test_pad_elevation_opt_in(runtime):
    from tempest_arknet import api
    from tempest_arknet import corridor as cm
    lat, lon = np.array([28.25, 28.6]), np.array([102.03, 102.4])   # inland high pad, 1825 m
    alt, ts = np.array([1825.0, 12000.0]), np.array([0.0, 120.0])
    kw = dict(tz="UTC", n=24, seed=3, anchor_km=200.0, runtime=runtime, top_m=12000.0)
    a = cm.Corridor(lat, lon, alt, ts, "2021-01-15 06:00", **kw)
    assert a.ground[0] != 1825.0 and not any("corridor-pad" in q for q in a.info["quality"])
    try:
        cm.CORRIDOR_PAD_ELEVATION = True
        b = cm.Corridor(lat, lon, alt, ts, "2021-01-15 06:00", **kw)
    finally:
        cm.CORRIDOR_PAD_ELEVATION = False
    assert b.ground[0] == 1825.0 and any("corridor-pad-at-track-altitude-1825m" in q for q in b.info["quality"])
    a2 = cm.Corridor(lat, lon, alt, ts, "2021-01-15 06:00", **kw)
    assert np.array_equal(a.wcols, a2.wcols)                      # flag off again -> same as before
    os.chdir(ROOT)
    m = api.monte_carlo(api.LaunchSite("pad", 28.25, 102.03, 1825.0), "2021-01-15 06:00", "UTC", n=24, seed=3, top_m=12000.0)
    z = 3000.0
    ref = float(np.interp(z, m.mean["alt_m"], m.mean["p"]))
    k = int(np.argmin(np.abs(a.Z - z)))
    pa, pb = (float(np.exp(c.cols[0, 1, :, k]).mean()) for c in (a, b))
    assert abs(pb - ref) < abs(pa - ref), (pa, pb, ref)          # the pad now agrees better with the served site
