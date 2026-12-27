"""V3 s1.219: landing drift with density-scaled descent (rocketry.landing_dispersion descent="density", the default since mr.04).
Offline: the fake atmospheres of tempest_arknet/tests."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tempest_arknet" / "tests")]
from tempest_arknet import api, rocketry as rk  # noqa: E402
from test_rocketry import mc_fake, with_wind  # noqa: E402

H = 7000.0


def with_rho(mc, H=H, rho0=1.2):
    r = mc.runs.copy()
    r["rho"] = rho0 * np.exp(-(r["alt_m"].to_numpy(float) - mc.site.elev_m) / H)
    return api.MonteCarlo(mc.site, mc.time_utc, mc.mean, mc.info, r)


def stage(z1, z2, v0):
    """seconds to fall from z2 to z1 at v0 * exp(z / 2H) (terminal speed in rho0 exp(-z/H))."""
    return 2 * H / v0 * (np.exp(-z1 / (2 * H)) - np.exp(-z2 / (2 * H)))


def test_default_is_density_and_constant_is_the_old_rule():
    mc = with_rho(with_wind(mc_fake(), 10.0, -4.0))
    kw = dict(apogee_agl_m=4000, main_agl_m=300, v_drogue=20, v_main=5)
    assert rk.DESCENT == "density"
    a, d = rk.landing_dispersion(mc, **kw), rk.landing_dispersion(mc, descent="density", **kw)
    assert a[0].equals(d[0]) and a[1].equals(d[1])
    b = rk.landing_dispersion(mc, descent="constant", **kw)
    t = 3700 / 20 + 300 / 5
    assert np.allclose(b[0]["east_m"], 10 * t) and np.allclose(b[0]["north_m"], -4 * t)
    assert (a[0]["east_m"] < b[0]["east_m"]).all()


def test_same_density_at_every_height_gives_the_old_answer():
    mc = with_rho(with_wind(mc_fake(), 10.0, -4.0), H=1e12)
    kw = dict(apogee_agl_m=4000, main_agl_m=300, v_drogue=20, v_main=5)
    a, b = rk.landing_dispersion(mc, **kw)[0], rk.landing_dispersion(mc, descent="constant", **kw)[0]
    assert np.allclose(a["east_m"], b["east_m"], rtol=1e-6) and np.allclose(a["north_m"], b["north_m"], rtol=1e-6)


def test_density_hand_case():
    mc = with_rho(with_wind(mc_fake(), 10.0, -4.0))
    pts, _ = rk.landing_dispersion(mc, apogee_agl_m=5000, main_agl_m=300, v_drogue=20, v_main=5, apogee_offset_m=(50, 0),
                                   descent="density")
    t = stage(300, 5000, 20) + stage(0, 300, 5)
    assert np.allclose(pts["east_m"], 10 * t + 50, rtol=1e-4) and np.allclose(pts["north_m"], -4 * t, rtol=1e-4)
    old, _ = rk.landing_dispersion(mc, apogee_agl_m=5000, main_agl_m=300, v_drogue=20, v_main=5, apogee_offset_m=(50, 0),
                                   descent="constant")
    assert (pts["east_m"] < old["east_m"]).all()                         # thin air crossed faster: less drift


def test_density_per_run_and_flag(monkeypatch):
    mc = with_rho(with_wind(mc_fake(n=4), 8.0, 0.0))
    r = mc.runs.copy()
    run = np.repeat(np.arange(4), len(mc.mean))
    r["rho"] = r["rho"].to_numpy(float) * np.where(run == 2, 2.0, 1.0)    # a uniform factor: same ratio to the ground, same drift
    mc2 = api.MonteCarlo(mc.site, mc.time_utc, mc.mean, mc.info, r)
    a = rk.landing_dispersion(mc, apogee_agl_m=3000, main_agl_m=300, descent="density")[0]
    b = rk.landing_dispersion(mc2, apogee_agl_m=3000, main_agl_m=300, descent="density")[0]
    assert np.allclose(a["east_m"], b["east_m"])
    monkeypatch.setattr(rk, "DESCENT", "constant")
    c = rk.landing_dispersion(mc, apogee_agl_m=3000, main_agl_m=300)[0]
    assert c.equals(rk.landing_dispersion(mc, apogee_agl_m=3000, main_agl_m=300, descent="constant")[0]) and not c.equals(a)


def test_bad_input():
    mc = with_rho(with_wind(mc_fake(), 10.0, -4.0))
    with pytest.raises(ValueError):
        rk.landing_dispersion(mc, apogee_agl_m=1000, descent="rho")
    r = mc.runs.copy(); r.loc[r.index[3], "rho"] = 0.0
    with pytest.raises(ValueError):
        rk.landing_dispersion(api.MonteCarlo(mc.site, mc.time_utc, mc.mean, mc.info, r), apogee_agl_m=1000, main_agl_m=300,
                              descent="density")
