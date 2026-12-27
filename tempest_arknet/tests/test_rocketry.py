"""Self-checks for tempest_arknet/rocketry.py (final features #1-#8). Offline: fake atmospheres, no model assets.

    python tempest_arknet/tests/test_rocketry.py
"""
import sys
import traceback
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
import tempest_arknet as ta  # noqa: E402
from tempest_arknet import api  # noqa: E402
from tempest_arknet import rocketry as rk  # noqa: E402
from test_tempest_arknet import SITE, fake_atm, raises, with_fake  # noqa: E402

WHEN = "2026-06-15 18:00"
GRAM_COLS = set(("ElapsedTime_s,Height_km,Latitude_deg,LongitudeE_deg,TotalRadius_km,LatitudeRadius_km,Gravity_ms2,Temperature_K,"
                 "Pressure_Pa,Density_kgm3,PressureScaleHeight_km,DensityScaleHeight_km,SpeedOfSound_ms,DensityStandardDeviation_pct,"
                 "EWWind_ms,NSWind_ms,VerticalWind_ms,EWStandardDeviation_ms,NSStandardDeviation_ms,VerticalStandardDeviation_ms").split(","))


def mc_fake(n=3, top_m=6000):
    return with_fake(lambda: ta.monte_carlo(SITE, WHEN, "UTC", n=n, top_m=top_m), n=n)[0]


def with_wind(mc, u, v):
    """The same MonteCarlo with every run's wind set to (u, v)."""
    r = mc.runs.copy(); r["u"], r["v"] = u, v
    return api.MonteCarlo(mc.site, mc.time_utc, mc.mean, mc.info, r)


def test_derived_formulas():
    d = rk.derived(mc_fake().mean, SITE.lat)
    T0 = d["temp"].iloc[0]
    assert np.isclose(rk.thermo.viscosity(288.15), 1.7894e-5, rtol=1e-3)                 # USSA76 sea-level mu
    hp = rk.RD * d["temp"] / d["gravity"]                                                   # dry hydrostatic scale height
    assert np.allclose(d["p_scale_height_m"].iloc[1:-1], hp.iloc[1:-1], rtol=0.02)
    assert 9.78 < d["gravity"].iloc[0] < 9.80 and (np.diff(d["gravity"]) < 0).all()
    assert np.allclose(d["re_per_m_per_ms"], 1 / d["nu"]) and 5e4 < d["re_per_m_per_ms"].iloc[0] < 8e4
    assert d["geocentric_lat_deg"].iloc[0] < SITE.lat and d["radius_m"].iloc[0] > 6.37e6 and T0 > 0


def test_realisation_is_one_atmosphere():
    mc = mc_fake()
    at = rk.realisation(mc, 1)
    r = mc.run_profile(1)
    for k in (0, 7, len(r) - 1):
        s = at(r["alt_m"].iloc[k])
        assert np.isclose(s["temp"], r["temp"].iloc[k]) and np.isclose(s["p"], r["p"].iloc[k]) and np.isclose(s["u"], r["u"].iloc[k])
    up, down = at(3210.0), at(3210.0)                                  # ascent and descent bodies: the same numbers
    assert up.equals(down) and at.sample_id == 1 and not np.isclose(up["temp"], rk.realisation(mc, 0)(3210.0)["temp"])
    assert raises(ValueError, at, 1.0)


def test_landing_hand_case():
    mc = with_wind(mc_fake(), 10.0, -4.0)
    pts, ell = rk.landing_dispersion(mc, apogee_agl_m=1000, main_agl_m=300, v_drogue=20, v_main=5, apogee_offset_m=(50, 0), descent="constant")
    want_t = 700 / 20 + 300 / 5                                         # 95 s of descent
    assert np.allclose(pts["east_m"], 10 * want_t + 50) and np.allclose(pts["north_m"], -4 * want_t)
    assert np.allclose(ell["semi_major_m"], 0, atol=1e-6)
    assert raises(ValueError, rk.landing_dispersion, mc, apogee_agl_m=1000, main_agl_m=2000)
    assert raises(ValueError, rk.landing_dispersion, mc, apogee_agl_m=9000)


def test_landing_ellipse_coverage():
    rng = np.random.default_rng(3)
    mc = mc_fake(n=2000)
    r = mc.runs.copy()
    nlev = len(mc.mean)
    r["u"] = np.repeat(rng.normal(5, 3, 2000), nlev); r["v"] = np.repeat(rng.normal(0, 1, 2000), nlev)
    mc = api.MonteCarlo(mc.site, mc.time_utc, mc.mean, mc.info, r)
    pts, ell = rk.landing_dispersion(mc, apogee_agl_m=1000, main_agl_m=300, v_drogue=20, v_main=5, descent="constant")
    e90 = ell.set_index("q").loc[0.9]
    assert abs(e90["azimuth_deg"] - 90) < 5                             # major axis east-west (u spread larger)
    th = np.radians(e90["azimuth_deg"])
    de, dn = pts["east_m"] - e90["centre_east_m"], pts["north_m"] - e90["centre_north_m"]
    a = de * np.sin(th) + dn * np.cos(th); b = de * np.cos(th) - dn * np.sin(th)
    inside = ((a / e90["semi_major_m"]) ** 2 + (b / e90["semi_minor_m"]) ** 2 <= 1).mean()
    assert 0.88 < inside < 0.92, inside


def test_ballistic_wind():
    mc = with_wind(mc_fake(), 6.0, 8.0)
    b = rk.ballistic_wind(mc, [(300, 0.5), (1000, 0.3), (3000, 0.2)])
    assert np.allclose(b["speed"], 10.0) and np.allclose(b["dir_from"], np.degrees(np.arctan2(-6, -8)) % 360)
    r = mc.runs.copy(); z = r["alt_m"] - SITE.elev_m
    r["u"], r["v"] = np.where(z < 1000, 0.0, 10.0), 0.0
    b2 = rk.ballistic_wind(api.MonteCarlo(mc.site, mc.time_utc, mc.mean, mc.info, r), [(1000, 1.0), (3000, 1.0)])
    assert np.allclose(b2["u"], 0.5 * 1.25 + 0.5 * 10.0, atol=0.1)   # layer 1: 0 m/s but a 750-1000 m ramp (mean 1.25), layer 2: 10
    assert raises(ValueError, rk.ballistic_wind, mc, [(1000, 1), (500, 1)]) and raises(ValueError, rk.ballistic_wind, mc, [(9000, 1)])


def test_rocketpy_and_gram_tables():
    mc = mc_fake()
    d = rk.rocketpy_atmosphere(mc.run_profile(0))
    assert d["type"] == "custom_atmosphere" and len(d["pressure"]) == len(mc.mean)
    assert d["temperature"][0] == [mc.mean["alt_m"].iloc[0], mc.values("temp")[0, 0]] and d["wind_v"][3][1] == mc.values("v")[0, 3]
    g = rk.gram_table(mc.mean, SITE.lat, SITE.lon)
    assert set(g.columns) <= GRAM_COLS, set(g.columns) - GRAM_COLS
    assert np.isclose(g["LongitudeE_deg"].iloc[0], SITE.lon + 360) and np.allclose(g["Height_km"], mc.mean["alt_m"] / 1e3)
    assert np.allclose(g["EWStandardDeviation_ms"], mc.mean["u_sd"])


def test_spread_scale():
    mc = mc_fake(n=5)
    same = rk.spread_scale(mc, 1.0)
    for c in ("u", "v", "temp", "rho", "sos", "rh", "p"):
        assert np.allclose(same.values(c), mc.values(c)), c
    k2 = rk.spread_scale(mc, 2.0, hydrostatic=False)                                     # the old fixed-p shortcut
    assert np.allclose(k2.mean["u_sd"], 2 * mc.mean["u_sd"]) and np.allclose(k2.mean["u"], mc.mean["u"])
    assert np.allclose(k2.values("rho") * k2.values("temp"), mc.values("rho") * mc.values("temp"))   # same p, ideal gas
    zz = mc.mean["alt_m"] - SITE.elev_m
    kb = rk.spread_scale(mc, bands=[(0, 1000, 3.0)])
    low = (zz < 1000).to_numpy()
    assert np.allclose(kb.mean["temp_sd"][low], 3 * mc.mean["temp_sd"][low]) and np.allclose(kb.mean["temp_sd"][~low], mc.mean["temp_sd"][~low])
    assert raises(ValueError, rk.spread_scale, mc, -1.0) and any("spread-scaled" in q for q in k2.info["quality"])


def _hyd_residual(m):
    """Per run, max |d ln p / dz + g / (Rd Tv)| * H0 (dimensionless; Tv = p / (Rd rho)) on the trapezoid grid."""
    z = m.mean["alt_m"].to_numpy(float)
    p, rho = m.values("p"), m.values("rho")
    a = rk.thermo.gravity(z)[None, :] * rho / p                                   # g / (Rd Tv)
    r = np.diff(np.log(p), axis=1) / np.diff(z)[None, :] + 0.5 * (a[:, 1:] + a[:, :-1])
    return np.abs(r).max(1) * 8000.0


def test_spread_scale_hydrostatic():
    """Blueprint P0-2 (V3 0s0): default re-integrates p; scaled runs stay as hydrostatic as the input; k=1 unchanged."""
    mc = mc_fake(n=5)
    assert rk.SPREAD_HYDROSTATIC is True
    same = rk.spread_scale(mc, 1.0)
    for c in ("temp", "rho", "p", "sos"):
        assert np.allclose(same.values(c), mc.values(c), rtol=1e-12), c
    k2, old = rk.spread_scale(mc, 2.0), rk.spread_scale(mc, 2.0, hydrostatic=False)
    assert np.allclose(k2.values("p")[:, 0], mc.values("p")[:, 0], rtol=1e-12)            # surface p kept
    r_in, r_new, r_old = _hyd_residual(mc), _hyd_residual(k2), _hyd_residual(old)
    print("residual in/new/old", r_in.max(), r_new.max(), r_old.max())
    assert (r_new <= r_in + 1e-9).all() and (r_old > r_in + 1e-6).any()                 # shortcut breaks balance
    tv = k2.values("p") / (rk.RD * k2.values("rho"))
    assert np.all(np.isfinite(tv)) and np.all(tv > 0)
    assert np.allclose(k2.values("temp"), old.values("temp")) and np.allclose(k2.values("sos"), old.values("sos"))


def test_sigma_w():
    m = mc_fake().mean
    s = rk.sigma_w(m, zi=1500, h_up=300, elev_m=SITE.elev_m)
    z = m["alt_m"] - SITE.elev_m
    assert (s["sigma_w"][z >= 1500] == 0).all() and s["sigma_w"].max() > 0.5 and "flat" in s.attrs["terrain"]
    assert (rk.sigma_w(m, zi=1500, h_up=-20, elev_m=SITE.elev_m)["sigma_w"] == 0).all()        # stable: no thermals
    assert "too strong" in rk.sigma_w(m, 1500, 300, SITE.elev_m, terrain="complex").attrs["accuracy"]
    assert raises(ValueError, rk.sigma_w, m, 1500, 300, SITE.elev_m, terrain="hills")


def test_motor_soak():
    s = rk.motor_soak(np.full(24, 290.0), tau_hours=6)
    assert np.isclose(s["T_soak"], 290.0)
    h = np.linspace(280, 300, 24)
    s2 = rk.motor_soak(np.stack([h, h]), tau_hours=3)
    assert 280 < s2["T_soak"][0] < 300 and s2["T_soak"][0] > h.mean() and s2["t2m_min24"][1] == 280
    assert raises(ValueError, rk.motor_soak, np.full(12, 290.0), 6) and raises(ValueError, rk.motor_soak, np.full(24, 290.0), 0)


def test_cloud_proxies():
    mc = mc_fake()
    c = rk.cloud_proxies(mc)
    td = rk.wc.dew_point_k(mc.values("temp")[:, 0], mc.values("rh")[:, 0])
    assert np.allclose(c["lcl_agl_m"], 125 * (mc.values("temp")[:, 0] - td)) and (c["lcl_agl_m"] > 1000).all()
    T, z = mc.values("temp")[0], mc.mean["alt_m"].to_numpy()
    j = np.flatnonzero((T[:-1] > 273.15) & (T[1:] <= 273.15))[0]
    assert z[j] <= c["freezing_lowest_m"][0] <= z[j + 1] and c.attrs["label"] == "proxy"
    one = rk.cloud_proxies(mc.run_profile(0))
    assert len(one) == 1 and np.isclose(one["lcl_agl_m"][0], c["lcl_agl_m"][0])


def test_global_bridge_matches_regional_columns():
    """global_monte_carlo on a fake global sample reproduces monte_carlo on the same atmospheres (same _columns path)."""
    atm, _ = fake_atm(n=4, seed=2)
    x = np.column_stack([atm["u"], atm["v"], atm["T"], atm["RH"], atm["t2m"], atm["sp"], atm["rh2m"]])
    fake = lambda *a, **k: (pd.DataFrame(x), dict(ground_m=SITE.elev_m, quality=[]))
    with mock.patch.object(api, "global_atmosphere", fake):
        g = rk.global_monte_carlo(SITE.lat, SITE.lon, WHEN, "UTC", n=4, top_m=6000)
    r = with_fake(lambda: ta.monte_carlo(SITE, WHEN, "UTC", n=4, top_m=6000, seed=2), n=4)[0]
    for c in ("temp", "u", "v", "rh"):
        assert np.allclose(g.values(c), r.values(c)), c
    assert np.allclose(g.values("p"), r.values("p"), rtol=2e-3) and g.site.elev_m == SITE.elev_m and g.n == 4


def main() -> int:
    tests = [(n, f) for n, f in globals().items() if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn(); print(f"ok   {name}")
        except Exception:
            failed += 1; print(f"FAIL {name}"); traceback.print_exc()
    print(f"\n{len(tests) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
