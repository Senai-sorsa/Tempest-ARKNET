"""Weather at a launch site for a given day, from Tempest-ARKNET.

    from tempest_arknet import LaunchSite, profile, monte_carlo, launch_window
    site = LaunchSite("West TX", lat=31.024, lon=-103.6616, elev_m=900)
    prof = profile(site, "2026-06-15 13:00", tz="America/Chicago")
    prof.mean          # mean + standard deviation per altitude
    prof.sigma(-3)     # mean - 3 sigma profile
    mc = monte_carlo(site, "2026-06-15 13:00", tz="America/Chicago", n=500)
    mc.runs            # one row per run per altitude
    mc.percentiles([5, 50, 95])

Same interface as the earthgram package (dynamics/tools/weather/earthgram); the engine is
tempest_weather.api.atmosphere_set: n whole, vertically coherent atmospheres at 44 heights
from 10 m to 18 km above ground, from ERA5 (past), Tempest's corrected IFS forecast (0.75-7.5
days ahead) or the calibrated climate generator (further ahead); plus, for today, the last
3 days and up to 15 days ahead, the live ECMWF + WeatherNext 2 ensemble (nearterm.py) and the
latest nearby METAR. `Profile.info` says which answered. The mean and standard deviations are
statistics of those samples.

Coverage: only the trained regions (NM/TX 31-34 N, 108-101 W; Denver 38-40 N, 106-104 W).
Anywhere else raises ValueError; nothing is extrapolated. The model stops 18 km above the site;
above that (default top 30 km MSL, as earthgram) a standard-atmosphere extension answers, flagged.

Units: SI. Altitude in m above MSL, temp in K, p in Pa, rho in kg/m^3, winds in m/s
(u toward east, v toward north), rh in %, dir_from in deg clockwise from north (the
direction the wind blows from).
"""
import functools
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from tempest_weather import _core, modes
from tempest_weather import api as tw

from . import nearterm

STATE = ["temp", "p", "rho", "u", "v"]
TOP_AGL_M = float(_core.HEIGHTS[-1])  # 18 km: the model's top
DEFAULT_TOP_M = 30_000.0              # as earthgram; above TOP_AGL_M the standard-atmosphere extension answers (flagged)
MAX_TOP_M = 86_000.0                  # end of the 1976 standard atmosphere table below
LOG_INTERP = ("p", "rho")             # interpolated in log space between model heights
EXTENSIONS = ("std76", "balloon", "msis")   # above the model top: standard atmosphere (default) / balloon-trained, 19-34 km (opt-in)
                                          # / 0ov: std76 to 70 km then NRLMSIS 2.1 (C1 fairing 70-85 km), top up to 1000 km (opt-in)
MSIS_TOP_M = 1_000_000.0
STRAT_BUNDLE = "models/global/strat_v1"
MODES = ("auto", "past", "forecast", "ensemble", "recent", "week", "medium", "ai")
# 1976 standard atmosphere: base height (m), base temperature (K), lapse (K/m)
STD76 = [(0, 288.15, -6.5e-3), (11_000, 216.65, 0.0), (20_000, 216.65, 1.0e-3), (32_000, 228.65, 2.8e-3),
         (47_000, 270.65, 0.0), (51_000, 270.65, -2.8e-3), (71_000, 214.65, -2.0e-3)]


def std_temperature(z_m):
    z = np.asarray(z_m, np.float64)
    out = np.empty_like(z)
    for h, t, lapse in STD76:
        m = (z >= h) if h else np.ones(z.shape, bool)   # audit S3-009: below 0 m extend the first layer (was uninitialised memory)
        out[m] = t + lapse * (z[m] - h)
    return out


class TempestNotFound(RuntimeError):
    pass


def check_install() -> Path:
    """Raise TempestNotFound with a clear reason if no Tempest asset set is present."""
    root = Path(tw.HERE)
    if not tw.regions():
        raise TempestNotFound(f"no Tempest-ARKNET asset sets (assets*/manifest.json) in {root}; "
                              "copy them in or rebuild with python -m tempest.export_tool")
    return root


def is_installed() -> bool:
    try:
        check_install()
        return True
    except TempestNotFound:
        return False


@dataclass(frozen=True)
class LaunchSite:
    name: str
    lat: float      # geodetic deg N
    lon: float      # deg E (west negative)
    elev_m: float   # ground height above MSL


def set_speed_of_sound(mode: str = "fixed") -> None:
    """Speed-of-sound model for every later call: "fixed" (gamma 1.4, the default and past behaviour) or "variable" (REBUILD
    T13: moist cp/cv(T), matching Earth-GRAM 2026's variable gamma; differs from fixed by <= 0.2 %). Applies process-wide."""
    if mode not in ("fixed", "variable"):
        raise ValueError(f"mode must be 'fixed' or 'variable', not {mode!r}")
    _core.SOS_VARIABLE = mode == "variable"


def _utc(when, tz: str | None) -> pd.Timestamp:
    t = pd.Timestamp(when)
    if t.tzinfo is None:
        if tz is None:
            raise ValueError("give a timezone-aware time or tz= (e.g. tz='America/Chicago' or 'UTC')")
        t = t.tz_localize(tz)
    return t.tz_convert("UTC")


def wind_dir_from(u, v):
    """Meteorological direction the wind blows FROM, deg clockwise from north."""
    return np.mod(np.degrees(np.arctan2(-u, -v)), 360.0)


def _altitudes(site: LaunchSite, top_m: float | None, step_m: float, max_top_m: float = MAX_TOP_M) -> np.ndarray:
    top = DEFAULT_TOP_M if top_m is None else top_m
    if top <= site.elev_m:
        raise ValueError("top_m must be above the site elevation")
    if top > max_top_m:
        raise ValueError(f"top_m {top:.0f} m is above {max_top_m:.0f} m, the end of the "
                         + ("standard-atmosphere extension (extension='msis' reaches 1000 km)" if max_top_m == MAX_TOP_M else "MSIS splice"))
    if step_m <= 0:
        raise ValueError("step_m must be positive")
    nmax = int(np.floor((top - site.elev_m) / step_m + 1e-9)) + 1
    return site.elev_m + step_m * np.arange(nmax)


def _columns(atm: dict, elev_m: float, alt_m: np.ndarray, strat: dict | None = None) -> dict[str, np.ndarray]:
    """Tempest samples -> {column: (n runs, n altitudes)} on `alt_m` (m MSL).

    The ground (0 m above the site) takes the 2 m temperature/humidity and the surface
    pressure; the wind and w below the lowest model height (10 m) are held at their 10 m value.
    strat: the balloon-trained extension's draws above the model top (_balloon_extension), None = the standard one.
    """
    t2m, sp, rh2m = (np.asarray(atm[k], np.float64) for k in ("t2m", "sp", "rh2m"))
    q0 = _core.mixing_q(t2m, rh2m, sp)
    tv0 = t2m * (1 + (_core.RV / _core.RD - 1) * q0)
    n = len(t2m)
    w = atm.get("w")
    ground = {"temp": t2m, "p": sp, "rho": sp / (_core.RD * tv0), "rh": rh2m,
              "sos": np.sqrt((_core.gamma_moist(t2m, q0) if _core.SOS_VARIABLE else _core.GAMMA) * _core.RD * tv0),   # audit S3-008
              "u": atm["u"][:, 0], "v": atm["v"][:, 0], "w": np.full(n, np.nan) if w is None else w[:, 0]}
    above = {"temp": atm["T"], "p": atm["p"], "rho": atm["rho"], "rh": atm["RH"], "sos": atm["a"],
             "u": atm["u"], "v": atm["v"], "w": np.full((n, _core.NH), np.nan) if w is None else w}
    z = np.concatenate([[0.0], _core.HEIGHTS.astype(np.float64)])
    zq = alt_m - elev_m
    out = {}
    for c in ground:
        col = np.column_stack([ground[c], np.asarray(above[c], np.float64)])
        if c in LOG_INTERP:
            col = np.log(col)
        col = np.stack([np.interp(zq, z, row) for row in col])
        out[c] = np.exp(col) if c in LOG_INTERP else col
    hi = zq > TOP_AGL_M
    if hi.any():
        _extend_top(out, atm, elev_m, alt_m[hi], hi, strat)
    return out


def _extend_top(out, atm, elev_m, alt_hi, hi, strat=None):
    """Above the model top (18 km above ground): each run's top temperature follows the 1976 standard atmosphere's
    shape (its offset kept), pressure by hydrostatic integration of that dry column, density and sound speed from it;
    wind, w and rh stay at their top value (np.interp holds the end). Not model output: flagged wherever it is used.
    strat ({"u", "v", "T": (n, k)} at elev_m + strat["ext_m"]): each run's u, v, T follow its own balloon-trained draw,
    linear between those heights, then the standard shape (temperature) and held wind above the last one."""
    z_top = elev_m + TOP_AGL_M
    t_top, p_top = np.asarray(atm["T"], np.float64)[:, -1:], np.asarray(atm["p"], np.float64)[:, -1:]
    zs = np.concatenate([[z_top], alt_hi])
    if strat is None:
        temp = t_top + (std_temperature(zs) - std_temperature(z_top))[None, :]
    else:
        zk = elev_m + np.concatenate([[TOP_AGL_M], strat["ext_m"]])
        knot = {c: np.column_stack([np.asarray(atm[c], np.float64)[:, -1], strat[c]]) for c in ("T", "u", "v")}
        shape = np.where(zs > zk[-1], std_temperature(zs) - std_temperature(zk[-1]), 0.0)
        temp = np.stack([np.interp(zs, zk, r) for r in knot["T"]]) + shape[None, :]
        for c in ("u", "v"):
            out[c][:, hi] = np.stack([np.interp(alt_hi, zk, r) for r in knot[c]])
    g = _core.G0 * (_core.R_EARTH / (_core.R_EARTH + 0.5 * (zs[1:] + zs[:-1]))) ** 2
    p = p_top * np.exp(-np.cumsum(g * np.diff(zs) / (_core.RD * 0.5 * (temp[:, 1:] + temp[:, :-1])), axis=1))
    temp = temp[:, 1:]
    out["temp"][:, hi], out["p"][:, hi] = temp, p
    out["rho"][:, hi] = p / (_core.RD * temp)
    out["sos"][:, hi] = np.sqrt((_core.gamma_moist(temp, 0.0) if _core.SOS_VARIABLE else _core.GAMMA) * _core.RD * temp)   # dry above the model top


def _mean_table(alt_m: np.ndarray, cols: dict[str, np.ndarray]) -> pd.DataFrame:
    """Per-altitude mean and standard deviation over the runs, laid out like earthgram's Profile.mean."""
    speed = np.hypot(cols["u"], cols["v"])
    m = {"alt_m": alt_m}
    for c in (*STATE, "rh"):
        m[c] = cols[c].mean(0)
    for c in (*STATE, "rh"):
        m[f"{c}_sd"] = cols[c].std(0, ddof=1) if len(speed) > 1 else np.zeros(len(alt_m))
    m["speed"] = speed.mean(0)  # mean scalar speed, as GRAM's SpdAvg
    m["speed_sd"] = speed.std(0, ddof=1) if len(speed) > 1 else np.zeros(len(alt_m))
    m["sos"] = cols["sos"].mean(0)
    m["dir_from"] = wind_dir_from(m["u"], m["v"])
    m["w"], m["w_sd"] = _w_stats(cols["w"])
    return pd.DataFrame(m)


def _w_stats(w):
    """Mean and sd of the vertical wind per altitude; NaN where the source has no w (the ensemble)."""
    if not np.isfinite(w).any():
        return np.full(w.shape[1], np.nan), np.full(w.shape[1], np.nan)
    return w.mean(0), (w.std(0, ddof=1) if len(w) > 1 else np.zeros(w.shape[1]))


def _runs_table(alt_m: np.ndarray, cols: dict[str, np.ndarray]) -> pd.DataFrame:
    n, k = cols["u"].shape
    r = {"run": np.repeat(np.arange(n), k), "alt_m": np.tile(alt_m, n)}
    for c in STATE:
        r[c] = cols[c].ravel()
    r["speed"] = np.hypot(r["u"], r["v"])
    r["dir_from"] = wind_dir_from(r["u"], r["v"])
    r["w"] = cols["w"].ravel()
    r["w_sd"] = np.tile(_w_stats(cols["w"])[1], n)   # per-altitude sd over the runs, like earthgram's w_sd column
    for c in ("sos", "rh"):
        r[c] = cols[c].ravel()
    return pd.DataFrame(r)


def _atmospheres(site: LaunchSite, t: pd.Timestamp, n, seed, mode, obs, kw):
    """Pick the source for this lead time and draw n atmospheres. -> (atm, info).

    auto: Tempest's corrected IFS forecast (mode F) where it is trained (0.75-7.5 days ahead, solar 02-20 h);
    the live ensemble from 3 days back to 15 days ahead otherwise (today, the last days, the second week) and
    whenever mode F does not answer; ERA5 for older dates (with a store), the climate generator beyond.
    obs ("auto" / True / False): move the ground wind and temperature toward the latest nearby METAR;
    "auto" = when the launch time is in the ensemble's past or at most 6 h ahead of now.
    R9 (2026-12-01, global gate passed): outside every regional asset area, auto first tries the global corrected
    forecast (FORECAST_BUNDLE = models/global/modeF_v2_full since the 0ot flip 2026-12-15 (modeF_v2_rep at 0or, modeF_v2 at the 2026-12-12 freeze), leads 0-10 days), the raw ensemble the flagged fallback. kw global_forecast=
    None (default: on only if that bundle's gate status is "pass") / True / False. Inside the regional areas: unchanged.
    """
    gfc = kw.pop("global_forecast", None)
    if mode not in (None, *MODES):
        raise ValueError(f"mode must be one of {MODES}")
    mode = None if mode == "auto" else mode
    now = pd.Timestamp(kw["now"]) if kw.get("now") is not None else pd.Timestamp.now("UTC")
    now = now.tz_localize("UTC") if now.tzinfo is None else now.tz_convert("UTC")
    lead = modes.lead_days(t.to_pydatetime(), now.to_pydatetime())
    in_ens = -nearterm.PAST_DAYS <= lead <= nearterm.FORECAST_DAYS - 1
    in_f = tw.FORECAST_LEAD[0] <= lead <= tw.FORECAST_LEAD[1]
    ens = lambda: nearterm.ensemble_set(site.lat, site.lon, site.elev_m, t.to_pydatetime(), n, seed, now=now.to_pydatetime())  # noqa: E731
    atm, info, notes = None, None, []
    if mode == "ensemble":
        atm, info = ens()
    elif mode is None and gfc is not False and GLOBAL_LEAD_D[0] <= lead <= GLOBAL_LEAD_D[1]             and tw.region_assets(site.lat, site.lon) is None:
        try:
            atm, info = _global_forecast_set(site, t, n, seed, now, gfc)
        except _GLOBAL_ERRORS as e:
            notes.append(f"global-forecast-unavailable:{type(e).__name__}:{e}")
            if in_ens:
                try:
                    atm, info = ens()
                except (LookupError, RuntimeError) as e2:
                    notes.append(f"ensemble-unavailable:{e2}")
    elif mode is None and in_ens and not in_f:
        try:
            atm, info = ens()
        except (LookupError, RuntimeError) as e:
            notes.append(f"ensemble-unavailable:{e}")
    if atm is None:
        try:
            atm, info = tw.atmosphere_set(site.lat, site.lon, t.to_pydatetime(), n=n, seed=seed, elevation=site.elev_m, mode=mode, **kw)
        except ValueError:
            if mode is not None or tw.region_assets(site.lat, site.lon) is not None or GLOBAL_LEAD_D[0] <= lead <= GLOBAL_LEAD_D[1]:
                raise                                       # inside the forecast range a climatology is never a silent stand-in
            atm, info = _global_climate_set(site, t, n, seed)       # outside every regional area, no forecast: as earthgram, a climatology
            info = dict(info, quality=info["quality"] + notes)
            notes = []
        if mode is None and in_ens and not notes and info["mode"] == "ai" and "fallback-mode" in info["quality"]:
            try:                                                  # mode F did not answer (solar hour, fetch): the ensemble is still a forecast
                e_atm, e_info = ens()
                atm, info = e_atm, dict(e_info, quality=e_info["quality"] + [q for q in info["quality"] if q.startswith("forecast-")])
            except (LookupError, RuntimeError) as e:
                notes.append(f"ensemble-unavailable:{e}")
    if notes:
        info = dict(info, quality=list(info["quality"]) + notes)
    if obs is True or (obs == "auto" and -nearterm.PAST_DAYS <= lead <= nearterm.OBS_MAX_AGE_H / 24):
        atm, info = nearterm.apply_latest_metar(atm, info, site.lat, site.lon, site.elev_m, t.to_pydatetime(), now=now.to_pydatetime())
    return atm, info


GLOBAL_LEAD_D = (-0.5, 10.5)      # cheap pre-check before a fetch; the bundle's served_lead_h decides
_GLOBAL_ERRORS = (LookupError, RuntimeError, ValueError, OSError, SystemExit)


def _global_forecast_set(site: LaunchSite, t: pd.Timestamp, n, seed, now, gfc):
    """R9: the global corrected forecast as an atmosphere set -> (atm, info) as atmosphere_set. Profiles come above the
    grid ground; _core.site_shift moves them to the site elevation (as the regional path). gfc None: gate "pass" only."""
    gf = _global_forecast(FORECAST_BUNDLE)
    if gfc is None and gf.status != "pass":
        raise LookupError(f"gate status {gf.status}: on only with global_forecast=True")
    x, info = gf.sample(site.lat, site.lon, t.to_pydatetime(), n=n, seed=seed, now=now.to_pydatetime())
    x = np.asarray(x, np.float64)
    dz = site.elev_m - float(info["ground_m"])
    _core.site_shift(x, dz)
    nh = _core.NH
    atm = dict(u=x[:, :nh], v=x[:, nh:2 * nh], T=x[:, 2 * nh:3 * nh], RH=x[:, 3 * nh:4 * nh],
               t2m=x[:, 4 * nh], sp=x[:, 4 * nh + 1], rh2m=x[:, 4 * nh + 2])
    th = _core.thermo_column(_core.HEIGHTS, atm["T"], atm["RH"], atm["sp"], t_sfc=atm["t2m"], rh_sfc=atm["rh2m"], z_sfc=site.elev_m)
    atm.update(p=th["p"], rho=th["rho"], a=th["a"], w=None, gust_mu=None, gust_beta=None)
    info = dict(info, quality=list(info["quality"]) + ["global-corrector-outside-regional-area", f"site-shift-dz:{dz:.0f}m"])
    return atm, info


GLOBAL_BUNDLE = "models/global/bundle_v3"


def _global_climate_set(site: LaunchSite, t: pd.Timestamp, n, seed, bundle: str = GLOBAL_BUNDLE):
    """Auto mode, outside every regional area and past the forecast range: the global climate generator (G5 bundle) at the
    site elevation, as an atmosphere set -> (atm, info) as atmosphere_set. Its G4 unseen-place gate failed (flagged)."""
    try:
        ga = _global_runtime(bundle)
    except (OSError, FileNotFoundError, SystemExit) as e:
        raise ValueError(f"outside the regional areas and the global climate bundle {bundle} is unavailable: {e}") from e
    x, info = ga.sample(site.lat, site.lon, t.tz_convert("UTC").tz_localize(None), n, seed, elevation=site.elev_m)
    x = np.asarray(x, np.float64)
    nh = _core.NH
    atm = dict(u=x[:, :nh], v=x[:, nh:2 * nh], T=x[:, 2 * nh:3 * nh], RH=x[:, 3 * nh:4 * nh],
               t2m=x[:, 4 * nh], sp=x[:, 4 * nh + 1], rh2m=x[:, 4 * nh + 2])
    th = _core.thermo_column(_core.HEIGHTS, atm["T"], atm["RH"], atm["sp"], t_sfc=atm["t2m"], rh_sfc=atm["rh2m"], z_sfc=site.elev_m)
    atm.update(p=th["p"], rho=th["rho"], a=th["a"], w=None, gust_mu=None, gust_beta=None)
    q = ["global-climate-outside-regional-area", f"aoa:{info.get('aoa')}", "global-g4-unseen-place-gate:fail"]
    if info.get("site_shift_note"):
        q.append(info["site_shift_note"])
    return atm, dict(info, mode="climate", source=f"global climate generator ({Path(bundle).name})", quality=q)


def _sample(site: LaunchSite, when, tz, n, seed, top_m, step_m, kw):
    if n < 1:
        raise ValueError("n must be >= 1")
    kw = dict(kw)
    extension = kw.pop("extension", "std76")
    space_weather = kw.pop("space_weather", None)   # 0ov: extension="msis" only: "min" / "mean" (default) / "max" / (f107, f107a, ap)
    if space_weather is not None and extension != "msis":
        raise ValueError("space_weather= works with extension='msis' only")
    alt_m = _altitudes(site, top_m, step_m, MSIS_TOP_M if extension == "msis" else MAX_TOP_M)
    t = _utc(when, tz)
    check_install()
    subgrid = kw.pop("subgrid", False)   # GX21 opt-in: fine-scale u, v between the model heights (tempest_arknet/subgrid.py)
    subgrid_t = kw.pop("subgrid_t", None)   # 0m9: shear-sheet T' below 10 km (tempest_arknet/subgrid.py add_t); needs subgrid="raw"; None = on with realism="flight" (0o8 flip, 0mk PASS), else off
    realism = kw.pop("realism", "tables")   # FR-7 / R13-S1: "tables" = past output; "flight" = the FR-6 ledger stack (subgrid="raw")
    if realism not in ("tables", "flight"):
        raise ValueError('realism must be "tables" or "flight"')
    if subgrid_t is None:
        subgrid_t = realism == "flight"
    if realism == "flight":
        if subgrid not in (False, "raw"):
            raise ValueError('realism="flight" sets subgrid="raw"; do not combine it with subgrid=True')
        subgrid = "raw"
    if subgrid_t and subgrid != "raw":
        raise ValueError('subgrid_t=True needs subgrid="raw" (or realism="flight"): T\' is fitted on the raw-sonde wind')
    subgrid_amp = kw.pop("subgrid_amp", None)   # FR-4 (0oe): "cond" = sub-grid amplitude from each draw's own resolved state
    if subgrid_amp is None:   # 0of: on by default with realism="flight" (FR-4 ship judge PASS s0+s1, tropo window 1.056 vs 0.894)
        subgrid_amp = "cond" if subgrid == "raw" and realism == "flight" else "stationary"
    if subgrid_amp not in ("stationary", "cond"):
        raise ValueError('subgrid_amp must be "stationary" or "cond"')
    if subgrid_amp == "cond" and subgrid != "raw":
        raise ValueError('subgrid_amp="cond" needs subgrid="raw" (or realism="flight"): it is fitted on the raw-sonde residual')
    height_frame = kw.pop("height_frame", "g0")   # GX24d opt-in: "wgs84" moves model levels to true (lat-aware) heights
    if height_frame not in ("g0", "wgs84"):
        raise ValueError(f"height_frame must be 'g0' or 'wgs84', not {height_frame!r}")
    if extension not in EXTENSIONS:
        raise ValueError(f"extension must be one of {EXTENSIONS}")
    atm, info = _atmospheres(site, t, n, seed, kw.pop("mode", None), kw.pop("obs", "auto"), kw)
    from . import MODEL_VERSION                                          # audit S3-13: provenance in Profile.info
    info = dict(info, model_version=MODEL_VERSION)
    if height_frame == "wgs84":
        atm, info = _to_wgs84(atm, site), dict(info, quality=list(info["quality"]) + ["height-frame-wgs84-gx24d"])
    z_top = site.elev_m + TOP_AGL_M
    strat = None
    if alt_m[-1] > z_top + 1e-6:
        flags = [f"above-{z_top:.0f}m-msl-standard-atmosphere-extension-not-model-output"]
        if extension == "balloon":
            strat, flags = _balloon_extension(site, t, atm, seed)
            z_ext = site.elev_m + strat["ext_m"][-1]
            if alt_m[-1] > z_ext + 1e-6:
                flags.append(f"above-{z_ext:.0f}m-msl-standard-atmosphere-extension-not-model-output")
        info = dict(info, model_top_m=z_top, quality=list(info["quality"]) + flags)
    if extension == "msis":
        cols, info = _msis_columns(atm, site, t, alt_m, space_weather, info)
    else:
        cols = _columns(atm, site.elev_m, alt_m, strat)
    if subgrid:
        from . import subgrid as sg
        kind = "raw" if subgrid == "raw" else "gx21"   # FR-6 opt-in: subgrid="raw" (raw-sonde refit; pair with Dryden high-passed at 20 m)
        state = dict(u=atm["u"], v=atm["v"], T=atm["T"], lat=site.lat, month=t.month) if subgrid_amp == "cond" else None
        cols = sg.add(cols, alt_m - site.elev_m, seed, kind, state)
        info = dict(info, quality=list(info["quality"]) + [sg.FLAG[kind]] + (["realism-flight-pair-with-dryden-highpass-20m"] if kind == "raw" else [])
                    + (["subgrid-amp-fr4-state-conditional"] if state is not None else []))
        if subgrid_t:
            cols = sg.add_t(cols, alt_m - site.elev_m, seed)
            info = dict(info, quality=list(info["quality"]) + ["subgrid-temp-0m9-shear-sheet-below-10km-statistical-not-model-output"])
    return t, alt_m, cols, info


def _msis_columns(atm, site, t, alt_m, space_weather, info):
    """0ov: the std76 columns up to the MSIS fairing top (85 km), wind / w / rh held above it, then temp, p, rho and sos
    spliced into NRLMSIS 2.1 (tempest/output/upper_msis.py). Heights at or below 70 km are identical to extension="std76"."""
    from tempest.output import upper_msis as um
    lo = alt_m <= um.Z1_M
    part = _columns(atm, site.elev_m, alt_m[lo])
    nlo = int(lo.sum())
    cols = {c: np.concatenate([x, np.repeat(x[:, -1:], len(alt_m) - nlo, axis=1)], axis=1) for c, x in part.items()}
    cols = um.splice(cols, alt_m, site.lat, site.lon, np.datetime64(t.tz_convert(None).to_datetime64(), "s"), space_weather)
    if alt_m[-1] > um.Z0_M:
        f, fa, ap = um.indices(space_weather)
        info = dict(info, quality=list(info["quality"]) + [um.FLAG, f"msis-indices-f107-{f:g}-f107a-{fa:g}-ap-{ap:g}",
                                                            "winds-held-above-model-top"])
    return cols, info


def _to_wgs84(atm: dict, site: LaunchSite) -> dict:
    """GX24d: model levels (built with one spherical g0, so up to ~27 m off at 10 km by latitude) -> the same heights above
    ground in the WGS84 (lat-aware gravity) frame. p and rho in log space as _columns; site.elev_m stands in for the g0-frame
    ground height (frame difference at <= 5 km elevation is centimetres)."""
    from tempest.profiles.to_heights import wgs84_regrid
    out = dict(atm)
    for k, x in atm.items():
        if isinstance(x, np.ndarray) and x.ndim == 2 and x.shape[1] == _core.NH:
            lx = np.log(x) if k in ("p", "rho") else x
            r = wgs84_regrid(lx, np.full(len(x), site.lat), np.full(len(x), site.elev_m), _core.HEIGHTS).astype(np.float64)
            out[k] = np.exp(r) if k in ("p", "rho") else r
    return out


@functools.lru_cache(maxsize=1)
def _strat_ext(bundle: str):
    from tempest.output.strat_ext import StratExt
    return StratExt(bundle)


@functools.lru_cache(maxsize=1)
def _qbo_table(root: str = "data/raw/indices"):
    from tempest.ingest import indices
    tab = indices.load(root).dropna(subset=["oni", "qbo30", "qbo50", "wwv"])
    return tab[tab.index < "2026-01-01"]       # the record the extension was scored with; later months are forecast


def _balloon_extension(site: LaunchSite, t: pd.Timestamp, atm: dict, seed: int, bundle: str = STRAT_BUNDLE):
    """Each run's u, v, T at 19-34 km above the site from its own 16-18 km (tempest.output.strat_ext) -> (strat, flags).
    QBO: the monthly record when known, else ridge forecast draws (as the global runtime's drivers)."""
    from tempest.ingest import index_forecast
    from tempest.output.strat_ext import EXT_M, TOP_M
    ext = _strat_ext(bundle)
    i = [int(np.flatnonzero(_core.HEIGHTS == h)[0]) for h in TOP_M]
    top = {c: np.asarray(atm[c], np.float64)[:, i] for c in ("u", "v", "T")}
    n, tab = len(top["T"]), _qbo_table()
    month, last = t.tz_convert(None).to_period("M").to_timestamp(), tab.index[-1]
    if month <= last:
        q, src = np.tile(tab.loc[month, ["qbo30", "qbo50"]].to_numpy(float), (n, 1)), "observed"
    else:
        h = int(min(60, (month.year - last.year) * 12 + month.month - last.month))
        q, src = index_forecast.draw(tab, last, h, n, np.random.default_rng([seed, 1]))[:, 1:3], f"ridge-forecast-{h}mo"
    s = ext.sample(site.lat, site.lon, t.tz_convert(None).to_datetime64(), site.elev_m, top, q, seed=seed)
    z_ext = site.elev_m + EXT_M[-1]
    flags = [f"above-{site.elev_m + TOP_AGL_M:.0f}m-msl-balloon-trained-extension-to-{z_ext:.0f}m-not-model-output",
             f"strat-extension-gate:{ext.gates.get('status', 'unknown')}", f"strat-extension-qbo:{src}"]
    return dict(s, ext_m=EXT_M), flags


@dataclass
class Profile:
    """Mean atmosphere and its standard deviations above a site at one time.

    `mean` has one row per altitude: the mean state, its standard deviations, the mean
    wind SPEED (`speed`, the average scalar speed, so larger than the length of the mean
    wind vector) and the mean wind's direction (`dir_from`). `info` is Tempest's answer
    metadata: mode (past / forecast / ai), source, quality flags.
    """
    site: LaunchSite
    time_utc: pd.Timestamp
    mean: pd.DataFrame = field(repr=False)
    info: dict = field(default_factory=dict, repr=False)

    def sigma(self, k: float) -> pd.DataFrame:
        """mean + k*sd for each quantity (temp, p, rho, u, v, speed), each shifted independently.

        This is a quick bounding case, not a physically consistent atmosphere; use
        monte_carlo() for dispersion.
        """
        m = self.mean
        out = m[["alt_m"]].copy()
        for c in (*STATE, "speed"):
            out[c] = m[c] + k * m[f"{c}_sd"]
        out["speed"] = out["speed"].clip(lower=0.0)
        out["dir_from"] = m["dir_from"]
        return out

    def at(self, alt_m: float) -> pd.Series:
        """Mean profile interpolated to one altitude (m above MSL): linear, p and rho in log space (as realisation); dir_from from the interpolated u, v."""
        m = self.mean
        if not m["alt_m"].min() <= alt_m <= m["alt_m"].max():
            raise ValueError(f"{alt_m} m is outside the profile")
        out = {c: (np.exp(np.interp(alt_m, m["alt_m"], np.log(m[c]))) if c in LOG_INTERP else np.interp(alt_m, m["alt_m"], m[c]))   # audit S1-17
               for c in m.columns if c != "dir_from"}
        out["dir_from"] = float(wind_dir_from(out["u"], out["v"]))
        return pd.Series(out)


@dataclass
class MonteCarlo(Profile):
    """`n` whole Tempest atmospheres (coherent with height) plus the mean they scatter around.

    `runs` has one row per run per altitude, ordered run by run.
    """
    runs: pd.DataFrame = field(default=None, repr=False)

    @property
    def n(self) -> int:
        return len(self.runs) // len(self.mean)

    def values(self, col: str) -> np.ndarray:
        """`col` of every run as an (n runs, n altitudes) array."""
        return self.runs[col].to_numpy().reshape(self.n, len(self.mean))

    def percentiles(self, q=(5, 50, 95), cols=(*STATE, "speed")) -> pd.DataFrame:
        """One row per altitude; columns like temp_p5, temp_p50, temp_p95, speed_p95."""
        out = {"alt_m": self.mean["alt_m"].to_numpy()}
        for c in cols:
            for p, row in zip(q, np.percentile(self.values(c), q, axis=0)):
                out[f"{c}_p{p:g}"] = row
        return pd.DataFrame(out)

    def run_profile(self, i: int) -> pd.DataFrame:
        if not 0 <= i < self.n:
            raise IndexError(f"run {i} of {self.n}")
        nlev = len(self.mean)
        return self.runs.iloc[i * nlev:(i + 1) * nlev].drop(columns="run").reset_index(drop=True)


def profile(site: LaunchSite, when, tz: str | None = None, *, top_m: float | None = None,
            step_m: float = 250, n: int = 1024, seed: int = 1234, **tempest) -> Profile:
    """Mean and standard deviation profile above `site` at `when` (local time with tz=, or aware).

    Statistics of `n` atmospheres. `top_m` defaults to 30 km MSL (as earthgram); above 18 km over the site the
    values come from the standard-atmosphere extension (flagged in info["quality"]). extension="balloon" (opt-in)
    uses the balloon-trained 19-34 km extension instead; its release gate failed (docs/results/GLOBAL_STRAT_EXT.md).
    subgrid=True (opt-in) adds statistical fine-scale u, v between the model heights (GX21; tempest_arknet/subgrid.py); subgrid="raw" the raw-sonde refit (FR-6).
    subgrid_t=True (needs subgrid="raw") adds shear-sheet sub-grid T' below 10 km (0m9); rho, sos follow at fixed p. On by default with realism="flight" (subgrid_t=False turns it off).
    subgrid_amp="cond" (needs subgrid="raw"; default "cond" with realism="flight", else "stationary") scales the sub-grid wind per model layer from each draw's own N2, shear, Ri, tropopause distance, latitude and season (FR-4).
    realism="flight" (opt-in, default "tables") = subgrid="raw" + subgrid_t; fly it with the engine's dryden_highpass_m=20 so turbulence is not counted twice.
    height_frame="wgs84" (opt-in) puts the model levels at true lat-aware heights (GX24d); default "g0" (past behaviour).
    mode= "auto" (default) / "ensemble" / "forecast" / "past" / "ai"; obs= "auto" / True / False (latest METAR).
    Other keywords go to tempest_weather.api.atmosphere_set (era5_store=, assets=, now=, ...).
    """
    t, alt_m, cols, info = _sample(site, when, tz, n, seed, top_m, step_m, tempest)
    return Profile(site, t, _mean_table(alt_m, cols), info)


def monte_carlo(site: LaunchSite, when, tz: str | None = None, *, n: int = 100, seed: int = 1234,
                top_m: float | None = None, step_m: float = 250, **tempest) -> MonteCarlo:
    """`n` Tempest atmospheres. Same seed -> same atmospheres."""
    t, alt_m, cols, info = _sample(site, when, tz, n, seed, top_m, step_m, tempest)
    return MonteCarlo(site, t, _mean_table(alt_m, cols), info, _runs_table(alt_m, cols))


def launch_window(site: LaunchSite, date, tz: str, hours=range(9, 18), *, top_m: float | None = None,
                  step_m: float = 250, **kw) -> pd.DataFrame:
    """Mean profiles for each local hour on `date`, stacked with a `local_time` column."""
    day = pd.Timestamp(date)
    if day.tzinfo is not None:                                          # audit AUD-082: tz_localize on an aware day raised TypeError
        day = day.tz_convert(tz).tz_localize(None)
    day = day.normalize()
    hours = list(hours)
    if not hours:
        raise ValueError("launch_window needs at least one hour")
    frames = []
    for h in hours:   # audit S1-07: DST days: a skipped hour moves forward, a repeated hour is the first (daylight) one
        local = (day + pd.Timedelta(hours=h)).tz_localize(tz, nonexistent="shift_forward", ambiguous=True)
        frames.append(profile(site, local, top_m=top_m, step_m=step_m, **kw).mean.assign(local_time=local))
    out = pd.concat(frames, ignore_index=True)
    return out[["local_time", *out.columns[:-1]]]


@functools.lru_cache(maxsize=2)
def _global_runtime(bundle: str):
    from tempest.output.global_atmosphere import GlobalAtmosphere
    return GlobalAtmosphere(bundle)          # ~20 s load: kept for later queries


@functools.lru_cache(maxsize=2)
def _global_forecast(bundle: str):
    from tempest.output.global_forecast import GlobalForecast
    return GlobalForecast(bundle)


GLOBAL_MODES = ("climate", "forecast", "auto")
FORECAST_BUNDLE = "models/global/modeF_v2_full"   # 0ot flip 2026-12-15: modeF_v2_rep + the 0if layers s150 / T10e (DEV 2023 rule pass) and GX1 (station= only); was models/global/modeF_v2_rep (0or), before that models/global/modeF_v2 (freeze 2026-12-12); all stay loadable by path


def _check_elevation(elevation):
    """-> float elevation, or ValueError (the climate runtime's ELEV_RANGE check, run before a forecast fetch)."""
    from tempest.output.global_atmosphere import ELEV_RANGE
    e = float(elevation)
    if not (np.isfinite(e) and ELEV_RANGE[0] <= e <= ELEV_RANGE[1]):
        raise ValueError(f"elevation {e} m is not a place on Earth (finite, {ELEV_RANGE[0]:g} .. {ELEV_RANGE[1]:g} m above MSL)")
    return e


def _forecast_site_shift(x, info, elevation):
    """Forecast samples above the grid ground (info ground_m) -> above the site, as the climate runtime does after its blend.
    elevation None: x and info untouched."""
    if elevation is None:
        return x, info
    from tempest.output import site_shift as ss
    from tempest.output.global_atmosphere import DZ_NOTE
    z0 = float(info["ground_m"])
    dz = elevation - z0
    if dz:                                                              # 0: no shift, the same numbers
        x = ss.apply(x.astype(np.float64), dz, ss.DEFAULT).astype(np.float32)
    info = dict(info, elevation_m=elevation, grid_elevation_m=z0, dz_m=dz, heights_above="site",
                site_shift=ss.DEFAULT if dz else None,
                quality=list(info.get("quality", [])) + (["site-shift-unscored-on-forecast"] if dz else []))
    if abs(dz) > DZ_NOTE:
        info["site_shift_note"] = f"site {dz:+.0f} m from the grid ground: beyond {DZ_NOTE:g} m the shift is an extrapolation"
    return x, info


def _forecast_station_sample(gf, lat, lon, t, n, seed, now, station):
    """gf.sample, with the station's launches as clim= when station is given (0ot); station None: the call as before."""
    if station is None:
        return gf.sample(lat, lon, t, n=n, seed=seed, now=now)
    from tempest.output.global_forecast import station_clim
    c = station_clim(str(station), t, n, seed=seed + 1)
    x, info = gf.sample(lat, lon, t, n=n, seed=seed, now=now, clim=c)
    if c is None:
        info = dict(info, quality=list(info.get("quality", [])) + [f"station-clim-unavailable:{station}"])
    return x, dict(info, station=str(station))


def global_atmosphere(lat: float, lon: float, when, tz: str | None = None, *, n: int = 199, seed: int = 0,
                      bundle: str = "models/global/bundle_v3", elevation: float | None = None, mode: str = "climate",
                      forecast_bundle: str = FORECAST_BUNDLE, now=None, chain: dict | None = None,
                      aux: dict | None = None, scale: float = 1.0, station: str | None = None) -> tuple[pd.DataFrame, dict]:
    """Global mode (G5 bundle, anywhere on Earth): n atmospheres at (lat, lon) and `when` (local time with tz=, or aware).

    Returns (samples, info): one row per atmosphere, 179 columns named as tempest.scoring.score.physical_names
    (u/v/T/RH per height above the ground, then t2m, sp, rh2m); info has the AOA distance and flag
    (inside / near / outside the training inputs), the climatology blend weight per band, the index source and
    ground_m (the 0.25 deg grid orography). elevation (m above MSL, optional): heights above that site instead of the
    grid ground, by a post-processing shift (info: elevation_m, grid_elevation_m, dz_m, heights_above, site_shift);
    None keeps today's output exactly. Not the launch-site profile above: no forecast or observations, no altitude grid.
    Run from the Tempest-ARKNET folder (reads data/raw/era5_static, data/raw/era5_global, data/raw/indices).

    mode: "climate" (default, the output above, unchanged); "forecast": the global corrected forecast (live deterministic
    ECMWF IFS from Open-Meteo + the global mode F corrector, `forecast_bundle`, leads 0-10 days; errors are raised);
    "auto": the corrected forecast when its bundle passed the fit gate, the lead is served and the fetch works, the
    climate generator otherwise (info["quality"] says why). elevation= shifts the forecast samples too (the same
    tempest.output.site_shift default, from the forecast's ground_m), flagged "site-shift-unscored-on-forecast": the shift
    was chosen and scored on the climate generator only. now= (UTC) fixes the clock for the lead time (tests).
    chain= / aux= (API1, opt-in, mode="climate" only; None = today's output): passed to the climate runtime's sample, see
    tempest.output.global_atmosphere.GlobalAtmosphere.sample (chain: a dict, {} first, for time-correlated members across
    calls at one place; aux: {"u"|"v"|"T": (heights_m, values)} that the ensemble mean is moved onto).
    scale= (GX9, opt-in, mode="climate" only; 1.0 = today's output): members -> mean + scale * (member - mean), RH clipped.
    station= (0ot, opt-in, mode="forecast"/"auto" only; None = today's output): an IGRA station id (data/igra_heights/<id>.npz)
    near (lat, lon); a gx1 forecast bundle then routes the members toward that station's 1991-2020 launches after 8 days of
    lead (tempest.output.global_forecast.station_clim / gx1_router; info["quality"] says when it was on or why not).
    """
    from tempest.scoring.score import physical_names
    if mode not in GLOBAL_MODES:
        raise ValueError(f"mode must be one of {GLOBAL_MODES}")
    t = _utc(when, tz)
    note = None
    extra = {k: v for k, v in (("chain", chain), ("aux", aux), ("scale", None if scale == 1.0 else scale)) if v is not None}   # unset: the runtime call is unchanged
    if extra and mode != "climate":
        raise ValueError(f"{'/'.join(extra)}= work with mode='climate' only")
    if station is not None and mode == "climate":
        raise ValueError("station= works with mode='forecast' or 'auto' only")
    if elevation is not None and mode != "climate":
        elevation = _check_elevation(elevation)                         # before any fetch
    if mode == "forecast":
        x, info = _forecast_station_sample(_global_forecast(str(forecast_bundle)), lat, lon, t, n, seed, now, station)
        x, info = _forecast_site_shift(x, info, elevation)
        return pd.DataFrame(x, columns=physical_names()), info
    if mode == "auto":
        try:
            gf = _global_forecast(str(forecast_bundle))
            if gf.status != "pass":
                raise LookupError(f"gate status {gf.status} (opt-in only: mode='forecast')")
            x, info = _forecast_station_sample(gf, lat, lon, t, n, seed, now, station)
            x, info = _forecast_site_shift(x, info, elevation)
            return pd.DataFrame(x, columns=physical_names()), info
        except (LookupError, RuntimeError, ValueError, OSError, SystemExit) as e:   # SystemExit: a failed-gate bundle
            note = f"forecast-unavailable:{type(e).__name__}:{e}"
    x, info = _global_runtime(str(bundle)).sample(lat, lon, t, n, seed, elevation=elevation, **extra)
    if note:
        info = dict(info, mode="climate", quality=list(info.get("quality", [])) + [note])
    return pd.DataFrame(x, columns=physical_names()), info
