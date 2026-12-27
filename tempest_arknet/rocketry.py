"""Rocketry outputs on Tempest-ARKNET atmospheres (final features #1-#8, 2026-12-10; Downloads/final_features.md).

Everything here is opt-in: profile(), monte_carlo() and global_atmosphere() are unchanged. Each function reads their
frames (Profile.mean, MonteCarlo.run_profile(i), MonteCarlo) and returns new ones.

    from tempest_arknet import rocketry as rk
    mc = rk.global_monte_carlo(31.0, -103.7, "2026-06-15 13:00", tz="America/Chicago", n=200)   # any site
    rk.derived(mc.mean, lat=31.0)                       # 1: viscosity, Re per metre, scale heights, g, geocentric
    at = rk.realisation(mc, 7); at(3000.0)              # 2: one sampled atmosphere for every body of one flight
    rk.landing_dispersion(mc, apogee_agl_m=3048)        # 3: landing points + 50/90/99 % ellipses
    rk.ballistic_wind(mc, [(300, .4), (1000, .35), (3000, .25)])
    rk.rocketpy_atmosphere(mc.run_profile(7))           # 4: env.set_atmospheric_model(**that)
    rk.gram_table(mc.mean, lat=31.0, lon=-103.7)        # 4: Earth-GRAM OUTPUT.csv column names and units
    rk.spread_scale(mc, 1.5)                            # 5: conservative-design spread
    rk.sigma_w(mc.mean, zi=1500, h_up=250, elev_m=900)  # 6: boundary-layer vertical-wind sd (with its known accuracy)
    rk.motor_soak(t2m_last_24h, tau_hours=6)            # 7: motor grain soak temperature
    rk.cloud_proxies(mc)                                # 8: LCL cloud-base and freezing-level proxies
"""
import numpy as np
import pandas as pd

from tempest.output import soak as _soak
from tempest.output import thermals as _th
from tempest.profiles import thermo
from tempest_weather_v2 import weather_calc as wc

from . import api

RD = thermo.RD
CHI2_2 = lambda q: -2.0 * np.log(1.0 - q)       # chi-square quantile, 2 degrees of freedom (exact)
SIGMA_W_ACCURACY = {"flat": "within x1.2 of Cloudnet lidar at flat sites (DP9)",
                    "complex": "1.5-2x too strong at complex-terrain / coastal sites (DP9 FAIL): treat as an upper bound"}


def _runs(obj, cols):
    """MonteCarlo -> {col: (n, L)}; a single profile frame -> {col: (1, L)}. Plus alt_m (L,)."""
    if isinstance(obj, api.MonteCarlo):
        return obj.mean["alt_m"].to_numpy(float), {c: obj.values(c).astype(float) for c in cols}
    return obj["alt_m"].to_numpy(float), {c: obj[c].to_numpy(float)[None, :] for c in cols}


# ------------------------------------------------------------------------------------------------ bridge: global -> MonteCarlo
def global_monte_carlo(lat, lon, when, tz=None, *, n=199, seed=0, elevation=None, top_m=None, step_m=250, name="site",
                       upper=None, low_rows=False, **global_kw) -> "api.MonteCarlo":
    """global_atmosphere() samples as a MonteCarlo on an altitude grid (m MSL), so every helper here, the OpenRocket
    export and percentiles work for any site. p, rho and the speed of sound come from each row's own T, RH and surface
    pressure (profiles.thermo, as tempest.output.coupled); above 18 km AGL the standard-atmosphere extension answers
    (flagged), as profile(). The site elevation is `elevation` or, if None, the grid ground (info["ground_m"]).
    upper="served" (s1.221, opt-in; None = the output above, bit for bit): above 18 km AGL the same extension that
    api.monte_carlo serves (balloon-trained 18-34 km, F1a and MSIS above) with the same seed, up to 1000 km.
    low_rows=True (s1.223, opt-in): extra rows 10 / 50 / 100 / 150 / 200 m above the site (api.LOW_ROWS_M)."""
    if upper not in (None, "served"):
        raise ValueError(f"upper must be None or 'served', got {upper!r}")
    from tempest.profiles.to_heights import HEIGHTS, PROFILE
    df, info = api.global_atmosphere(lat, lon, when, tz, n=n, seed=seed, elevation=elevation, **global_kw)
    x = df.to_numpy(np.float64)
    nh = len(HEIGHTS)
    blk = {k: x[:, i * nh:(i + 1) * nh] for i, k in enumerate(PROFILE)}
    t2m, sp, rh2m = (x[:, len(PROFILE) * nh + j] for j in range(3))
    # s1.220 (peer P9): global_atmosphere sets info["elevation_m"] = None when no elevation is given -> fall through to
    # the grid ground instead of float(None); a given elevation or a real elevation_m is used as before (bit for bit)
    elev = float(next((v for v in (info.get("elevation_m"), info.get("ground_m")) if v is not None), 0.0)
                 if elevation is None else elevation)
    if not np.allclose(HEIGHTS, api._core.HEIGHTS):
        raise RuntimeError("global and regional model heights differ: api._columns cannot be reused")
    th = api._core.thermo_column(HEIGHTS, blk["T"], blk["RH"], sp, t_sfc=t2m, rh_sfc=rh2m, z_sfc=elev)   # audit S6-01: honours set_speed_of_sound (bit-equal to thermo.column when fixed)
    atm = dict(u=blk["u"], v=blk["v"], T=blk["T"], RH=blk["RH"], t2m=t2m, sp=sp, rh2m=rh2m, p=th["p"], rho=th["rho"], a=th["a"])
    site = api.LaunchSite(name, float(lat), float(lon), elev)
    if upper == "served":
        t = api._utc(when, tz)
        alt_m = api._altitudes(site, top_m, step_m, api.MSIS_TOP_M, low_rows)
        cols, info = api._site_columns(atm, site, t, alt_m, api._run_seed(seed, lat, lon, t), api.DEFAULT_EXTENSION, None,
                                       dict(info, quality=list(info.get("quality", []))))
        return api.MonteCarlo(site, t, api._mean_table(alt_m, cols), info, api._runs_table(alt_m, cols))
    alt_m = api._altitudes(site, top_m, step_m, low_rows=low_rows)
    cols = api._columns(atm, elev, alt_m)
    info = dict(info, quality=list(info.get("quality", [])) + ([f"above-{elev + api.TOP_AGL_M:.0f}m-msl-standard-atmosphere-"
                                                                 "extension-not-model-output"] if alt_m[-1] > elev + api.TOP_AGL_M + 1e-6 else []))
    return api.MonteCarlo(site, api._utc(when, tz), api._mean_table(alt_m, cols), info, api._runs_table(alt_m, cols))


# ------------------------------------------------------------------------------------------------ 1: derived outputs (I20-I23)
DERIVED_EXTRA = False   # blueprint P0-4 (V3 0s2): opt-in mean free path / Knudsen, Stull wet bulb, saturated-layer flag
KN_L_CHAR_M = 1.0       # V3 0s8: body length (m) for the knudsen_slip flag (Kn = lambda / L >= 0.01)
CP_D, CP_V = 1004.7, 1846.0   # V3 0s8: J/(kg K), dry air / water vapour (ideal-mixture moist speed of sound)


def derived(frame: pd.DataFrame, lat: float, extra=None) -> pd.DataFrame:
    """Adds per altitude: mu (Pa s, Sutherland), nu (m2/s), re_per_m_per_ms (Reynolds number per metre of body length per
    m/s of airspeed: Re = re_per_m_per_ms * V * L), p / rho scale heights (m, local: -1 / dln x/dz), temp_lapse (K/m),
    gravity (m/s2, WGS84 normal gravity), geocentric latitude (deg) and geocentric radius (m) of the point.
    shortcut: altitude above MSL is used as height above the ellipsoid (geoid ignored, <= ~100 m), fine for g to 3e-5.
    extra (None = DERIVED_EXTRA, default False) also adds: mean_free_path_m (lambda = mu / p sqrt(pi Rd T / 2); the
    Knudsen number of a body of length L is lambda / L, > 0.01 = slip flow), and when rh is present wet_bulb_k (Stull
    2011, NaN outside its fit range RH 5-99 %, T -20..50 C; sea-level pressure fit) and saturated (rh >= 98 %).
    V3 0s8 (blueprint P0-4) adds to extra: k_therm (W/(m K), US76 eq. 53), knudsen (lambda / KN_L_CHAR_M),
    knudsen_slip (knudsen >= 0.01), freezing_level_m (lowest 0 C crossing of the column, NaN when none; same on every
    row) and, when rh is present, a_moist (m/s): ideal mixture of dry air and vapour, a = sqrt(cp/cv Rm T),
    q = thermo.mixing_q (no liquid water). shortcut: not Cramer 1993's CO2 / non-ideal terms (<= ~0.1 %)."""
    out = frame.copy()
    z, T, p, rho = (frame[c].to_numpy(float) for c in ("alt_m", "temp", "p", "rho"))
    mu = thermo.viscosity(T)
    out["mu"], out["nu"] = mu, mu / rho
    out["re_per_m_per_ms"] = rho / mu
    with np.errstate(divide="ignore"):   # audit S1-10: a flat layer (zero gradient) has no scale height -> NaN, not -inf
        for k, x in (("p_scale_height_m", p), ("rho_scale_height_m", rho)):
            d = np.gradient(np.log(x), z)
            out[k] = np.where(np.abs(d) > 1e-12, -1.0 / np.where(d == 0, 1.0, d), np.nan)
    out["temp_lapse"] = np.gradient(T, z)
    out["gravity"] = thermo.gravity_wgs84(lat, z)
    glat, r0 = thermo.geocentric(lat)
    out["geocentric_lat_deg"], out["radius_m"] = glat, r0 + z
    if DERIVED_EXTRA if extra is None else extra:
        out["mean_free_path_m"] = mu / p * np.sqrt(np.pi * RD * T / 2.0)
        out["k_therm"] = thermo.conductivity(T)
        out["knudsen"] = out["mean_free_path_m"] / KN_L_CHAR_M
        out["knudsen_slip"] = out["knudsen"].to_numpy() >= 0.01
        out["freezing_level_m"] = float(thermo.freezing_levels(z, T)[0])
        if "rh" in frame:
            q = thermo.mixing_q(T, frame["rh"].to_numpy(float), p)
            rm, cp = RD * (1 - q) + thermo.RV * q, CP_D * (1 - q) + CP_V * q
            out["a_moist"] = np.sqrt(cp / (cp - rm) * rm * T)
            out["wet_bulb_k"] = wet_bulb_stull(T, frame["rh"].to_numpy(float))
            out["saturated"] = frame["rh"].to_numpy(float) >= 98.0
    return out


def wet_bulb_stull(t_k, rh):
    """Wet-bulb temperature (K), Stull 2011 (J. Appl. Meteor. Climatol. 50, 2267): NaN outside RH 5-99 %, T -20..50 C."""
    t, rh = np.asarray(t_k, float) - 273.15, np.asarray(rh, float)
    with np.errstate(invalid="ignore"):
        tw = (t * np.arctan(0.151977 * np.sqrt(rh + 8.313659)) + np.arctan(t + rh) - np.arctan(rh - 1.676331)
              + 0.00391838 * rh ** 1.5 * np.arctan(0.023101 * rh) - 4.686035)
    ok = (rh >= 5) & (rh <= 99) & (t >= -20) & (t <= 50)
    return np.where(ok, tw + 273.15, np.nan)


# ------------------------------------------------------------------------------------------------ 2: one realisation per flight
def realisation(mc: "api.MonteCarlo", i: int):
    """Run i as ONE function of altitude (m MSL) -> pd.Series of every column. Give the same function to the ascent, the
    booster, the payload and the descent: all bodies of one flight then see the same sampled atmosphere (GRAM CorrTraj
    parity). Each run is a whole, vertically coherent column; i is the shared sample id. p and rho are log-interpolated.
    shortcut: one column above the launch site; for flights > ~50 km downrange use a second global draw there."""
    r = mc.run_profile(i)
    z = r["alt_m"].to_numpy(float)
    cols = [c for c in r.columns if c not in ("alt_m", "dir_from", "w_sd")]

    def at(alt_m: float) -> pd.Series:
        if not z[0] <= alt_m <= z[-1]:
            raise ValueError(f"{alt_m} m is outside run {i} ({z[0]:.0f}-{z[-1]:.0f} m)")
        s = {c: (np.exp(np.interp(alt_m, z, np.log(r[c]))) if c in api.LOG_INTERP else np.interp(alt_m, z, r[c])) for c in cols}
        s["speed"], s["dir_from"] = np.hypot(s["u"], s["v"]), float(api.wind_dir_from(s["u"], s["v"]))
        return pd.Series(s, name=i)
    at.sample_id = i
    return at


# ------------------------------------------------------------------------------------------------ 3: landing dispersion, ballistic wind
# V3 s1.219, the default since 2026-12-24 (mr.04 passed): "density" = each parachute falls at its terminal speed, v_* at the
# ground times sqrt(rho_ground / rho(z)) of that run (same drag, same mass: 1/sqrt(rho)). "constant" = one speed per stage at
# every height (the old rule; it gives the old numbers bit for bit).
DESCENT = "density"


def landing_dispersion(mc, apogee_agl_m=wc.FLIGHT_DEFAULT["apogee_m"], main_agl_m=wc.FLIGHT_DEFAULT["main_m"],
                       v_drogue=wc.FLIGHT_DEFAULT["v_drogue"], v_main=wc.FLIGHT_DEFAULT["v_main"], apogee_offset_m=(0.0, 0.0),
                       q=(0.5, 0.9, 0.99), dz=10.0, descent=None):
    """Descent drift per run: from apogee to the ground under drogue (above main_agl_m) then main, each layer carried by
    that run's wind for dz / v_descent seconds. -> (points, ellipses). points: run, east_m, north_m (from the pad;
    apogee_offset_m = where apogee is, east/north of the pad). ellipses: q, semi_major_m, semi_minor_m, azimuth_deg (of the
    major axis, clockwise from north), centre east/north; Gaussian ellipses from the sample covariance.
    descent (default DESCENT, "density"): "density" (s1.219) = v_drogue and v_main are the rates at the ground, each layer
    falls at that rate times sqrt(rho_ground / rho) of the run (terminal speed), so thin air high up is crossed faster and
    drifts less; "constant" = the old rule, the descent rates are constant per stage (no density correction)."""
    descent = DESCENT if descent is None else descent
    if descent not in ("constant", "density"):
        raise ValueError(f"descent must be 'constant' or 'density', not {descent!r}")
    if not (0 < main_agl_m <= apogee_agl_m and v_drogue > 0 and v_main > 0):
        raise ValueError("need 0 < main_agl_m <= apogee_agl_m and positive descent rates")
    alt, w = _runs(mc, ("u", "v") if descent == "constant" else ("u", "v", "rho"))
    z = alt - (mc.site.elev_m if isinstance(mc, api.MonteCarlo) else alt[0])
    if apogee_agl_m > z[-1]:
        raise ValueError(f"apogee {apogee_agl_m} m AGL is above the profile top {z[-1]:.0f} m AGL")
    bot = np.arange(0.0, apogee_agl_m, dz)
    lay = np.minimum(dz, apogee_agl_m - bot)                            # the last layer may be partial
    mid = bot + lay / 2                                                 # audit AUD-014: a short top layer was dropped
    t = lay / np.where(mid > main_agl_m, v_drogue, v_main)
    if descent == "constant":
        e = np.stack([np.interp(mid, z, r) for r in w["u"]]) @ t + apogee_offset_m[0]
        nn = np.stack([np.interp(mid, z, r) for r in w["v"]]) @ t + apogee_offset_m[1]
    else:
        with np.errstate(divide="ignore", invalid="ignore"):
            lr = np.log(w["rho"])
        if not np.isfinite(lr).all():
            raise ValueError("descent='density' needs a positive, finite rho in every run")
        T = t * np.exp(0.5 * (np.stack([np.interp(mid, z, r) for r in lr]) - np.stack([np.interp(0.0, z, r) for r in lr])[:, None]))
        e = (np.stack([np.interp(mid, z, r) for r in w["u"]]) * T).sum(1) + apogee_offset_m[0]
        nn = (np.stack([np.interp(mid, z, r) for r in w["v"]]) * T).sum(1) + apogee_offset_m[1]
    pts = pd.DataFrame({"run": np.arange(len(e)), "east_m": e, "north_m": nn})
    c = np.cov(np.stack([e, nn])) if len(e) > 1 else np.zeros((2, 2))
    lam, vec = np.linalg.eigh(c)
    az = float(np.degrees(np.arctan2(vec[0, 1], vec[1, 1])) % 180.0)     # major axis (largest eigenvalue, column 1)
    ell = pd.DataFrame([dict(q=k, semi_major_m=np.sqrt(CHI2_2(k) * max(lam[1], 0)), semi_minor_m=np.sqrt(CHI2_2(k) * max(lam[0], 0)),
                             azimuth_deg=az, centre_east_m=e.mean(), centre_north_m=nn.mean()) for k in q])
    return pts, ell


def ballistic_wind(mc, layers):
    """Ballistic (weighted) wind for unguided-rocket launcher settings. layers: [(top_agl_m, weight), ...] in rising order,
    the rocket's wind-weighting factors (from its own trajectory analysis; normalised here); each layer's wind is the
    height-mean of the run's wind from the previous top (or the ground). -> DataFrame run, u, v, speed, dir_from."""
    tops = np.array([float(a) for a, _ in layers]); wts = np.array([float(b) for _, b in layers])
    if len(tops) == 0 or np.any(np.diff(tops) <= 0) or tops[0] <= 0 or np.any(wts < 0) or wts.sum() <= 0:
        raise ValueError("layers: rising positive tops, non-negative weights, not all zero")
    alt, w = _runs(mc, ("u", "v"))
    z = alt - (mc.site.elev_m if isinstance(mc, api.MonteCarlo) else alt[0])
    if tops[-1] > z[-1]:
        raise ValueError("the top layer is above the profile")
    wts = wts / wts.sum()
    out = {}
    for c in ("u", "v"):
        lm = []
        for lo, hi in zip(np.concatenate([[0.0], tops[:-1]]), tops):
            g = np.linspace(lo, hi, 51)
            lm.append(np.stack([np.interp(g, z, r) for r in w[c]]).mean(1))
        out[c] = np.stack(lm, 1) @ wts
    return pd.DataFrame({"run": np.arange(len(out["u"])), "u": out["u"], "v": out["v"], "speed": np.hypot(out["u"], out["v"]),
                         "dir_from": api.wind_dir_from(out["u"], out["v"])})


# ------------------------------------------------------------------------------------------------ 4: RocketPy / Earth-GRAM tables
def rocketpy_atmosphere(frame: pd.DataFrame) -> dict:
    """One profile (Profile.mean, Profile.sigma(k) or MonteCarlo.run_profile(i)) -> keyword arguments for RocketPy's
    Environment.set_atmospheric_model: type "custom_atmosphere" and (height m MSL, value) arrays for pressure (Pa),
    temperature (K), wind_u (m/s, toward east) and wind_v (m/s, toward north)."""
    z = frame["alt_m"].to_numpy(float)
    pair = lambda c: np.column_stack([z, frame[c].to_numpy(float)]).tolist()
    return dict(type="custom_atmosphere", pressure=pair("p"), temperature=pair("temp"), wind_u=pair("u"), wind_v=pair("v"))


def gram_table(frame: pd.DataFrame, lat: float, lon: float) -> pd.DataFrame:
    """Profile.mean -> a table with Earth-GRAM OUTPUT.csv column names and units (km, deg, m/s2, K, Pa, kg/m3, %), so
    code reading GRAM output reads it unchanged. Standard deviations are filled where the frame has them."""
    d = derived(frame, lat)
    sd = lambda c: frame[c].to_numpy(float) if c in frame else np.full(len(frame), np.nan)
    return pd.DataFrame({
        "Height_km": d["alt_m"] / 1e3, "Latitude_deg": lat, "LongitudeE_deg": lon % 360.0,
        "TotalRadius_km": d["radius_m"] / 1e3, "Gravity_ms2": d["gravity"],
        "Temperature_K": d["temp"], "Pressure_Pa": d["p"], "Density_kgm3": d["rho"],
        "PressureScaleHeight_km": d["p_scale_height_m"] / 1e3, "DensityScaleHeight_km": d["rho_scale_height_m"] / 1e3,
        "SpeedOfSound_ms": d["sos"], "DensityStandardDeviation_pct": 100.0 * sd("rho_sd") / d["rho"],
        "EWWind_ms": d["u"], "NSWind_ms": d["v"], "VerticalWind_ms": d["w"] if "w" in d else np.nan,
        "EWStandardDeviation_ms": sd("u_sd"), "NSStandardDeviation_ms": sd("v_sd"),
        "VerticalStandardDeviation_ms": sd("w_sd")})


# ------------------------------------------------------------------------------------------------ 5: spread knob
SPREAD_HYDROSTATIC = True   # blueprint P0-2 (V3 0s0): re-integrate p after scaling T; False = the old fixed-p shortcut


def spread_scale(mc: "api.MonteCarlo", k=1.0, bands=None, hydrostatic=None, hydro_tol=None) -> "api.MonteCarlo":
    """Conservative-design spread (GRAM RandomPerturbationScale parity): each run -> mean + k * (run - mean) for u, v, w,
    temp and rh, per height (k = 1.0 gives the same runs back). bands: [(lo_agl_m, hi_agl_m, k), ...] instead of one k
    (outside every band k = 1). rh is clipped to 0-100; rho = p / (Rd T_v) is kept at the run's pressure (rho * T_old /
    T_new) and the speed of sound scales with sqrt(T).
    hydrostatic (None = SPREAD_HYDROSTATIC, default True): p is re-integrated upward from the unchanged lowest level,
    ln p_new = ln p_old - int g/Rd (1/Tv_new - 1/Tv_old) dz, so each scaled run stays as hydrostatic as the input run
    (Tv_old = p / (Rd rho) from the run itself, the moisture factor from thermo.mixing_q at the old p); rho = p_new /
    (Rd Tv_new). hydrostatic=False is the old shortcut (fixed p, rho * T_old / T_new: ~0.1 % p error per 1 K x 10 km).
    hydro_tol (V3 s2.10, opt-in, Pa): the new moisture factor is re-evaluated at the new p until max |dp| < hydro_tol (at
    most 8 passes), with WGS84 gravity at the site latitude; None = one pass at the old p with gravity() (unchanged)."""
    alt = mc.mean["alt_m"].to_numpy(float)
    zz = alt - mc.site.elev_m
    kz = np.full(len(alt), float(k))
    if bands is not None:
        kz[:] = 1.0
        for lo, hi, kb in bands:
            kz[(zz >= lo) & (zz < hi)] = float(kb)
    if np.any(kz < 0):
        raise ValueError("scale factors must be >= 0")
    cols = {c: mc.values(c).astype(float) for c in ("temp", "p", "rho", "rh", "sos", "u", "v", "w")}
    t_old, rh_old = cols["temp"].copy(), cols["rh"].copy()
    for c in ("u", "v", "w", "temp", "rh"):
        x = cols[c]
        if np.isfinite(x).any():
            m = x.mean(0)
            cols[c] = m + kz[None, :] * (x - m)
    cols["rh"] = np.clip(cols["rh"], 0.0, 100.0)
    if np.any(cols["temp"] <= 0):
        raise ValueError("scaled temperature <= 0 K: k is too large")
    hyd = SPREAD_HYDROSTATIC if hydrostatic is None else bool(hydrostatic)
    if hyd:
        cols["p"], cols["rho"] = _reintegrate_p(alt, cols["p"], cols["rho"], t_old, rh_old, cols["temp"], cols["rh"],
                                                tol=hydro_tol, lat=mc.site.lat if hydro_tol is not None else None)
    else:
        cols["rho"] = cols["rho"] * t_old / cols["temp"]
    cols["sos"] = cols["sos"] * np.sqrt(cols["temp"] / t_old)
    info = dict(mc.info, quality=list(mc.info.get("quality", [])) + [f"spread-scaled-k{k if bands is None else 'bands'}-not-calibrated"])
    return api.MonteCarlo(mc.site, mc.time_utc, api._mean_table(alt, cols), info, api._runs_table(alt, cols))


def _reintegrate_p(alt, p, rho, t_old, rh_old, t_new, rh_new, tol=None, lat=None, max_pass=8):
    """(p_new, rho_new) for runs x heights: the hydrostatic change of ln p from Tv_old -> Tv_new, integrated upward
    (trapezoid) from the lowest level, where p is kept. Non-finite cells keep the shortcut (rho * T_old / T_new).
    V3 s2.10 (opt-in): tol (Pa) -> the new moisture factor at the new p, passes until max |dp| < tol (RuntimeError after
    max_pass); lat -> WGS84 gravity. Defaults: one pass at the old p, gravity()."""
    tv_old = p / (RD * rho)
    vf = lambda t, rh, pp: 1.0 + (thermo.RV / RD - 1.0) * thermo.mixing_q(t, np.nan_to_num(rh, nan=0.0), pp)
    g = thermo.gravity(alt) if lat is None else thermo.gravity_wgs84(lat, alt)
    dz = np.diff(alt)[None, :]
    p_new = p
    for _ in range(1 if tol is None else max_pass):
        tv_new = tv_old * (t_new / t_old) * vf(t_new, rh_new, p_new) / vf(t_old, rh_old, p)
        integrand = g[None, :] / RD * (1.0 / tv_new - 1.0 / tv_old)
        corr = np.concatenate([np.zeros((p.shape[0], 1)), np.cumsum(0.5 * (integrand[:, 1:] + integrand[:, :-1]) * dz, 1)], 1)
        p_prev, p_new = p_new, p * np.exp(-corr)
        if tol is not None and np.nanmax(np.abs(p_new - p_prev), initial=0.0) < tol:
            break
    else:
        if tol is not None:
            raise RuntimeError(f"_reintegrate_p: not converged to {tol} Pa in {max_pass} passes")
    rho_new = p_new / (RD * tv_new)
    bad = ~np.isfinite(p_new) | ~np.isfinite(rho_new)
    if bad.any():                       # a NaN level poisons the cumsum above it: fall back to fixed p there
        p_new = np.where(bad, p, p_new)
        rho_new = np.where(bad, rho * t_old / t_new, rho_new)
    return p_new, rho_new


# ------------------------------------------------------------------------------------------------ 6: boundary-layer sigma_w
def sigma_w(frame: pd.DataFrame, zi, h_up, elev_m, terrain="flat") -> pd.DataFrame:
    """Convective boundary-layer vertical-wind standard deviation (Lenschow 1980, tempest/output/thermals.py) on the
    frame's altitudes. zi: boundary-layer height (m), h_up: surface sensible heat flux (W/m2, upward +), both from the
    user (a forecast or a sounding). Air temperature and density at the ground come from the frame's first row.
    attrs["accuracy"] says how far to trust it (DP9: good at flat sites, too strong in complex terrain)."""
    if terrain not in SIGMA_W_ACCURACY:
        raise ValueError(f"terrain must be one of {tuple(SIGMA_W_ACCURACY)}")
    z = frame["alt_m"].to_numpy(float) - float(elev_m)
    ws = _th.w_star(h_up, zi, frame["temp"].iloc[0], frame["rho"].iloc[0])
    out = pd.DataFrame({"alt_m": frame["alt_m"].to_numpy(float), "sigma_w": _th.sigma_w(z, zi, ws)})
    out.attrs.update(w_star=float(ws), terrain=terrain, accuracy=SIGMA_W_ACCURACY[terrain])
    return out


# ------------------------------------------------------------------------------------------------ 7: motor soak
def motor_soak(t2m_hist, tau_hours):
    """Motor grain soak temperature from the 24 hourly 2 m temperatures before launch (oldest first, the last = launch
    hour; (24,) or (n, 24) for Monte Carlo runs). tau_hours: the motor's thermal time constant (from its maker or a test;
    none is invented here). -> dict T_soak, t2m_min24, t2m_max24 (K), as tempest/output/soak.py."""
    h = np.asarray(t2m_hist, float)
    if h.shape[-1] != _soak.HOURS or not np.isfinite(h).all() or tau_hours <= 0:
        raise ValueError(f"need {_soak.HOURS} finite hourly temperatures (oldest first) and tau_hours > 0")
    return _soak.summary(h, tau_hours)


# ------------------------------------------------------------------------------------------------ 8: cloud-base / freezing proxies
def cloud_proxies(obj) -> pd.DataFrame:
    """Per run (or for one profile): lcl_agl_m, the lifting condensation level from the ground temperature and dew point
    (Espy: 125 m per K of dew-point spread, a cumulus cloud-base PROXY), and the lowest / highest 0 C level (m MSL) with
    the number of crossings. Not a cloud, visibility or precipitation forecast: use the official forecast for those."""
    alt, w = _runs(obj, ("temp", "rh"))
    td = wc.dew_point_k(w["temp"][:, 0], np.clip(w["rh"][:, 0], 1e-3, 100.0))
    lo, hi, n = thermo.freezing_levels(alt, w["temp"])
    out = pd.DataFrame({"run": np.arange(len(td)), "lcl_agl_m": 125.0 * np.maximum(w["temp"][:, 0] - td, 0.0),
                        "freezing_lowest_m": lo, "freezing_highest_m": hi, "freezing_crossings": n})
    out.attrs["label"] = "proxy"
    return out
