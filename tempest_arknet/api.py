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
import warnings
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
EXTENSIONS = ("std76", "balloon", "msis", "balloon_msis", "balloon_msis_f1a")   # above the model top: standard atmosphere / balloon-trained, 19-34 km
                                          # / 0ov: std76 to 70 km then NRLMSIS 2.1 (C1 fairing 70-85 km), top up to 1000 km (opt-in)
                                          # / 0p5 (V3-17 E5): balloon-trained 19-34 km, then the NRLMSIS 2.1 temperature SHAPE (offset kept), then the msis splice
                                          # / 0qr opt-in: balloon_msis with T above 34 km from the F1a upper network (tempest/output/upper_f1a.py)
MSIS_EXTENSIONS = ("msis", "balloon_msis", "balloon_msis_f1a")   # extensions that end in the NRLMSIS splice (top up to MSIS_TOP_M)
MSIS_OFFSET_DECAY_M = 10_000.0          # 0q1 flip 2026-12-16 (was None = constant offset): balloon_msis knot offset e-folds above 34 km
                                        # (E12a NDACC lidar, H picked on fit 2016-21; DEV 2022-23 36-70 km T MAE -17 to -20 %)
DEFAULT_EXTENSION = "balloon_msis_f1a"    # 0qs flip 2026-12-17 (was "balloon_msis", 0p9; before that "std76"): F1a T above 34 km beats balloon_msis
                                          # end to end, DEV 2022-23 36-70 km T CRPS lidar -14 %, MLS -29 %, every 10 km band, 2 MC seeds (f1a_api_judge.py)
MSIS_TOP_M = 1_000_000.0
STRAT_BUNDLE = "models/global/strat_v1"
STRAT_LINKS = None              # s1.183 opt-in: path to strat_links.npz (upper_levels_2026-12-22/scripts_short_waves); the 19-34 km
                                # draws then take height-to-height links from a small net on each run's own inputs and spreads
                                # (tempest.output.strat_ext.links); means, spreads, seed and normals unchanged. None = bit for bit
STRAT_TAILS = None              # s1.185 opt-in: path to tails.npz (upper_levels_2026-12-22/scripts_extremes); one random factor per
                                # member scales its whole 19-34 km departure (calm and stormy members, rare winds at the right rate;
                                # tempest.output.heavy_tails, own stream [seed, 1185]). None = bit for bit
STRAT_COLUMNS = None            # s1.211 (mr.24) opt-in: path to a table of real balloon columns (tempest.output.strat_columns); the 19-34 km draw
                                # takes them by likeness to each run's own 14-18 km state. Meant to be set by set_column_recipe; None = off
STRAT_COLUMNS_LIKE = True       # with STRAT_COLUMNS: False = any column of the same latitude and season (the take-one-out check)
COLUMN_RECIPE = None            # s1.211: what set_column_recipe switched on (table path); a missing upper part is then an error, not a flag
STRAT_DETAIL = None             # s1.186 opt-in: path to detail_grad.npz (upper_levels_2026-12-22/scripts_short_waves); with subgrid on
                                # (subgrid= / realism="flight") also draws local shear and stability every 50 m at 18-34 km above
                                # ground; served heights exact (tempest.output.strat_detail, own stream [seed, 1186]). None = bit for bit
SUBGRID_PEAK = False             # V3 s1.201 opt-in (kw subgrid_peak=): FR-4 sub-grid amplitude with s .5/.4/.2 and neighbour likeness 0/.8/.8
                                # (subgrid.PEAK_S / PEAK_R): sharpest 100-200 m wind changes at 2-10 km were 1.2-1.6 x the sondes'. False = bit for bit
SUBGRID_PER_MEMBER = False       # mr.49 opt-in (kw subgrid_per_member=): sub-grid wind and T' from one fixed stream per member, the same for every n and step
FEW_MEMBERS_TOP = 18000.0         # s1.197: with monte_carlo(..., few=k) the k picked members are chosen on heights up to this many m above
                                # ground (None = whole profile); few=None (default) = bit for bit (tempest.output.few_members, stream [seed, 1197])
STEEP_LIMIT_HYDRO = False        # HYG-01 opt-in: runs that _t_steep_limit warmed get p integrated again from their new T (34 km .. splice top; p and rho
                                 # above scaled by the same factor), rho and sos from that p and T; False = p kept (bit-for-bit)
MSIS_BLEND = "log"               # B4-01 opt-in "tv_hydro": 70-85 km blends T only and integrates p from it (upper_msis.splice mode=); "log" = bit-for-bit
HYDRO_COLUMN_M = None           # mr.06 (U2 + U6) opt-in: step in m (250) of one fixed grid above the model top on which T is formed and pressure is
                                # integrated once up to 85 km (MSIS above it keeps its T and is scaled to meet that pressure); None = bit for bit
UPPER_WIND_BUNDLE = "models/global/upper_wind_v2"   # 0q7: v2 = all 619 fit MLS days (v1 0q4: 286); fit <= 2021 MLS v5 balance winds 34-80 km + TIDI 82.5-90 km
UPPER_WIND_EFOLD_M = 30_000.0   # 0q4 flip 2026-12-16 (was None = held): balloon_msis u, v above the last knot relax from the
                                # knot to that climatology, the knot offset e-folding over this many m (0 = climatology at once);
                                # E12d H picked on fit 2004-21, DEV 2022-23 36-80 km wind MAE 13.6 -> 7.1 m/s (-48 %)
UPPER_WIND_EQ = False           # 0r1 opt-in (0r1 MERRA-2 judge PASS, but 0r3 WIRA-C Maido u MAE +0.77 m/s worse -> not flipped): |lat| < 25 the layer's MLS winds (equator only filled in latitude) blend into the fit-year
UPPER_WIND_EQ_BUNDLE = "models/global/upper_wind_eq_v1"   # MERRA-2 D6 climatology + knot offset e-fold 10 km (E11 eq_e10, e11_wind_v1.log)
F1A_WINDS = True                # 0qy flip 2026-12-17 (0qx opt-in, was False): with extension="balloon_msis_f1a", u, v from 34 to 76 km from the F1a net's draws
                                # (linear from the layer at 34 km), its last offset from the layer e-folding over 10 km above
F1A_WIND_W = (0.5, 0.0)         # 0qy (DEV judge vs MLS balance winds: u half-blend CRPS -0.9 / -0.8 m/s both seeds, v F1a worse): with F1A_WINDS, (u, v) weight of the F1a wind over the layer wind (1 = F1a, 0 = layer)
F1A_WIND_U_RAMP = None          # 0r0 opt-in: with F1A_WINDS, (z0_m, z1_m, w0, w1) height-above-site ramp of the u weight (w0 at or below z0,
                                # w1 at or above z1, linear between) replacing F1A_WIND_W[0]; None = F1A_WIND_W (bit-for-bit)
UPPER_WIND_SPREAD = None        # s1.158 / s1.159 opt-in: bundle dir (scripts/global/v3_laneE_spread.py build); above the 34 km knot each
                                # run's u, v get height-correlated noise that tops the served spread up to an error-sd table by height x
                                # |lat| zone x season (fit MERRA-2 2016-21), ramped in from the knot; None = off (bit-for-bit)
UPPER_WIND_SPREAD_KEYS = ("u_const", "v")   # with UPPER_WIND_SPREAD: bundle key of the (u, v) top-up sd table; None = that wind unchanged
UPPER_WIND_WAVES = None         # s1.175 opt-in: bundle dir (scripts/global/v3_laneE_spread.py build-waves); above the 34 km knot each run's
                                # u, v get a joint gravity-wave draw (SABER T wave map 2016-21 -> wind, turning by hemisphere), ramped in over
                                # 2 km from the knot (fresh start at 36 km), after any UPPER_WIND_SPREAD top-up; None = off (bit-for-bit)
UPPER_WIND_JOINT = None         # s1.182 opt-in: path to joint_wind.npz (scripts_short_waves/joint_wind.py layout): above the 34 km knot each
                                # run's served mean wind (before any UPPER_WIND_SPREAD / UPPER_WIND_WAVES) gets one u-v profile drawn on 1 km
                                # steps 36-64 km from rocket covariances given that run's own 28-34 km wind (tempest.output.upper_wind_joint),
                                # ramped in 34-36 km, fading 64-68 km to the spread / wave result; None = off (bit-for-bit). A v3 bundle
                                # (joint_wind_v3.npz, hi 36-77 km) draws 36-77 km with no fade, the 77 km departure held above
UPPER_WIND_JOINT_FORM = "v3"    # s1.194 opt-in, with UPPER_WIND_JOINT: "v5" = the nine belt x season cells answer with their own
                                # regression and the answers are blended (upper_wind_joint.draw_v5), smooth across belts and days;
                                # "v3" = blend the covariances first (s1.182 form, default, bit-for-bit)
UPPER_WIND_TIDE_V = None        # s1.192 opt-in: path to tide_v.npz (tempest.output.upper_tide_v): above the 34 km knot the v layer part
                                # (MLS relax, before the F1a blend) gets the daily 24 h tide (MERRA-2 month means 1991-2021, month slid,
                                # 0 at the knot, faded 75-85 km) and v takes the F1a wind at UPPER_WIND_TIDE_V_W; meant with UPPER_WIND_JOINT
                                # = the refit bundle joint_wind_v4.npz (not v3's); None = off (bit-for-bit)
UPPER_WIND_TIDE_V_W = 0.25      # with UPPER_WIND_TIDE_V: F1a weight of v (replaces F1A_WIND_W[1])
MONTH_SLIDE = False             # s1.188 opt-in: the monthly tables are read as straight lines between mid-month values instead of steps
                                # (no jump at midnight on the 1st): (a) the QBO index of the 19-34 km extension (forecast months: a line
                                # between the two months' draws), (b) the MLS wind table of _upper_wind_clim (nodes keep each month's
                                # mean, tempest.output.month_slide.weights keep=True), and by iss.37 (0xac) with the same weights (c)
                                # the TIDI wind 82.5-90 km (empty cells take the month's MLS top first), (d) the tropical wind
                                # table of _upper_wind_eq, also a daily cosine between its 00 and 12 UTC halves; False = off (bit-for-bit)
MONTH_SLIDE_T = False           # 0xb0 opt-in, separate from MONTH_SLIDE: the same line for the MLS T table of _upper_T_clim. It missed its
                                # rule (density 34-80 km on "balloon_msis" +.6 %, limit +.5 %; worse in December-February); False = off
MONTH_SLIDE_F1A = False         # s1.188 (c) opt-in, separate from MONTH_SLIDE: the same keep=True line for the relax climatology inside
                                # the F1a net (input departure and relax state, upper_f1a._clim_cols); no refit; False = off (bit-for-bit)
MONTH_SLIDE_O3 = False          # s1.193 opt-in, with MONTH_SLIDE_F1A only: F1a's ozone input column (upper_f1a.o3_column, calendar month,
                                # nearest of the 00 / 12 UTC tables) read as the same keep=True line in month and a cosine between the
                                # two hours (upper_f1a.o3_column_slid); no refit; False or MONTH_SLIDE_F1A off = off (bit-for-bit)
UPPER_T_CURVE = None            # s1.177 opt-in: path to an npz (z, curve, sdk; scripts_wind_referee/curve_fit.npz layout) on the F1a output
                                # levels: with extension="balloon_msis_f1a" each run's F1a T mean gets + curve (SABER minus F1a 2016-21, 0 to
                                # 44 km, half at 46, full from 48 km: the MLS height pattern F1a learned) and, with UPPER_T_CURVE_SD, its sd x sdk;
                                # p, rho follow by hydrostatics, winds unchanged; None = off (bit-for-bit)
UPPER_T_CURVE_SD = True         # with UPPER_T_CURVE: also scale the F1a T sd by the per-level factor sdk
UPPER_T_SHAPE = None            # s1.179 opt-in: path to an npz (z_m, chol (6, 21, 21), curve, lat_edges; scripts_any_date/t_shape.npz) on
                                # the F1a output levels: with extension="balloon_msis_f1a" the F1a T mean gets + curve (as s1.177) and the
                                # noise is sd x (eps @ chol[cell].T) (SABER 2016-21 covariance per |lat| band x winter half; replaces the
                                # 6 km correlation and the s1.177 sd factor), then no layer steeper than 9.8 K/km; takes precedence over
                                # UPPER_T_CURVE; the served column 34-85 km (through the MSIS fairing) keeps the same limit;
                                # winds unchanged; None = off (bit-for-bit)
UPPER_T_SHAPE_SMOOTH = False    # s1.187 opt-in, with UPPER_T_SHAPE: smooth weights between the six belt / season matrices
                                # (tempest.output.upper_f1a.t_shape_weights: linear in |lat| between belt centres, cosine in season)
                                # instead of hard cells, so a member does not jump at 25 / 50 deg, the equator or 1 Nov / 1 May;
                                # False = bit for bit
UPPER_T_BUNDLE = "models/global/upper_T_v1"   # 0q5: fit <= 2021 Aura MLS v5 T climatology 34-80 km (month x 5 deg x 2 km)
MSIS_CLIM_BLEND_W = 0.4   # 0q5 flip 2026-12-16 (was None = MSIS shape only): balloon_msis T shape above 34 km =
                          # (1 - w) MSIS + w MLS climatology, w tapering to 0 at 80-90 km. MLS is cold vs lidar, MSIS warm vs both:
                          # w = largest within 0.5 % of the NDACC lidar fit optimum (E12f); DEV 2022-23 36-70 km T MAE vs lidar
                          # 5.06 -> 4.75 K (-6 %, bias +1.6 -> 0.0 K), 36-80 km vs MLS 5.83 -> 5.05 K (-13 %)
BLEND_TAPER_M = (80_000.0, 90_000.0)
MODES = ("auto", "past", "forecast", "ensemble", "recent", "week", "medium", "ai")
RUNTIME_CHECKS = False   # 0s3 opt-in (blueprint C17 fail-safe assertion 2 + column sanity): True -> _sample raises RuntimeError
                         # if rh leaves [0, 100], temp / p / rho are not finite and positive, temp leaves 130-350 K at <= 86 km MSL,
                         # or p does not fall with height. Default off: no extra work, output unchanged.


def runtime_check(cols, alt_m):
    """0s3: fail-safe column checks on {column: (n, k)} on alt_m (m MSL). Returns the list of problems (empty = clean)."""
    bad = []
    for c in ("temp", "p", "rho"):
        if c in cols:
            x = np.asarray(cols[c], float)
            if not np.all(np.isfinite(x)) or np.any(x <= 0):
                bad.append(f"{c}: non-finite or <= 0 in {int(np.sum(~(np.isfinite(x) & (x > 0))))} cells")
    if "rh" in cols:
        r = np.asarray(cols["rh"], float); f = np.isfinite(r)
        if np.any(f & ((r < 0.0) | (r > 100.0))):
            bad.append(f"rh: outside [0, 100] (min {np.nanmin(r):.3g}, max {np.nanmax(r):.3g})")
    if "temp" in cols:
        x = np.asarray(cols["temp"], float)[:, np.asarray(alt_m) <= 86_000.0]
        if x.size and np.any(np.isfinite(x) & ((x < 130.0) | (x > 350.0))):
            bad.append(f"temp: outside 130-350 K below 86 km (min {np.nanmin(x):.4g}, max {np.nanmax(x):.4g})")
    if "p" in cols and np.asarray(cols["p"]).shape[1] > 1:
        d = np.diff(np.asarray(cols["p"], float), axis=1)
        if np.any(np.isfinite(d) & (d >= 0)):
            bad.append("p: does not fall with height")
    return bad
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


_RECIPE_WAS = {}


def set_column_recipe(table: str | None = None, without=()) -> dict:
    """s1.211 (mr.24) opt-in: one setting for the whole 0-80 km recipe, for every later call in this process; None = back to the settings
    before. table: the npz of scripts/global/v3_s1211_column.py fit, which also names the repairs that held at unseen stations (mr.22).
    On: top_m defaults to 80 km, pressure on one 250 m grid above the model top (mr.06), real 19-34 km columns by likeness, joint wind draw in
    the v5 form with its tide (s1.182, s1.194), calm / stormy members (s1.185), member reorder with the shrink (s1.214).
    Single opt-ins that are not part of the recipe (STRAT_LINKS, UPPER_WIND_SPREAD, UPPER_WIND_WAVES, UPPER_T_CURVE, UPPER_T_SHAPE, own
    STRAT_TAILS) are off while it is on and come back with None; set one after this call to add it on purpose.
    without: parts left out, of "likeness", "s1182v5", "s1185", "s1214". A missing file stops here with an error. -> the settings now on."""
    g = globals()
    if set(without) - {"likeness", "s1182v5", "s1185", "s1214"}:
        raise ValueError(f"unknown recipe part in {sorted(without)}")
    new = {}
    if table is not None:
        from tempest.output import strat_columns
        kept = strat_columns.load(str(table))["recipe"]["kept"]
        new = dict.fromkeys(("STRAT_LINKS", "STRAT_TAILS", "UPPER_WIND_SPREAD", "UPPER_WIND_WAVES", "UPPER_T_CURVE", "UPPER_T_SHAPE"))   # not in the recipe
        new.update(COLUMN_RECIPE=str(table), STRAT_COLUMNS=str(table), STRAT_COLUMNS_LIKE="likeness" not in without, HYDRO_COLUMN_M=250.0, DEFAULT_TOP_M=80_000.0)
        if "s1182v5" not in without:
            new.update(UPPER_WIND_JOINT="data/kit/v3/s1192/joint_wind_v4.npz", UPPER_WIND_JOINT_FORM="v5", UPPER_WIND_TIDE_V="data/kit/v3/s1192/tide_v.npz")
        if "s1185" not in without and kept["s1185"]:
            new.update(STRAT_TAILS="docs/ideas/upper_levels_2026-12-22/scripts_extremes/tails.npz")
        if kept["s1214"] and "s1214" not in without:
            new.update(GLOBAL_REORDER=True, GLOBAL_REORDER_SHRINK=True)
        need = [new.get(k) for k in ("UPPER_WIND_JOINT", "UPPER_WIND_TIDE_V", "STRAT_TAILS")] + ([GLOBAL_REORDER_BANK, GLOBAL_REORDER_SNAP_BANK] if new.get("GLOBAL_REORDER") else [])
        need += [STRAT_BUNDLE, UPPER_WIND_BUNDLE, UPPER_T_BUNDLE]
        miss = [p for p in need if p is not None and not Path(p).exists()]
        if miss:
            raise FileNotFoundError(f"0-80 km recipe: {miss} missing; nothing was switched on")
    g.update(_RECIPE_WAS); _RECIPE_WAS.clear()
    _RECIPE_WAS.update({k: g[k] for k in new}); g.update(new)
    return new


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


LOW_ROWS_M = (10.0, 50.0, 100.0, 150.0, 200.0)   # s1.223 opt-in (low_rows=True): extra rows, m above the site


def _altitudes(site: LaunchSite, top_m: float | None, step_m: float, max_top_m: float = MAX_TOP_M, low_rows: bool = False) -> np.ndarray:
    top = DEFAULT_TOP_M if top_m is None else top_m
    if top <= site.elev_m:
        raise ValueError("top_m must be above the site elevation")
    if top > max_top_m:
        raise ValueError(f"top_m {top:.0f} m is above {max_top_m:.0f} m, the end of the "
                         + ("standard-atmosphere extension (extension='msis' reaches 1000 km)" if max_top_m == MAX_TOP_M else "MSIS splice"))
    if step_m <= 0:
        raise ValueError("step_m must be positive")
    nmax = int(np.floor((top - site.elev_m) / step_m + 1e-9)) + 1
    alt = site.elev_m + step_m * np.arange(nmax)
    if low_rows:                                          # s1.223: the even rows keep their exact values
        low = site.elev_m + np.array(LOW_ROWS_M)
        low = low[(low <= top + 1e-6) & (np.abs(low[:, None] - alt[None]).min(1) > 1e-6)]
        alt = np.sort(np.concatenate([alt, low]))
    return alt


def _columns(atm: dict, elev_m: float, alt_m: np.ndarray, strat: dict | None = None, shape=None,
             decay_m=None, f1a=None) -> dict[str, np.ndarray]:
    """Tempest samples -> {column: (n runs, n altitudes)} on `alt_m` (m MSL).

    The ground (0 m above the site) takes the 2 m temperature/humidity and the surface
    pressure; the wind and w below the lowest model height (10 m) are held at their 10 m value.
    strat: the balloon-trained extension's draws above the model top (_balloon_extension), None = the standard one.
    shape: temperature profile function z (m MSL) -> T (K) followed above the last strat knot (None = std_temperature).
    decay_m (with strat): the last knot's offset from the shape e-folds over decay_m above it (None = offset kept).
    f1a (with strat; 0qr, extension="balloon_msis_f1a"): dict(B, lat, lon, month, doy, hour, seed) -> T above 34 km from
    the F1a net fed by each run's own column (_f1a_temp); None = unchanged.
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
        _extend_top(out, atm, elev_m, alt_m[hi], hi, strat, shape, decay_m, f1a)
    return out


def _extend_top(out, atm, elev_m, alt_hi, hi, strat=None, shape=None, decay_m=None, f1a=None):
    """Above the model top (18 km above ground): each run's top temperature follows the 1976 standard atmosphere's
    shape (its offset kept), pressure by hydrostatic integration of that dry column, density and sound speed from it;
    wind, w and rh stay at their top value (np.interp holds the end). Not model output: flagged wherever it is used.
    strat ({"u", "v", "T": (n, k)} at elev_m + strat["ext_m"]): each run's u, v, T follow its own balloon-trained draw,
    linear between those heights, then the standard shape (temperature) and held wind above the last one.
    shape (with strat; 0p5, extension="balloon_msis"): z (m MSL) -> T (K) replacing the standard shape above the last knot."""
    z_top = elev_m + TOP_AGL_M
    t_top, p_top = np.asarray(atm["T"], np.float64)[:, -1:], np.asarray(atm["p"], np.float64)[:, -1:]
    zs = np.concatenate([[z_top], alt_hi])
    if strat is None:
        temp = t_top + (std_temperature(zs) - std_temperature(z_top))[None, :]
    else:
        zk = elev_m + np.concatenate([[TOP_AGL_M], strat["ext_m"]])
        knot = {c: np.column_stack([np.asarray(atm[c], np.float64)[:, -1], strat[c]]) for c in ("T", "u", "v")}
        f = std_temperature if shape is None else shape

        def temp_at(zz):
            sh = np.where(zz > zk[-1], f(zz) - f(np.array([zk[-1]]))[0], 0.0)
            tt = np.stack([np.interp(zz, zk, r) for r in knot["T"]]) + sh[None, :]
            if decay_m is not None:     # 0q1: the knot offset from the shape fades (e-fold decay_m) above the last knot
                off = knot["T"][:, -1] - f(np.array([zk[-1]]))[0]
                tt = tt - off[:, None] * (1.0 - np.exp(-np.maximum(zz - zk[-1], 0.0) / decay_m))[None, :]
            return tt
        temp = temp_at(zs)
        if f1a is not None:
            temp = _f1a_temp(f1a, temp_at, zs, knot, zk, z_top, p_top)
        for c in ("u", "v"):
            out[c][:, hi] = np.stack([np.interp(alt_hi, zk, r) for r in knot[c]])
    g = _core.G0 * (_core.R_EARTH / (_core.R_EARTH + 0.5 * (zs[1:] + zs[:-1]))) ** 2
    p = p_top * np.exp(-np.cumsum(g * np.diff(zs) / (_core.RD * 0.5 * (temp[:, 1:] + temp[:, :-1])), axis=1))
    temp = temp[:, 1:]
    out["temp"][:, hi], out["p"][:, hi] = temp, p
    out["rho"][:, hi] = p / (_core.RD * temp)
    out["sos"][:, hi] = np.sqrt((_core.gamma_moist(temp, 0.0) if _core.SOS_VARIABLE else _core.GAMMA) * _core.RD * temp)   # dry above the model top


def _f1a_temp(f1a, temp_at, zs, knot, zk, z_top, p_top):
    """0qr: each run's T above the F1a knot (34 km geopotential) -> the F1a net's draw, fed by that run's own column:
    T / U / V at 18-34 km geopotential from the balloon extension (temp_at for T, the u / v knots), O3 from the bundle's
    fit <= 2021 D6 climatology, ln p at 34 km by hydrostatic integration of temp_at from the model top. Linear from the knot
    to 36 km, the net's levels to 76 km, then its last offset from the base column e-folds over 10 km."""
    from tempest.output import upper_f1a as uf
    B = f1a["B"]
    zin = uf.geometric(uf.Z[uf.IN_K])
    n = len(knot["T"])
    X = np.zeros((n, 5, uf.Z.size))
    X[:, 0, uf.IN_K] = temp_at(zin)
    for i, c in ((1, "u"), (2, "v")):
        X[:, i, uf.IN_K] = np.stack([np.interp(zin, zk, r) for r in knot[c]])
    if MONTH_SLIDE_O3 and "clim_w" in f1a:                         # s1.193 opt-in (needs MONTH_SLIDE_F1A)
        X[:, 3, uf.IN_K] = uf.o3_column_slid(B, f1a["lat"], f1a["lon"], f1a["clim_w"], f1a["hour"])[None, :]
    else:
        X[:, 3, uf.IN_K] = uf.o3_column(B, f1a["lat"], f1a["lon"], f1a["month"], f1a["hour"])[None, :]
    z34 = zin[-1]
    zz = np.linspace(z_top, z34, 65)
    tz = temp_at(zz)
    g = _core.G0 * (_core.R_EARTH / (_core.R_EARTH + 0.5 * (zz[1:] + zz[:-1]))) ** 2
    X[:, 4, uf.K34] = np.log(p_top[:, 0]) - np.sum(g * np.diff(zz) / (_core.RD * 0.5 * (tz[:, 1:] + tz[:, :-1])), axis=1)
    if F1A_WINDS:                   # 0qx: same T draws, plus u, v kept for _upper_winds
        r = uf.draws_TUV(B, X, f1a["lat"], f1a["lon"], f1a["month"], f1a["doy"], f1a["hour"], f1a["seed"],
                         tcurve=f1a.get("tcurve"), tshape=f1a.get("tshape"), with_mean=UPPER_WIND_JOINT is not None,
                         clim_w=f1a.get("clim_w"), eps=f1a.get("eps"))
        zf, Tf, Uf, Vf = r[:4]
        f1a["uv"] = (float(z34), zf, Uf, Vf)
        if len(r) > 4:              # s1.182 opt-in: the F1a wind means, for the joint draw's served mean wind
            f1a["uv_mean"] = r[4:]
    else:
        zf, Tf = uf.draws_T(B, X, f1a["lat"], f1a["lon"], f1a["month"], f1a["doy"], f1a["hour"], f1a["seed"],
                            tcurve=f1a.get("tcurve"), tshape=f1a.get("tshape"), clim_w=f1a.get("clim_w"), eps=f1a.get("eps"))
    zp = np.concatenate([[z34], zf])
    base_end = temp_at(zp[-1:])[:, 0]
    prof = np.column_stack([X[:, 0, uf.K34], Tf])
    out = np.empty((n, zs.size))
    for r in range(n):
        out[r] = np.interp(zs, zp, prof[r])
    base = temp_at(zs)
    above = zs > zp[-1]
    out[:, above] = base[:, above] + (Tf[:, -1] - base_end)[:, None] * np.exp(-(zs[above] - zp[-1]) / 10_000.0)[None, :]
    below = zs <= z34
    out[:, below] = base[:, below]
    return out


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
    balloon = kw.pop("balloon", None)   # s1.200 opt-in: one earlier balloon of the same station (tempest/output/launch_day.py)
    balloon_form = kw.pop("balloon_form", "s1200")   # "s1200" (12 or 24 h old) or "dr31" (up to 72 h); only for the global climate set
    if balloon is not None and balloon_form not in ("s1200", "dr31"):
        raise ValueError('balloon_form must be "s1200" or "dr31"')
    pad_wind = kw.pop("pad_wind", None)   # mr.51 opt-in: one launch-pad wind reading {u, v, sd, time_utc[, height_m]} for pads without a wind record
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
            asked_climate = mode == "ai" and tw.region_assets(site.lat, site.lon) is None   # mr.17: "ai" = the climate generator; outside the regional areas that is the global one
            if not asked_climate and (mode is not None or tw.region_assets(site.lat, site.lon) is not None or GLOBAL_LEAD_D[0] <= lead <= GLOBAL_LEAD_D[1]):
                raise                                       # inside the forecast range a climatology is never a silent stand-in
            atm, info = (_global_climate_set(site, t, n, seed) if balloon is None and pad_wind is None
                         else _global_climate_set(site, t, n, seed, balloon=balloon, balloon_form=balloon_form, pad_wind=pad_wind))
            balloon = None
            pad_wind = None
            info = dict(info, quality=info["quality"] + notes)
            notes = []
        if mode is None and in_ens and not notes and info["mode"] == "ai" and "fallback-mode" in info["quality"]:
            try:                                                  # mode F did not answer (solar hour, fetch): the ensemble is still a forecast
                e_atm, e_info = ens()
                atm, info = e_atm, dict(e_info, quality=e_info["quality"] + [q for q in info["quality"] if q.startswith("forecast-")])
            except (LookupError, RuntimeError) as e:
                notes.append(f"ensemble-unavailable:{e}")
    if balloon is not None:
        notes.append("launch-day-balloon-update-not-applied-not-the-global-climate-set")
    if pad_wind is not None:
        notes.append("pad-wind-update-not-applied-not-the-global-climate-set")
    if notes:
        info = dict(info, quality=list(info["quality"]) + notes)
    if obs is True or (obs == "auto" and -nearterm.PAST_DAYS <= lead <= nearterm.OBS_MAX_AGE_H / 24):
        atm, info = nearterm.apply_latest_metar(atm, info, site.lat, site.lon, site.elev_m, t.to_pydatetime(), now=now.to_pydatetime())
    return atm, info


# V3-16f (row 0p7b, 2026-12-16): the global gust law, served by default outside the regional areas (forecast and climate
# sets; they had no gust law, so the flight engine drew a uniform 3-15 m/s 1-cos peak). Censored Gumbel of the total
# gust G = max(METAR gust, wind) on the model 10 m wind (ERA5 0.25 deg cell), fitted 2016-2021 at 126 world sites
# (scripts/global/v3_16d_gust_modelwind.py, B1 design: 1, ws, ws^2/10, season harmonics of the hemisphere-shifted day,
# LOCAL solar hour harmonics, no station flag), its location intercept recalibrated on FIT (+0.511 m/s,
# scripts/global/v3_16f_gust_recal.py). DEV 2022-23 vs the US law on the same wind: NLL -0.183/row (site CI
# -0.244 .. -0.134), Brier -46 %, calib -0.005 (US law +0.119); unseen half of the sites NLL -0.180 (CI < 0).
# It is the METAR-report gust convention (the regional runtime's default is the physical gust, W8d): flagged.
# V3-16i (row 0pc, 2026-12-16): M1H = M1c + latitude knots (hat weights on |lat| at GLOBAL_GUST_LAT_KNOTS, flat
# outside) on the location (last 3 theta) and log-scale (last 3 phi): spread knots by MLE on FIT 2016-2021, location
# knots then root-solved so each band's FIT calibration is 0 (scripts/global/v3_16i_gust_hybrid.py). DEV 2022-23 vs
# M1c: NLL -0.0113/row (site CI -0.0234 .. +0.0012), band calib +0.053/-0.002/-0.047 -> -0.006/-0.007/-0.000; unseen
# half band calib max 0.058 -> 0.019. The first 7 entries are M1c unchanged (GLOBAL_GUST_LATBAND = False -> M1c).
GLOBAL_GUST = dict(theta=np.array((-14.081372, 2.525325, -0.391348, 0.265953, -0.581264, -0.693938, -2.172129,
                                   -2.342445, 0.59205, 2.719779)),
                   phi=np.array((1.275686, 0.006944, -0.001607, 0.007668, 0.017373, -0.002244, 0.028399,
                                 -0.310785, -0.138271, 0.174489)))
GLOBAL_GUST_LAT_KNOTS = np.array((11.75, 34.25, 67.5))   # deg |lat|: band centres 0-23.5 / 23.5-45 / 45-90
GLOBAL_GUST_LATBAND = True         # False: M1c, the law served 0p7b..0pc (no latitude knots)
GLOBAL_GUST_WS_CAP = 20.0          # m/s; above it the gust FACTOR (mu / ws, beta / ws) is held (the ws^2 term turns over ~30 m/s)
GLOBAL_GUST_ON = True              # False: the global sets carry no gust law (behaviour before 0p7b)


def _gust_lat_w(lat):
    """(3,) hat weights of |lat| on GLOBAL_GUST_LAT_KNOTS (linear between knots, flat outside; sum 1)."""
    kn = GLOBAL_GUST_LAT_KNOTS
    a = float(np.clip(abs(float(lat)), kn[0], kn[-1]))
    j = int(np.clip(np.searchsorted(kn, a, side="right") - 1, 0, len(kn) - 2))
    f = (a - kn[j]) / (kn[j + 1] - kn[j])
    w = np.zeros(len(kn)); w[j], w[j + 1] = 1.0 - f, f
    return w


def _global_gust(lat, lon, t: pd.Timestamp, u10, v10):
    """(gust_mu, gust_beta) arrays (n,) of the global gust law for the sets' 10 m wind; None when GLOBAL_GUST_ON is off."""
    if not GLOBAL_GUST_ON:
        return None, None
    from tempest.gust import model as gm
    tu = t.tz_convert("UTC") if t.tzinfo is not None else t
    ws0 = np.hypot(np.asarray(u10, float), np.asarray(v10, float))
    ws = np.minimum(ws0, GLOBAL_GUST_WS_CAP)
    doy = float(tu.dayofyear) + (182.6 if lat < 0 else 0.0)
    doy = doy % 365.25
    hl = (tu.hour + tu.minute / 60.0 + lon / 15.0) % 24.0
    X = gm.design(ws, np.full_like(ws, doy), np.full_like(ws, hl))
    k = np.where(ws > 0, ws0 / np.maximum(ws, 1e-9), 1.0)
    if GLOBAL_GUST_LATBAND:
        X = np.hstack([X, np.tile(_gust_lat_w(lat), (len(X), 1))])
        law = GLOBAL_GUST
    else:
        nb = X.shape[1]
        law = dict(theta=GLOBAL_GUST["theta"][:nb], phi=GLOBAL_GUST["phi"][:nb])
    mu, beta = gm.params(law, X)
    return np.asarray(mu) * k, np.asarray(beta) * k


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
    gmu, gbeta = _global_gust(site.lat, site.lon, t, atm["u"][:, 0], atm["v"][:, 0])
    atm.update(p=th["p"], rho=th["rho"], a=th["a"], w=None, gust_mu=gmu, gust_beta=gbeta)
    info = dict(info, quality=list(info["quality"]) + ["global-corrector-outside-regional-area", f"site-shift-dz:{dz:.0f}m"]
                + (["global-gust-law:metar-convention"] if gmu is not None else []))
    return atm, info


GLOBAL_BUNDLE = "models/global/bundle_v3"
LAUNCH_DAY_BANK = "data/kit/v3/s1200"   # s1.200 + dr.31 (kw balloon=): m1_memory, m3_law, m5_matrix, storm_coef, observe_profile .npz
LAUNCH_DAY_NORMAL_N = 100   # s1200 form: members drawn at the balloon's hour for its normal
PAD_WIND_SHIFT = False   # mr.08 (B10) opt-in, climate generator only: wind follows the pad height as T and RH do: heights above ground
                         # below 1.5 km (unchanged there), sea-level heights from 3 km up; False = off (bit-for-bit)
PAD_WIND_M = (1500.0, 3000.0)
KEYED_RANDOM = False     # mr.11 / s1.222 opt-in: the seed of a query is derived from (seed, place, UTC minute), so dates and sites get
                         # independent members, and climate-set member i is the same for every n (GlobalAtmosphere.sample keyed=);
                         # not n-stable: subgrid=, few=, GLOBAL_REORDER (whole-set steps, flagged) and the regional sets; False = off (bit-for-bit)


def _pad_wind(x, dz):
    """mr.08 (B10): (n, >= 88) climate rows [u 44, v 44, ...] on heights above a site dz m over the grid ground -> u, v read at
    h + w(h) dz, w = 0 up to PAD_WIND_M[0], 1 from PAD_WIND_M[1]; held at the column's ends. dz None / 0: the same array."""
    if not dz:
        return x
    from tempest.output import site_shift as ss
    H, nh = ss.H, ss.NH
    w = np.clip((H - PAD_WIND_M[0]) / (PAD_WIND_M[1] - PAD_WIND_M[0]), 0, 1)
    z = np.broadcast_to(np.clip(H + w * float(dz), H[0], H[-1]), (len(x), nh))
    out = np.array(x)
    for i in (0, nh):
        out[:, i:i + nh] = np.where(w > 0, ss._read(np.asarray(x[:, i:i + nh], np.float64), z), x[:, i:i + nh])
    return out


def _run_seed(seed, lat, lon, t):
    """mr.11: the seed unchanged, or with KEYED_RANDOM a 63-bit seed derived from (seed, lat, lon to 1e-5 deg, UTC minute)."""
    if not KEYED_RANDOM:
        return seed
    if int(seed) < 0:
        raise ValueError("KEYED_RANDOM needs a seed >= 0")
    tt = pd.Timestamp(t)
    tt = tt.tz_convert("UTC").tz_localize(None) if tt.tzinfo is not None else tt
    key = [int(seed), int(round((float(lat) + 90.0) * 1e5)), int(round(((float(lon) + 180.0) % 360.0) * 1e5)) % 36_000_000,
           int((tt - pd.Timestamp("1900-01-01")) // pd.Timedelta(minutes=1))]
    return int(np.random.SeedSequence(key).generate_state(1, np.uint64)[0] >> np.uint64(1))


GLOBAL_REORDER = False   # V3 s1.189 (b) opt-in: climate-set members re-ordered 0-18 km (u, v, T) after the nearest b5 balloons; single-height values unchanged
GLOBAL_REORDER_BANK = "data/kit/v3/s1189/reorder_bank_lr4nf4k_s100.npz"   # tempest/output/global_reorder.py --fit (b5 2019-21)
GLOBAL_REORDER_SHRINK = False   # V3 s1.196 opt-in, with GLOBAL_REORDER: rc6, the templates' 6 leading height patterns shrunk to the members' spread
GLOBAL_REORDER_SNAP_BANK = "data/kit/v3/s1191/snap_bank.npz"   # local balloons for the s1.196 patterns (years <= 2021 used)
_REORDER_BANKS = {}


def _global_reorder(x, lat=None, t=None, seed=None):
    """V3 s1.189 (b): -> (x, quality flag or None). Only with GLOBAL_REORDER on. GLOBAL_REORDER_SHRINK (s1.196) needs lat, t."""
    from tempest.output import global_reorder as gr
    if GLOBAL_REORDER_BANK not in _REORDER_BANKS:
        _REORDER_BANKS[GLOBAL_REORDER_BANK] = gr.load_bank(GLOBAL_REORDER_BANK)
    shrink = None
    if GLOBAL_REORDER_SHRINK:
        if lat is None or t is None or seed is None:      # mr.17: was an unseeded draw (seed None) or a silent skip (no lat / t)
            raise ValueError("GLOBAL_REORDER_SHRINK (s1.196) needs lat, t and an integer seed")
        if GLOBAL_REORDER_SNAP_BANK not in _REORDER_BANKS:
            _REORDER_BANKS[GLOBAL_REORDER_SNAP_BANK] = gr.load_bank(GLOBAL_REORDER_SNAP_BANK)
        rng = np.random.default_rng([int(seed), 1196])
        shrink = (_REORDER_BANKS[GLOBAL_REORDER_SNAP_BANK], float(lat), float(pd.Timestamp(t).day_of_year), rng)
    y, used = gr.reorder_flat(x, _core.NH, _REORDER_BANKS[GLOBAL_REORDER_BANK], shrink=shrink)
    tag = "s1196-rc6" if shrink is not None else "s1189b"
    return y, f"global-member-reorder-{tag}-simschaake-full" if used else f"global-member-reorder-{tag}-skipped"


def _global_climate_set(site: LaunchSite, t: pd.Timestamp, n, seed, bundle: str = GLOBAL_BUNDLE, balloon=None, balloon_form="s1200", pad_wind=None):
    """Auto mode, outside every regional area and past the forecast range: the global climate generator (G5 bundle) at the
    site elevation, as an atmosphere set -> (atm, info) as atmosphere_set. Its G4 unseen-place gate failed (flagged)."""
    try:
        ga = _global_runtime(bundle)
    except (OSError, FileNotFoundError, SystemExit) as e:
        raise ValueError(f"outside the regional areas and the global climate bundle {bundle} is unavailable: {e}") from e
    x, info = ga.sample(site.lat, site.lon, t.tz_convert("UTC").tz_localize(None), n, seed, elevation=site.elev_m,
                        **({"keyed": True} if KEYED_RANDOM else {}))
    x = np.asarray(x, np.float64)
    if PAD_WIND_SHIFT:
        x = _pad_wind(x, info.get("dz_m"))
    rflag = None
    if GLOBAL_REORDER:
        x, rflag = _global_reorder(x, site.lat, t, seed) if GLOBAL_REORDER_SHRINK else _global_reorder(x)
    nh = _core.NH
    atm = dict(u=x[:, :nh], v=x[:, nh:2 * nh], T=x[:, 2 * nh:3 * nh], RH=x[:, 3 * nh:4 * nh],
               t2m=x[:, 4 * nh], sp=x[:, 4 * nh + 1], rh2m=x[:, 4 * nh + 2])
    bflag = None
    if balloon is not None:
        atm, bflag = _launch_day(atm, ga, site, t, seed, balloon, balloon_form)
    pflag = None
    if pad_wind is not None:
        atm, pflag = _apply_pad_wind(atm, t, seed, pad_wind)
    th = _core.thermo_column(_core.HEIGHTS, atm["T"], atm["RH"], atm["sp"], t_sfc=atm["t2m"], rh_sfc=atm["rh2m"], z_sfc=site.elev_m)
    gmu, gbeta = _global_gust(site.lat, site.lon, t, atm["u"][:, 0], atm["v"][:, 0])
    atm.update(p=th["p"], rho=th["rho"], a=th["a"], w=None, gust_mu=gmu, gust_beta=gbeta)
    q = ["global-climate-outside-regional-area", f"aoa:{info.get('aoa')}", "global-g4-unseen-place-gate:fail"]
    if gmu is not None:
        q.append("global-gust-law:metar-convention")
    if info.get("site_shift_note"):
        q.append(info["site_shift_note"])
    if PAD_WIND_SHIFT and info.get("dz_m"):
        q.append("pad-height-wind-shift-mr08")
    if rflag:
        q.append(rflag)
    if bflag:
        q.append(bflag)
    if pflag:
        q.append(pflag)
    return atm, dict(info, mode="climate", source=f"global climate generator ({Path(bundle).name})", quality=q)


def _launch_day(atm, ga, site, t, seed, balloon, form):
    """s1.200 + dr.31: u, v, T of the climate set updated on one earlier balloon of the same station -> (atm, flag)."""
    from tempest.output import launch_day as ld
    if not isinstance(balloon, dict):
        raise ValueError("balloon must be one sounding dict {heights_m, u, v, T, time_utc, lat, lon}")
    try:
        M = ld.load(LAUNCH_DAY_BANK)
    except (OSError, KeyError, ValueError) as e:
        return atm, f"{ld.FLAG}-unavailable:{type(e).__name__}"
    nh = _core.NH

    def normal_at(tb):
        z, zi = ga.sample(site.lat, site.lon, tb, LAUNCH_DAY_NORMAL_N, seed + 1200, elevation=site.elev_m)
        z = np.asarray(_pad_wind(z, zi.get("dz_m")) if PAD_WIND_SHIFT else z, np.float64)
        return z[:, :3 * nh].reshape(len(z), 3, nh)
    return ld.apply(atm, balloon, site.lat, site.lon, t.tz_convert("UTC").tz_localize(None), form, M, normal_at=normal_at, H=_core.HEIGHTS)


PAD_WIND_SD_RANGE = (0.3, 5.0)
PAD_WIND_MAX_SPEED = 60.0
PAD_WIND_MAX_AGE_S = 3600.0
PAD_WIND_HEIGHT_RANGE = (2.0, 200.0)
PAD_WIND_GATE_SD = 4.0
PAD_WIND_FADE_M = (3000.0, 6000.0)


def _apply_pad_wind(atm, t, seed, pad_wind):
    """mr.51 (task_072 / task_078): opt-in EnKF update of the global climate set on one launch-pad wind reading.

    Helps at pads without their own wind record (0.861x vs nearest-site climatology with the same reading).
    Where a pad has years of its own wind records, station climatology given the same reading is still better
    near the ground (1.095x at 10 m). Scores with pad_wind stay in their own table and never enter the raw table.

    Ordering with balloon=: when both balloon= and pad_wind= are supplied, balloon= runs FIRST (updating the
    0-18 km synoptic state from the 6-24 h sounding) and pad_wind= runs SECOND (refining 0-6 km using the <= 1 h
    pad anemometer reading against the balloon-updated posterior and covariance).

    pad_wind: dict {u, v, sd, time_utc[, height_m]} (height_m defaults to 10.0 m AGL).
    Returns (atm, quality_flag). When gated, returns atm bit-for-bit unchanged with "pad-wind-refused-gate".
    """
    from tempest.calibrate.engmf import enkf_update
    if not isinstance(pad_wind, dict):
        raise ValueError("pad_wind must be a dict {u, v, sd, time_utc[, height_m]}")
    for k in ("u", "v", "sd", "time_utc"):
        if k not in pad_wind:
            raise ValueError(f"pad_wind missing required key {k!r}")
    u_obs = float(pad_wind["u"])
    v_obs = float(pad_wind["v"])
    sd_obs = float(pad_wind["sd"])
    h_obs = float(pad_wind.get("height_m", 10.0))
    if not all(np.isfinite([u_obs, v_obs, sd_obs, h_obs])):
        raise ValueError("pad_wind values (u, v, sd, height_m) must be finite")
    if not (PAD_WIND_SD_RANGE[0] <= sd_obs <= PAD_WIND_SD_RANGE[1]):
        raise ValueError(f"pad_wind sd={sd_obs} m/s outside allowed range {PAD_WIND_SD_RANGE}")
    if np.hypot(u_obs, v_obs) > PAD_WIND_MAX_SPEED or abs(u_obs) > PAD_WIND_MAX_SPEED or abs(v_obs) > PAD_WIND_MAX_SPEED:
        raise ValueError(f"pad_wind speed exceeds {PAD_WIND_MAX_SPEED} m/s")
    if not (PAD_WIND_HEIGHT_RANGE[0] <= h_obs <= PAD_WIND_HEIGHT_RANGE[1]):
        raise ValueError(f"pad_wind height_m={h_obs} m outside allowed range {PAD_WIND_HEIGHT_RANGE}")
    t_obs = pd.Timestamp(pad_wind["time_utc"])
    t_obs = t_obs.tz_localize("UTC") if t_obs.tzinfo is None else t_obs.tz_convert("UTC")
    t_ref = pd.Timestamp(t)
    t_ref = t_ref.tz_localize("UTC") if t_ref.tzinfo is None else t_ref.tz_convert("UTC")
    if abs((t_ref - t_obs).total_seconds()) > PAD_WIND_MAX_AGE_S:
        raise ValueError(f"pad_wind reading is more than {int(PAD_WIND_MAX_AGE_S // 60)} min from launch time")

    H = np.asarray(_core.HEIGHTS, float)
    nh = len(H)
    u_arr = np.asarray(atm["u"], float)
    v_arr = np.asarray(atm["v"], float)
    t_arr = np.asarray(atm["T"], float)
    n = len(u_arr)

    hu = np.array([np.interp(h_obs, H, row) for row in u_arr])
    hv = np.array([np.interp(h_obs, H, row) for row in v_arr])
    for y_val, h_col in ((u_obs, hu), (v_obs, hv)):
        mu_c = float(np.nanmean(h_col))
        var_c = float(np.nanvar(h_col, ddof=1)) if n > 1 else 0.0
        if abs(y_val - mu_c) > PAD_WIND_GATE_SD * np.sqrt(var_c + sd_obs ** 2):
            return atm, "pad-wind-refused-gate"

    X = np.concatenate([u_arr, v_arr, t_arr, hu[:, None], hv[:, None]], axis=1)
    z0, z1 = PAD_WIND_FADE_M
    taper_h = np.where(H <= z0, 1.0, np.where(H >= z1, 0.0, 0.5 * (1.0 + np.cos(np.pi * (H - z0) / (z1 - z0)))))
    loc_vec = np.concatenate([taper_h, taper_h, taper_h, [1.0, 1.0]])
    loc = np.column_stack([loc_vec, loc_vec])
    rng = np.random.default_rng([0 if seed is None else int(seed), 51])
    X_new = enkf_update(X, [3 * nh, 3 * nh + 1], [u_obs, v_obs], [sd_obs, sd_obs], rng, loc=loc)

    hi = H >= z1
    u_new = X_new[:, :nh].copy(); u_new[:, hi] = u_arr[:, hi]
    v_new = X_new[:, nh:2 * nh].copy(); v_new[:, hi] = v_arr[:, hi]
    t_new = X_new[:, 2 * nh:3 * nh].copy(); t_new[:, hi] = t_arr[:, hi]
    return dict(atm, u=u_new, v=v_new, T=t_new), "pad-wind-update-mr51"


def _sample(site: LaunchSite, when, tz, n, seed, top_m, step_m, kw):
    if n < 1:
        raise ValueError("n must be >= 1")
    kw = dict(kw)
    extension = kw.pop("extension", DEFAULT_EXTENSION)
    space_weather = kw.pop("space_weather", None)   # 0ov: extension="msis" only: "min" / "mean" (default) / "max" / (f107, f107a, ap)
    if space_weather is not None and extension not in MSIS_EXTENSIONS:
        raise ValueError("space_weather= works with extension='msis' or 'balloon_msis' only")
    low_rows = bool(kw.pop("low_rows", False))   # s1.223 opt-in: extra rows LOW_ROWS_M above the site
    alt_m = _altitudes(site, top_m, step_m, MSIS_TOP_M if extension in MSIS_EXTENSIONS else MAX_TOP_M, low_rows)
    t = _utc(when, tz)
    seed = _run_seed(seed, site.lat, site.lon, t)   # mr.11 / s1.222: unchanged unless KEYED_RANDOM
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
    if subgrid_t and low_rows:
        raise ValueError("low_rows=True does not work with subgrid_t (on by default with realism='flight'): its T' re-samples the rows "
                         "and would change the heights above; use a small step_m instead")
    subgrid_amp = kw.pop("subgrid_amp", None)   # FR-4 (0oe): "cond" = sub-grid amplitude from each draw's own resolved state
    if subgrid_amp is None:   # 0of: on by default with realism="flight" (FR-4 ship judge PASS s0+s1, tropo window 1.056 vs 0.894)
        subgrid_amp = "cond" if subgrid == "raw" and realism == "flight" else "stationary"
    if subgrid_amp not in ("stationary", "cond"):
        raise ValueError('subgrid_amp must be "stationary" or "cond"')
    if subgrid_amp == "cond" and subgrid != "raw":
        raise ValueError('subgrid_amp="cond" needs subgrid="raw" (or realism="flight"): it is fitted on the raw-sonde residual')
    subgrid_peak = kw.pop("subgrid_peak", None)   # s1.201 opt-in; None = SUBGRID_PEAK wherever subgrid_amp="cond"
    if subgrid_peak and subgrid_amp != "cond":
        raise ValueError('subgrid_peak=True needs subgrid_amp="cond" (default with realism="flight")')
    per_member = kw.pop("subgrid_per_member", None)   # mr.49 opt-in; None = SUBGRID_PER_MEMBER wherever subgrid_amp="cond"
    if per_member and (subgrid_amp != "cond" or subgrid_peak is False):
        raise ValueError('subgrid_per_member=True needs subgrid_amp="cond" (default with realism="flight") and has the s1.201 peak form built in')
    per_member = bool(SUBGRID_PER_MEMBER and subgrid_amp == "cond" and subgrid_peak is not False) if per_member is None else bool(per_member)
    subgrid_peak = bool(SUBGRID_PEAK and subgrid_amp == "cond") if subgrid_peak is None else bool(subgrid_peak)
    height_frame = kw.pop("height_frame", "g0")   # GX24d opt-in: "wgs84" moves model levels to true (lat-aware) heights
    if height_frame not in ("g0", "wgs84"):
        raise ValueError(f"height_frame must be 'g0' or 'wgs84', not {height_frame!r}")
    few = kw.pop("few", None)   # s1.197 opt-in: keep `few` of the n drawn runs, exact copies, picked to stand in for all n
    few_top = kw.pop("few_top", FEW_MEMBERS_TOP)
    if few is not None and (int(few) != few or few < 1):
        raise ValueError("few must be a whole number >= 1")
    if extension not in EXTENSIONS:
        raise ValueError(f"extension must be one of {EXTENSIONS}")
    atm, info = _atmospheres(site, t, n, seed, kw.pop("mode", None), kw.pop("obs", "auto"), kw)
    from . import MODEL_VERSION                                          # audit S3-13: provenance in Profile.info
    info = dict(info, model_version=MODEL_VERSION)
    if height_frame == "wgs84":
        atm, info = _to_wgs84(atm, site), dict(info, quality=list(info["quality"]) + ["height-frame-wgs84-gx24d"])
    cols, info = _site_columns(atm, site, t, alt_m, seed, extension, space_weather, info)
    if subgrid:
        from . import subgrid as sg
        kind = "raw" if subgrid == "raw" else "gx21"   # FR-6 opt-in: subgrid="raw" (raw-sonde refit; pair with Dryden high-passed at 20 m)
        state = dict(u=atm["u"], v=atm["v"], T=atm["T"], lat=site.lat, month=t.month) if subgrid_amp == "cond" else None
        cols = (sg.add_members(cols, alt_m - site.elev_m, state, seed, temp=bool(subgrid_t)) if per_member
                else sg.add(cols, alt_m - site.elev_m, seed, kind, state, peak=subgrid_peak))
        info = dict(info, quality=list(info["quality"]) + [sg.FLAG[kind]] + (["realism-flight-pair-with-dryden-highpass-20m"] if kind == "raw" else [])
                    + (["subgrid-amp-fr4-state-conditional"] if state is not None else [])
                    + (["subgrid-peak-repair-s1201"] if subgrid_peak and not per_member else []) + (["subgrid-per-member-mr49"] if per_member else []))
        if subgrid_t:
            cols = cols if per_member else sg.add_t(cols, alt_m - site.elev_m, seed)
            info = dict(info, quality=list(info["quality"]) + ["subgrid-temp-0m9-shear-sheet-below-10km-statistical-not-model-output"])
        if STRAT_DETAIL is not None:   # s1.186 opt-in
            from tempest.output import strat_detail as sd
            cols, fl = sd.apply(sd.load(str(STRAT_DETAIL)), cols, alt_m - site.elev_m, site.lat, seed)
            info = dict(info, quality=list(info["quality"]) + [fl])
    if few is not None and int(few) < len(cols["u"]):   # s1.197 opt-in
        from tempest.output import few_members as fm
        m = len(cols["u"])
        ev = np.isin(alt_m, _altitudes(site, top_m, step_m, np.inf)) if low_rows else slice(None)   # s1.223: the same runs are picked
        S = fm.pick(*(cols[k][:, ev] for k in ("u", "v", "temp")), (alt_m - site.elev_m)[ev], int(few), np.random.default_rng([int(seed), 1197]), few_top)
        cols = {k: (a[S] if isinstance(a, np.ndarray) and a.ndim >= 1 and len(a) == m else a) for k, a in cols.items()}
        info = dict(info, quality=list(info["quality"]) + [f"{fm.FLAG}-{int(few)}-of-{m}-" + ("whole-profile" if few_top is None else f"to-{few_top:.0f}m")])
    if KEYED_RANDOM:
        whole = [k for k, on in (("subgrid", subgrid and not (per_member and STRAT_DETAIL is None)), ("few", few is not None), ("reorder", GLOBAL_REORDER)) if on]
        info = dict(info, run_seed=seed, quality=list(info["quality"]) + ["keyed-random-mr11"] + [f"keyed-random-not-n-stable:{k}" for k in whole])
    if RUNTIME_CHECKS:
        bad = runtime_check(cols, alt_m)
        if bad:
            raise RuntimeError("api.RUNTIME_CHECKS: " + "; ".join(bad))
    return t, alt_m, cols, info


def _site_columns(atm, site: LaunchSite, t: pd.Timestamp, alt_m, seed, extension, space_weather, info, noise=None):
    """atm (model heights above site.elev_m) -> ({column: (n, k)} on alt_m (m MSL), info): the model columns, then
    above the model top the chosen extension (std76 / balloon / msis / balloon_msis). Shared by _sample and the V3-20
    corridor (tempest_arknet/corridor.py); factored out of _sample unchanged.
    noise (s1.184 opt-in, corridor only): {"low": (n, 42) vectors for the 19-34 km draw, "high": {34, 35, 36: (n, 21)} for
    the F1a draws} in place of the seed's; None = the seed's draws (bit-for-bit)."""
    z_top = site.elev_m + TOP_AGL_M
    strat, shape, f1a = None, None, None
    if alt_m[-1] > z_top + 1e-6:
        flags = [f"above-{z_top:.0f}m-msl-standard-atmosphere-extension-not-model-output"]
        if extension in ("balloon", "balloon_msis", "balloon_msis_f1a"):
            try:
                strat, flags = (_balloon_extension(site, t, atm, seed) if noise is None or noise.get("low") is None
                                else _balloon_extension(site, t, atm, seed, e=noise["low"]))
            except FileNotFoundError as err:
                if COLUMN_RECIPE is not None:
                    raise FileNotFoundError(f"0-80 km recipe: the 19-34 km part is missing ({err})") from err
                # 0p9: bundle / QBO table not reachable from here -> the standard shape, flagged
                flags.append("balloon-extension-unavailable-standard-shape-used")
        if strat is not None:
            z_ext = site.elev_m + strat["ext_m"][-1]
            if alt_m[-1] > z_ext + 1e-6:
                if extension == "balloon":
                    flags.append(f"above-{z_ext:.0f}m-msl-standard-atmosphere-extension-not-model-output")
                else:
                    shape = _msis_shape(site, t, space_weather)
                    if MSIS_CLIM_BLEND_W is not None:
                        try:
                            shape = _blend_shape(shape, _upper_T_clim(site, t), MSIS_CLIM_BLEND_W)
                            flags.append(f"msis-shape-blend-{MSIS_CLIM_BLEND_W:g}-mls-fit-T-climatology-34-80km")
                        except FileNotFoundError:
                            flags.append("upper-T-climatology-unavailable-msis-shape-only")
                    flags.append(f"above-{z_ext:.0f}m-msl-msis21-temperature-shape-v3-17-e5-climatology-not-model-output")
                    if MSIS_OFFSET_DECAY_M is not None:
                        flags.append(f"msis-shape-knot-offset-efold-{MSIS_OFFSET_DECAY_M / 1000:g}km")
            if extension == "balloon_msis_f1a" and alt_m[-1] > z_ext + 1e-6:
                f1a, fl = _f1a_inputs(site, t, seed)
                flags.append(fl)
                if f1a is not None and noise is not None and noise.get("high") is not None:   # s1.184 opt-in
                    f1a["eps"] = noise["high"]
                if f1a is not None and UPPER_T_CURVE is not None:      # s1.177 opt-in
                    try:
                        f1a["tcurve"] = _upper_t_curve(str(UPPER_T_CURVE), bool(UPPER_T_CURVE_SD))
                        flags.append("above-34km-f1a-T-height-curve-s1177-saber-fit-2016-21"
                                     + ("-with-sd-factor" if UPPER_T_CURVE_SD else ""))
                    except FileNotFoundError:
                        flags.append("upper-T-curve-unavailable-f1a-T-unchanged")
                if f1a is not None and UPPER_T_SHAPE is not None:      # s1.179 opt-in
                    try:
                        c, chol, edges = _upper_t_shape(str(UPPER_T_SHAPE))
                        f1a["tcurve"], f1a["tshape"] = (c, np.ones_like(c)), (chol, edges)
                        flags[:] = [q for q in flags if not q.startswith(("above-34km-f1a-T-height-curve-s1177", "upper-T-curve-unavailable"))]   # replaced here
                        flags.append("above-34km-f1a-T-learned-shape-s1179-saber-2016-21-with-height-curve")
                        if UPPER_T_SHAPE_SMOOTH:                        # s1.187 opt-in
                            from tempest.output import upper_f1a as uf
                            f1a["tshape"] = (chol, edges, uf.t_shape_weights(f1a["lat"], f1a["doy"]))
                            flags.append("above-34km-f1a-T-shape-smooth-cell-weights-s1187")
                    except FileNotFoundError:
                        flags.append("upper-T-shape-unavailable-f1a-T-noise-unchanged")
        lost = [f for f in flags if "unavailable" in f]
        if COLUMN_RECIPE is not None and (lost or extension != "balloon_msis_f1a"):
            raise FileNotFoundError(f"0-80 km recipe: an upper part is missing ({lost or extension})")
        info = dict(info, model_top_m=z_top, quality=list(info["quality"]) + flags)
    if HYDRO_COLUMN_M is not None and alt_m[-1] > z_top + 1e-6:
        cols, info = _hydro_columns(atm, site, t, alt_m, z_top, extension, space_weather, info, strat, shape, f1a)
    elif extension in MSIS_EXTENSIONS:
        cols, info = _msis_columns(atm, site, t, alt_m, space_weather, info, strat, shape,
                                   MSIS_OFFSET_DECAY_M if shape is not None else None, f1a)
    else:
        cols = _columns(atm, site.elev_m, alt_m, strat)
    if UPPER_WIND_EFOLD_M is not None and extension in ("balloon_msis", "balloon_msis_f1a") and strat is not None:
        cols, info = _upper_winds(cols, info, site, t, alt_m, strat, UPPER_WIND_EFOLD_M, f1a, seed)
    if COLUMN_RECIPE is not None and [f for f in info["quality"] if "unavailable" in f and f.startswith(("upper-", "strat-", "balloon-"))]:
        raise FileNotFoundError(f"0-80 km recipe: an upper part is missing ({[f for f in info['quality'] if 'unavailable' in f]})")
    return cols, info


@functools.lru_cache(maxsize=4)
def _upper_t_curve(path: str, use_sd: bool = True):
    """s1.177: -> (curve (21,) K, sd factor (21,)) on the F1a output levels; checks the npz grid matches upper_f1a.Z[OUT_K]."""
    from tempest.output import upper_f1a as uf
    with np.load(path, allow_pickle=False) as z:
        zz, c, k = z["z"].astype(float), z["curve"].astype(float), z["sdk"].astype(float)
    if zz.shape != uf.Z[uf.OUT_K].shape or not np.allclose(zz, uf.Z[uf.OUT_K]):
        raise ValueError("upper T curve grid does not match the F1a output levels")
    if not (np.isfinite(c).all() and np.isfinite(k).all() and (k > 0).all()):
        raise ValueError("upper T curve holds non-finite values or a sd factor <= 0")
    return c, (k if use_sd else np.ones_like(k))


@functools.lru_cache(maxsize=4)
def _upper_t_shape(path: str):
    """s1.179: -> (curve (21,) K, chol (cells, 21, 21) lower triangular, lat_edges) on the F1a output levels."""
    from tempest.output import upper_f1a as uf
    with np.load(path, allow_pickle=False) as z:
        zz, c, L, e = (z[k].astype(float) for k in ("z_m", "curve", "chol", "lat_edges"))
    nz = uf.Z[uf.OUT_K].size
    if zz.shape != (nz,) or not np.allclose(zz, uf.Z[uf.OUT_K]):
        raise ValueError("upper T shape grid does not match the F1a output levels")
    if L.ndim != 3 or L.shape[1:] != (nz, nz) or L.shape[0] != 2 * (e.size + 1) or c.shape != (nz,):
        raise ValueError("upper T shape arrays have the wrong shape")
    if not (np.isfinite(c).all() and np.isfinite(L).all()) or np.abs(np.triu(L, 1)).max() > 0 \
            or not (np.diagonal(L, axis1=1, axis2=2) > 0).all():
        raise ValueError("upper T shape holds non-finite values or a non-Cholesky matrix")
    return c, L, e


def _f1a_inputs(site: LaunchSite, t: pd.Timestamp, seed: int, bundle: str | None = None):
    """0qr: -> (f1a dict for _extend_top or None, quality flag). Missing bundle -> None: balloon_msis T is kept, flagged."""
    from tempest.output import upper_f1a as uf
    try:
        B = uf.load(uf.BUNDLE if bundle is None else bundle)
    except FileNotFoundError:
        return None, "f1a-bundle-unavailable-balloon-msis-temperature-used"
    tt = t.tz_convert(None)
    d = dict(B=B, lat=site.lat, lon=site.lon, month=tt.month - 1, doy=float(tt.dayofyear - 1),
             hour=tt.hour + tt.minute / 60.0, seed=seed)
    if MONTH_SLIDE_F1A:             # s1.188 (c) opt-in
        from tempest.output import month_slide
        d["clim_w"] = month_slide.weights(month_slide.doy_of(tt), keep=True)[0]
    return d, uf.FLAG


@functools.lru_cache(maxsize=1)
def _upper_wind_bundle(bundle: str) -> dict:
    with np.load(Path(bundle) / "upper_wind.npz", allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def _upper_wind_clim(site: LaunchSite, t: pd.Timestamp, bundle: str = UPPER_WIND_BUNDLE):
    """0q4: z (m MSL) -> (u, v) fit-year climatology over the site at t's month: MLS balance-wind band coefficients linear in
    latitude, Fourier in longitude (34-80 km), then TIDI's month x lat x local-time mean (82.5-90 km), linear between and
    held beyond the ends. -> (f, equatorial_fill). FileNotFoundError if the bundle is missing."""
    B = _upper_wind_bundle(str(bundle))
    m = t.month - 1
    if MONTH_SLIDE:                                                # s1.188 (b): line between mid-months, each month's mean kept
        from tempest.output import month_slide
        wm = month_slide.weights(month_slide.doy_of(t.tz_convert("UTC") if t.tzinfo is not None else t), keep=True)[0]
    lat_c = B["mls_lat"].astype(np.float64)
    j = int(np.clip(np.searchsorted(lat_c, site.lat) - 1, 0, len(lat_c) - 2))
    w = float(np.clip((site.lat - lat_c[j]) / (lat_c[j + 1] - lat_c[j]), 0.0, 1.0))
    lon = np.deg2rad(site.lon)
    basis = np.array([1.0, np.cos(lon), np.sin(lon), np.cos(2 * lon), np.sin(2 * lon)])
    edges = B["tidi_lat_edges"].astype(np.float64)
    jt = int(np.clip(np.searchsorted(edges, site.lat, side="right") - 1, 0, len(edges) - 2))
    nlst = int(B["tidi_nlst"])
    lst = (t.hour + t.minute / 60.0 + site.lon / 15.0) % 24.0
    kt = min(int(lst // (24.0 / nlst)), nlst - 1)
    prof = {}
    for c in ("u", "v"):
        cm = (np.tensordot(wm, B[f"mls_{c}"].astype(np.float64), 1) if MONTH_SLIDE
              else B[f"mls_{c}"][m].astype(np.float64))           # (nlat, nz, 5)
        mls = ((1 - w) * cm[j] + w * cm[j + 1]) @ basis
        if MONTH_SLIDE:                                            # every month's empty cells filled from its own MLS top, then the line
            mt = B[f"mls_{c}"][:, :, -1].astype(np.float64)        # (12, nlat, 5)
            tm = B[f"tidi_{c}"][:, jt, kt].astype(np.float64)      # (12, nz)
            top = wm @ np.where(np.isfinite(tm), tm, (((1 - w) * mt[:, j] + w * mt[:, j + 1]) @ basis)[:, None])
        else:
            top = B[f"tidi_{c}"][m, jt, kt].astype(np.float64)
            top = np.where(np.isfinite(top), top, mls[-1])
        prof[c] = np.concatenate([mls, top])
    zg = 1000.0 * np.concatenate([B["mls_z_km"], B["tidi_z_km"]]).astype(np.float64)
    filled = bool(B["mls_filled_lat"][j] or B["mls_filled_lat"][j + 1])

    def f(z):
        z = np.asarray(z, np.float64)
        return np.interp(z, zg, prof["u"]), np.interp(z, zg, prof["v"])
    return f, filled


@functools.lru_cache(maxsize=1)
def _upper_wind_eq_bundle(bundle: str) -> dict:
    with np.load(Path(bundle) / "upper_wind_eq.npz", allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def _upper_wind_eq(site: LaunchSite, t: pd.Timestamp, bundle: str = UPPER_WIND_EQ_BUNDLE):
    """0r1: -> (z (m), u, v, w_lat) tropical MERRA-2 fit-year climatology at the site (bilinear in lat / lon, t's month, nearer
    of 00 / 12 UTC) and the E11 latitude weight (1 at |lat| <= 15, 0 at >= 25); None outside |lat| < 25.
    FileNotFoundError if the bundle is missing."""
    a, b = 15.0, 25.0
    w_lat = float(np.clip((b - abs(site.lat)) / (b - a), 0.0, 1.0))
    if w_lat <= 0.0:
        return None
    B = _upper_wind_eq_bundle(str(bundle))
    tt = t.tz_convert("UTC") if t.tzinfo is not None else t
    hh = tt.hour + tt.minute / 60.0
    hi = 1 if 6.0 <= hh < 18.0 else 0
    m = tt.month - 1
    if MONTH_SLIDE:                                                # iss.37: line in month, daily cosine between the 00 and 12 UTC halves
        from tempest.output import month_slide
        wm = month_slide.weights(month_slide.doy_of(tt), keep=True)[0]
        wh = month_slide.noon_share(hh + tt.second / 3600.0)
    lat, lon = B["lat"].astype(np.float64), B["lon"].astype(np.float64)
    j = int(np.clip(np.searchsorted(lat, site.lat) - 1, 0, len(lat) - 2))
    wy = float(np.clip((site.lat - lat[j]) / (lat[j + 1] - lat[j]), 0.0, 1.0))
    dl = lon[1] - lon[0]
    x = ((site.lon - lon[0]) % 360.0) / dl
    i0 = int(np.floor(x)) % len(lon)
    i1, wx = (i0 + 1) % len(lon), float(x - np.floor(x))
    out = []
    for c in ("u", "v"):
        if MONTH_SLIDE:                                            # (nz, nlat, nlon), only the two latitudes and longitudes read below
            g = np.zeros(B[c].shape[2:])
            for y in (j, j + 1):
                for i in (i0, i1):
                    g[:, y, i] = np.array([1.0 - wh, wh]) @ np.tensordot(wm, B[c][:, :, :, y, i].astype(np.float64), 1)
        else:
            g = B[c][m, hi].astype(np.float64)                   # (nz, nlat, nlon)
        out.append((1 - wy) * ((1 - wx) * g[:, j, i0] + wx * g[:, j, i1]) + wy * ((1 - wx) * g[:, j + 1, i0] + wx * g[:, j + 1, i1]))
    return B["z"].astype(np.float64), out[0], out[1], w_lat


@functools.lru_cache(maxsize=2)
def _upper_wind_spread_bundle(bundle: str) -> dict:
    with np.load(Path(bundle) / "upper_wind_spread.npz", allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def upper_wind_spread_cell(lat, month0, edges):
    """s1.158: table cell = |lat| zone (edges) x 4 + season (DJF, MAM, JJA, SON; months shifted 6 in the south). month0 = 0..11."""
    z = np.digitize(np.abs(np.asarray(lat, float)), np.asarray(edges, float))
    m = (np.asarray(month0).astype(int) + np.where(np.asarray(lat, float) < 0, 6, 0)) % 12
    return z * 4 + ((m + 1) % 12) // 3


def upper_wind_topup(x, alt_m, z_k, lat, month0, seed, i, B, key):
    """s1.158 / s1.159: x (n, k) one site's runs of wind i (0 u, 1 v) on alt_m (m MSL) -> x plus noise above z_k: sd = the
    bundle's top-up table (key) of the cell, interpolated on B["z_m"] (held beyond its ends), times a ramp 0 -> 1 over
    B["ramp_m"] above z_k; height correlation from B["chol_u" / "chol_v"]. At or below z_k unchanged."""
    hi = alt_m > z_k + 1e-6
    if not hi.any():
        return x
    zt = B["z_m"].astype(np.float64)
    sd = B[key][int(upper_wind_spread_cell(lat, month0, B["zone_edges"]))].astype(np.float64)
    za = alt_m[hi]
    s = np.interp(za, zt, sd) * np.clip((za - z_k) / float(B["ramp_m"]), 0.0, 1.0)
    rng = np.random.default_rng([0 if seed is None else int(seed), 1158, int(i)])
    e = rng.standard_normal((x.shape[0], zt.size)) @ B["chol_" + "uv"[i]].astype(np.float64).T
    x = np.array(x, np.float64, copy=True)
    x[:, hi] += np.stack([np.interp(za, zt, r) for r in e]) * s[None, :]
    return x


@functools.lru_cache(maxsize=2)
def _upper_tide_v_table(path: str) -> dict:
    from tempest.output import upper_tide_v as utv
    return utv.load(path)


@functools.lru_cache(maxsize=2)
def _upper_wind_joint_bundle(path: str) -> dict:
    from tempest.output import upper_wind_joint as uwj
    return uwj.load(path)


@functools.lru_cache(maxsize=2)
def _upper_wind_waves_bundle(bundle: str) -> dict:
    with np.load(Path(bundle) / "upper_wind_waves.npz", allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def upper_wind_waves(u, v, alt_m, z_k, lat, seed, B):
    """s1.175: u, v (n, k) one site's runs on alt_m (m MSL) -> u, v plus a joint wave draw above z_k: on B["z_m"] (held beyond
    its ends) e = N(0, C) with C = B["chol_n"] / B["chol_s"] (north / south: the u-v turning term changes sign) @ its transpose,
    times a ramp 0 -> 1 over B["ramp_m"] above z_k. At or below z_k unchanged."""
    hi = alt_m > z_k + 1e-6
    if not hi.any():
        return u, v
    zt = B["z_m"].astype(np.float64); nz = zt.size
    L = B["chol_s" if float(lat) < 0 else "chol_n"].astype(np.float64)
    rng = np.random.default_rng([0 if seed is None else int(seed), 1175])
    e = rng.standard_normal((u.shape[0], 2 * nz)) @ L.T
    za = alt_m[hi]; ramp = np.clip((za - z_k) / float(B["ramp_m"]), 0.0, 1.0)
    out = []
    for x, w in ((u, e[:, :nz]), (v, e[:, nz:])):
        x = np.array(x, np.float64, copy=True)
        x[:, hi] += np.stack([np.interp(za, zt, r) for r in w]) * ramp[None, :]
        out.append(x)
    return out[0], out[1]


def _f1a_blend(x, alt_m, site, z34, zf, W, i, w=None):
    """0qx / 0r0: layer wind x (n, k) blended with the F1a wind W (n, 21) by F1A_WIND_W[i] (or the F1A_WIND_U_RAMP height ramp for u);
    w (s1.192) replaces F1A_WIND_W[i] when given."""
    w = float(F1A_WIND_W[i]) if w is None else float(w)
    if i == 0 and F1A_WIND_U_RAMP is not None:              # 0r0 opt-in height ramp of the u weight
        z0, z1, w0, w1 = (float(q) for q in F1A_WIND_U_RAMP)
        wz = np.interp(alt_m - site.elev_m, [z0, z1], [w0, w1])
        xf = _f1a_winds(x, alt_m, z34, zf, W)
        return x + wz[None, :] * (xf - x)
    if w != 0.0:
        xf = _f1a_winds(x, alt_m, z34, zf, W)
        return xf if w == 1.0 else x + w * (xf - x)
    return x


def _upper_winds(cols, info, site, t, alt_m, strat, efold_m, f1a=None, seed=None):
    """0q4: above the balloon extension's last knot (34 km above ground) each run's u, v = clim(z) + (knot - clim(z_k)) *
    exp(-(z - z_k) / efold_m) instead of the held knot value. Below the knot nothing changes.
    f1a with "uv" (0qx, F1A_WINDS): above the F1a knot (34 km) u, v follow each run's F1a draw (_f1a_winds).
    UPPER_WIND_SPREAD (s1.158 opt-in): then each run gets the top-up noise (upper_wind_topup); seed = the profile seed."""
    z_k = site.elev_m + strat["ext_m"][-1]
    hi = alt_m > z_k + 1e-6
    if not hi.any():
        return cols, info
    try:
        f, filled = _upper_wind_clim(site, t)
    except FileNotFoundError:
        return cols, dict(info, quality=list(info["quality"]) + ["upper-wind-climatology-unavailable-winds-held"])
    dz = alt_m[hi] - z_k
    keep = np.exp(-dz / efold_m) if efold_m > 0 else np.zeros(len(dz))
    ck, ch = f(np.array([z_k])), f(alt_m[hi])
    eq, eq_flag = None, None
    if UPPER_WIND_EQ:
        try:
            eq = _upper_wind_eq(site, t, UPPER_WIND_EQ_BUNDLE)
        except FileNotFoundError:
            eq_flag = "upper-wind-eq-bundle-unavailable-mls-layer-used"
        if eq is not None:
            ze = eq[0]                                           # bundle z (m) is MSL like alt_m
            ztop = ze[-1]
            w_eq = eq[3] * np.clip(1.0 - (alt_m[hi] - ztop) / 10_000.0, 0.0, 1.0)   # fade out 76 -> 86 km
            keep_eq = np.exp(-dz / 10_000.0)
            eq_flag = f"winds-above-{z_k:.0f}m-msl-tropics-merra2-fit-climatology-0r1-weight-{eq[3]:.2f}"
    tide, td_flag = None, None
    if UPPER_WIND_TIDE_V is not None:                            # s1.192 opt-in daily tide on the v layer part
        try:
            from tempest.output import upper_tide_v as utv
            tt = t.tz_convert("UTC") if t.tzinfo is not None else t
            tide = utv.part(_upper_tide_v_table(str(UPPER_WIND_TIDE_V)), float(site.lat), float(site.lon),
                            float(tt.day_of_year - 1), tt.hour + tt.minute / 60.0 + tt.second / 3600.0, alt_m[hi], z_k)
            td_flag = f"v-above-34km-daily-tide-s1192-merra2-1991-2021-month-means-f1a-v-weight-{float(UPPER_WIND_TIDE_V_W):g}"
        except FileNotFoundError:
            td_flag = "upper-wind-tide-table-unavailable-no-tide"
    sp, sp_flag = None, None
    if UPPER_WIND_SPREAD is not None:
        try:
            sp = _upper_wind_spread_bundle(str(UPPER_WIND_SPREAD))
            sp_flag = "winds-above-34km-spread-topup-s1158-" + "-".join(str(k) for k in UPPER_WIND_SPREAD_KEYS)
        except FileNotFoundError:
            sp_flag = "upper-wind-spread-bundle-unavailable-served-spread-kept"
    cols = dict(cols)
    pre = {}
    for i, c in enumerate(("u", "v")):
        x = cols[c].copy()
        x[:, hi] = ch[i][None, :] + (np.asarray(strat[c], np.float64)[:, -1:] - ck[i][0]) * keep[None, :]
        if eq is not None:                                       # 0r1 tropical MERRA-2 blend of the layer
            ce = eq[1 + i]
            xe = np.interp(alt_m[hi], ze, ce)[None, :] + (np.asarray(strat[c], np.float64)[:, -1:] - np.interp(z_k, ze, ce)) * keep_eq[None, :]
            x[:, hi] = w_eq[None, :] * xe + (1.0 - w_eq[None, :]) * x[:, hi]
        wi = None
        if tide is not None and i == 1:                          # s1.192: tide on the layer part, F1a v weight
            x[:, hi] = x[:, hi] + tide[None, :]
            wi = UPPER_WIND_TIDE_V_W
        x_layer = x
        if f1a is not None and "uv" in f1a:
            x = _f1a_blend(x_layer, alt_m, site, f1a["uv"][0], f1a["uv"][1], f1a["uv"][2 + i], i, wi)
        pre[c] = x
        if UPPER_WIND_JOINT is not None and f1a is not None and "uv_mean" in f1a:   # s1.182: served mean wind (F1a means)
            pre[c] = _f1a_blend(x_layer, alt_m, site, f1a["uv"][0], f1a["uv"][1], f1a["uv_mean"][i], i, wi)
        if sp is not None and UPPER_WIND_SPREAD_KEYS[i] is not None:   # s1.158 / s1.159 opt-in top-up spread
            tt = t.tz_convert("UTC") if t.tzinfo is not None else t
            x = upper_wind_topup(x, alt_m, z_k, site.lat, tt.month - 1, seed, i, sp, UPPER_WIND_SPREAD_KEYS[i])
        cols[c] = x
    wv_flag = None
    if UPPER_WIND_WAVES is not None:                             # s1.175 opt-in wave draw
        try:
            wb = _upper_wind_waves_bundle(str(UPPER_WIND_WAVES))
            cols["u"], cols["v"] = upper_wind_waves(cols["u"], cols["v"], alt_m, z_k, site.lat, seed, wb)
            wv_flag = "winds-above-34km-gravity-wave-draw-s1175-saber-map-not-a-forecast-of-wave-phase"
        except FileNotFoundError:
            wv_flag = "upper-wind-waves-bundle-unavailable-no-wave-draw"
    jw_flag = None
    if UPPER_WIND_JOINT is not None:                             # s1.182 opt-in joint wind draw 36-64 km
        try:
            from tempest.output import upper_wind_joint as uwj
            jb = _upper_wind_joint_bundle(str(UPPER_WIND_JOINT))
            tt = t.tz_convert("UTC") if t.tzinfo is not None else t
            cols["u"], cols["v"] = uwj.served(pre["u"], pre["v"], cols["u"], cols["v"], alt_m - z_k + 34_000.0, site.lat,
                                              float(tt.day_of_year - 1), seed, jb, form=UPPER_WIND_JOINT_FORM)   # 0-based as the fit
            jw_flag = "winds-36-64km-joint-rocket-draw-s1182-given-own-28-34km-wind-1969-88-rockets-mostly-north"
        except FileNotFoundError:
            jw_flag = "upper-wind-joint-bundle-unavailable-no-joint-draw"
    q = [g for g in info["quality"] if g != "winds-held-above-model-top"]
    q.append(f"winds-above-{z_k:.0f}m-msl-relax-efold-{efold_m / 1000:g}km-to-mls-tidi-fit-climatology-not-model-output")
    if eq_flag is not None:
        q.append(eq_flag)
    if td_flag is not None:
        q.append(td_flag)
    if sp_flag is not None:
        q.append(sp_flag)
    if wv_flag is not None:
        q.append(wv_flag)
    if jw_flag is not None:
        q.append(jw_flag)
    if f1a is not None and "uv" in f1a:
        q.append("winds-34-76km-f1a-upper-network-0qx-balloon-inputs-not-model-output")
    if filled:
        q.append("upper-wind-climatology-equatorial-band-filled-in-latitude")
    if alt_m[-1] > 90_000.0:
        q.append("winds-held-above-90000m-msl")
    return cols, dict(info, quality=q)


def _f1a_winds(x, alt_m, z34, zf, W):
    """0qx: x (n, k) layer wind on alt_m -> above z34 each run's F1a draw W (n, 21) at zf, linear from the layer's own z34
    value to zf[0], and above zf[-1] the layer plus the last F1a offset e-folding over 10 km. At or below z34 unchanged."""
    x = x.copy()
    up = alt_m > z34
    if not up.any():
        return x
    base34 = np.stack([np.interp(z34, alt_m, r) for r in x])
    base_end = np.stack([np.interp(zf[-1], alt_m, r) for r in x])
    zp = np.concatenate([[z34], zf])
    prof = np.column_stack([base34, W])
    za = alt_m[up]
    y = np.stack([np.interp(za, zp, r) for r in prof])
    top = za > zf[-1]
    y[:, top] = x[:, up][:, top] + (W[:, -1] - base_end)[:, None] * np.exp(-(za[top] - zf[-1]) / 10_000.0)[None, :]
    x[:, up] = y
    return x


def _msis_columns(atm, site, t, alt_m, space_weather, info, strat=None, shape=None, decay_m=None, f1a=None):
    """0ov: the std76 columns up to the MSIS fairing top (85 km), wind / w / rh held above it, then temp, p, rho and sos
    spliced into NRLMSIS 2.1 (tempest/output/upper_msis.py). Heights at or below 70 km are identical to extension="std76".
    strat / shape (extension="balloon_msis"): the balloon-trained 19-34 km and the MSIS temperature shape below the splice."""
    from tempest.output import upper_msis as um
    lo = alt_m <= um.Z1_M
    part = _columns(atm, site.elev_m, alt_m[lo], strat, shape, decay_m, f1a)
    nlo = int(lo.sum())
    cols = {c: np.concatenate([x, np.repeat(x[:, -1:], len(alt_m) - nlo, axis=1)], axis=1) for c, x in part.items()}
    cols = um.splice(cols, alt_m, site.lat, site.lon, np.datetime64(t.tz_convert(None).to_datetime64(), "s"), space_weather,
                     **({} if MSIS_BLEND == "log" else {"mode": MSIS_BLEND}))
    if f1a is not None and f1a.get("tshape") is not None:       # s1.179: the 70-85 km MSIS fairing must keep the draw's limit
        cols = _t_steep_limit(cols, alt_m, um.Z1_M)
    if alt_m[-1] > um.Z0_M:
        f, fa, ap = um.indices(space_weather)
        info = dict(info, quality=list(info["quality"]) + [um.FLAG, f"msis-indices-f107-{f:g}-f107a-{fa:g}-ap-{ap:g}",
                                                            "winds-held-above-model-top"])
    return cols, info


def _hydro_columns(atm, site, t, alt_m, z_top, extension, space_weather, info, strat, shape, f1a):
    """mr.06 (U2 + U6): the extension's columns with one pressure integration on a fixed grid (HYDRO_COLUMN_M). T is formed on the
    grid (MSIS fairing and steepness limit included) and read linearly from it; p follows from T hydrostatically up to 85 km, rho
    from p and T. Above 85 km MSIS T stays, p and rho are MSIS x (integrated p / MSIS p at 85 km). u, v, w, rh and every height
    up to the model top are those of the usual path."""
    from tempest.output import upper_msis as um
    from tempest.output.global_atmosphere import hydrostatic_at, hydrostatic_lnp
    step = float(HYDRO_COLUMN_M)
    if not (np.isfinite(step) and 0 < step <= 1000):
        raise ValueError(f"HYDRO_COLUMN_M must be in (0, 1000] m, got {HYDRO_COLUMN_M}")
    msis = extension in MSIS_EXTENSIONS
    decay = MSIS_OFFSET_DECAY_M if shape is not None else None

    def run(z, f, inf):
        return (_msis_columns(atm, site, t, z, space_weather, inf, strat, shape, decay, f) if msis
                else (_columns(atm, site.elev_m, z, strat), inf))
    end = um.Z1_M if msis else min(MAX_TOP_M, z_top + step * np.ceil((alt_m[-1] - z_top) / step))
    G = np.append(np.arange(z_top, end - 1e-3, step), end)          # to 85 km whatever top is asked, so the grid is always the same
    TG = np.asarray(run(G, f1a, info)[0]["temp"], np.float64)       # also fills f1a["uv"] for _upper_winds
    lnG = hydrostatic_lnp(G, TG, np.log(np.asarray(atm["p"], np.float64)[:, -1]))
    cols, info = run(alt_m, None, info)
    out = {k: np.array(c, np.float64) if k in ("temp", "p", "rho", "sos") else c for k, c in cols.items()}
    hi = (alt_m > z_top) & (alt_m <= end)
    T, lnp = hydrostatic_at(G, TG, lnG, alt_m[hi])
    out["temp"][:, hi], out["p"][:, hi] = T, np.exp(lnp)
    out["rho"][:, hi] = out["p"][:, hi] / (_core.RD * T)
    out["sos"][:, hi] = np.sqrt((_core.gamma_moist(T, 0.0) if _core.SOS_VARIABLE else _core.GAMMA) * _core.RD * T)
    up = alt_m > end
    if up.any():
        m = um.column(np.array([end]), site.lat, site.lon, np.datetime64(t.tz_convert(None).to_datetime64(), "s"), space_weather)
        k = np.exp(lnG[:, -1:]) / float(m["p"][0])
        out["p"][:, up] *= k
        out["rho"][:, up] *= k
    return out, dict(info, quality=list(info["quality"]) + [f"one-hydrostatic-integration-{step:g}m-to-{end / 1000:.0f}km"])


def _t_steep_limit(cols, alt_m, z_hi):
    """s1.179 (UPPER_T_SHAPE only): served T from the F1a knot (34 km geopotential) up to z_hi (m MSL) no steeper than
    9.8 K/km between grid heights, bottom up (the MSIS fairing mixes each member with one MSIS profile and can steepen a
    layer the draw kept). rho and sos are recomputed from p and the new T only where T was raised; p is kept.
    STEEP_LIMIT_HYDRO (HYG-01): p is integrated again instead, see _steep_hydro."""
    from tempest.output import upper_f1a as uf
    alt = np.asarray(alt_m, float)
    idx = np.flatnonzero((alt >= float(uf.geometric(np.array([34_000.0]))[0])) & (alt <= z_hi))
    if idx.size < 2:
        return cols
    T0 = np.asarray(cols["temp"], np.float64)
    T = T0.copy()
    for a, b in zip(idx[:-1], idx[1:]):
        T[:, b] = np.maximum(T[:, b], T[:, a] - uf.T_STEEP_K_PER_M * (alt[b] - alt[a]))
    ch = T != T0
    if not ch.any():
        return cols
    if STEEP_LIMIT_HYDRO:
        return _steep_hydro(cols, alt, idx, T, ch.any(1))
    out = dict(cols)
    out["temp"] = T
    p = np.asarray(cols["p"], np.float64)
    out["rho"] = np.where(ch, p / (_core.RD * T), cols["rho"])
    sos = np.sqrt((_core.gamma_moist(T, 0.0) if _core.SOS_VARIABLE else _core.GAMMA) * _core.RD * T)
    out["sos"] = np.where(ch, sos, cols["sos"])
    return out


def _steep_hydro(cols, alt, idx, T, rows):
    """HYG-01: in the runs `rows`, ln p from the height idx[0] up over idx with the log-mean T of each layer (gravity at mid
    height), rho = p / (Rd T) and sos from T there; p and rho above idx[-1] times the change of p at idx[-1]."""
    import torch
    from tempest.physics.spine_hydro_ashl import log_mean_t_torch_dw
    out = {k: (np.array(c, np.float64) if k in ("temp", "p", "rho", "sos") else c) for k, c in cols.items()}
    out["temp"] = T
    z, t = alt[idx], T[np.ix_(rows, idx)]
    g = _core.G0 * (_core.R_EARTH / (_core.R_EARTH + 0.5 * (z[1:] + z[:-1]))) ** 2
    tm = log_mean_t_torch_dw(torch.from_numpy(t[:, :-1].copy()), torch.from_numpy(t[:, 1:].copy())).numpy()
    p0 = out["p"][np.ix_(rows, idx)]
    p = p0[:, :1] * np.exp(-np.concatenate([np.zeros((len(t), 1)), np.cumsum(g * np.diff(z) / (_core.RD * tm), 1)], 1))
    up = np.flatnonzero(alt > alt[idx[-1]])
    for k in ("p", "rho"):
        out[k][np.ix_(rows, up)] *= (p[:, -1] / p0[:, -1])[:, None]
    out["p"][np.ix_(rows, idx)] = p
    out["rho"][np.ix_(rows, idx)] = p / (_core.RD * t)
    out["sos"][np.ix_(rows, idx)] = np.sqrt((_core.gamma_moist(t, 0.0) if _core.SOS_VARIABLE else _core.GAMMA) * _core.RD * t)
    return out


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


def _msis_shape(site: LaunchSite, t: pd.Timestamp, space_weather=None):
    """0p5 (V3-17 E5): z (m MSL) -> NRLMSIS 2.1 temperature (K) over the site at t; the balloon extension's last knot keeps
    its own value and follows this shape above it (ERA5 L137 2023 Jul-Dec, oracle 16-18 km: 36-70 km T MAE -35 % vs std76,
    -32 % vs balloon + std76; data/kit/v3/v3_17d_upper_truth.log)."""
    from tempest.output import upper_msis as um
    tt = np.datetime64(t.tz_convert(None).to_datetime64(), "s")
    return lambda z: um.column(np.atleast_1d(np.asarray(z, float)), site.lat, site.lon, tt, space_weather)["T"]


@functools.lru_cache(maxsize=2)
def _upper_T_bundle(bundle: str) -> dict:
    with np.load(Path(bundle) / "upper_T.npz", allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def _upper_T_clim(site: LaunchSite, t: pd.Timestamp, bundle: str = UPPER_T_BUNDLE):
    """0q5: z (m MSL) -> fit-year MLS T climatology (K) at t's month, linear in latitude between 5 deg band centres,
    linear in height, held beyond 34 / 80 km. FileNotFoundError if the bundle is missing."""
    b = _upper_T_bundle(bundle)
    lat_c = b["lat_c"]
    j = int(np.clip(np.searchsorted(lat_c, site.lat) - 1, 0, len(lat_c) - 2))
    w = float(np.clip((site.lat - lat_c[j]) / (lat_c[j + 1] - lat_c[j]), 0.0, 1.0))
    if MONTH_SLIDE_T:                                              # iss.37: line between mid-months, each month's mean kept
        from tempest.output import month_slide
        wm = month_slide.weights(month_slide.doy_of(t.tz_convert("UTC") if t.tzinfo is not None else t), keep=True)[0]
        prof = wm @ ((1 - w) * b["T"][:, j].astype(float) + w * b["T"][:, j + 1].astype(float))
    else:
        prof = (1 - w) * b["T"][t.month - 1, j].astype(float) + w * b["T"][t.month - 1, j + 1].astype(float)
    zg = b["z_m"]
    return lambda z: np.interp(np.atleast_1d(np.asarray(z, float)), zg, prof)


def _blend_shape(msis, clim, w, taper=BLEND_TAPER_M):
    """0q5: (1 - w') msis + w' clim, w' = w up to taper[0], linear to 0 at taper[1] (pure MSIS above)."""
    def f(z):
        z = np.atleast_1d(np.asarray(z, float))
        ww = w * np.clip((taper[1] - z) / (taper[1] - taper[0]), 0.0, 1.0)
        return (1 - ww) * msis(z) + ww * clim(z)
    return f


@functools.lru_cache(maxsize=2)
def _strat_ext(bundle: str, links: str | None = None, tails: str | None = None):
    from tempest.output.strat_ext import StratExt
    if tails is not None:
        return StratExt(bundle, links=links, tails=tails)
    return StratExt(bundle) if links is None else StratExt(bundle, links=links)


@functools.lru_cache(maxsize=1)
def _qbo_table(root: str = "data/raw/indices"):
    from tempest.ingest import indices
    tab = indices.load(root).dropna(subset=["oni", "qbo30", "qbo50", "wwv"])
    return tab[tab.index < "2026-01-01"]       # the record the extension was scored with; later months are forecast


def _balloon_inputs(site: LaunchSite, t: pd.Timestamp, atm: dict, seed: int, bundle: str = STRAT_BUNDLE):
    """-> (ext, top, qbo, qbo source) for the 19-34 km draw (factored out of _balloon_extension unchanged for s1.184)."""
    from tempest.ingest import index_forecast
    from tempest.output.strat_ext import TOP_M
    if STRAT_TAILS is not None:                                    # s1.185 opt-in
        ext = _strat_ext(bundle, None if STRAT_LINKS is None else str(STRAT_LINKS), str(STRAT_TAILS))
    else:
        ext = _strat_ext(bundle) if STRAT_LINKS is None else _strat_ext(bundle, str(STRAT_LINKS))
    i = [int(np.flatnonzero(_core.HEIGHTS == h)[0]) for h in TOP_M]
    top = {c: np.asarray(atm[c], np.float64)[:, i] for c in ("u", "v", "T")}
    n, tab = len(top["T"]), _qbo_table()
    month, last = t.tz_convert(None).to_period("M").to_timestamp(), tab.index[-1]
    if MONTH_SLIDE and month >= tab.index[0]:                      # s1.188 (a): QBO index as a line between mid-months
        from tempest.output import month_slide
        q, src = month_slide.qbo(tab, t.tz_convert(None), n, seed)
    elif month < tab.index[0]:                                     # mr.17: was a bare KeyError
        raise ValueError(f"{month:%Y-%m} is before the QBO record, which starts in {tab.index[0]:%Y-%m}: no 19-34 km levels for this date (top_m up to 18000 m works)")
    elif month <= last:
        q, src = np.tile(tab.loc[month, ["qbo30", "qbo50"]].to_numpy(float), (n, 1)), "observed"
    else:
        h = int(min(60, (month.year - last.year) * 12 + month.month - last.month))
        q, src = index_forecast.draw(tab, last, h, n, np.random.default_rng([seed, 1]))[:, 1:3], f"ridge-forecast-{h}mo"
    return ext, top, q, src


def _balloon_spread(site: LaunchSite, t: pd.Timestamp, atm: dict, seed: int, bundle: str = STRAT_BUNDLE):
    """s1.184: the 19-34 km draw's predicted sd (n, 42) for each run, as _balloon_extension's sample() would use it."""
    from tempest.output.strat_ext import features
    ext, top, q, _ = _balloon_inputs(site, t, atm, seed, bundle)
    if not ext.manifest.get("qbo", True):
        q = np.zeros((len(top["T"]), 2))
    return ext.predict(features(site.lat, site.lon, t.tz_convert(None).to_datetime64(), site.elev_m, top, q))[1], ext


def _balloon_extension(site: LaunchSite, t: pd.Timestamp, atm: dict, seed: int, bundle: str = STRAT_BUNDLE, e=None):
    """Each run's u, v, T at 19-34 km above the site from its own 16-18 km (tempest.output.strat_ext) -> (strat, flags).
    QBO: the monthly record when known, else ridge forecast draws (as the global runtime's drivers).
    e (s1.184 opt-in): (n, 42) standard normal vectors in place of the seed's draw (corridor noise)."""
    from tempest.output.strat_ext import EXT_M
    ext, top, q, src = _balloon_inputs(site, t, atm, seed, bundle)
    if STRAT_COLUMNS is not None:                                  # s1.211 opt-in
        if e is not None:
            raise ValueError("STRAT_COLUMNS (s1.211) has no corridor form: the 19-34 km draw of neighbouring points would lose its link")
        from tempest.output import strat_columns as sc
        b, i = sc.load(str(STRAT_COLUMNS)), [int(np.flatnonzero(_core.HEIGHTS == h)[0]) for h in sc.STATE_M]
        own = np.stack([np.asarray(atm[c], np.float64)[:, i] for c in ("u", "v", "T")], 1)
        z = b["z"][sc.pick(b, site.lat, t.tz_convert(None).day_of_year, own, seed, STRAT_COLUMNS_LIKE)]
    s = (ext.sample(site.lat, site.lon, t.tz_convert(None).to_datetime64(), site.elev_m, top, q, seed=seed, z=z) if STRAT_COLUMNS is not None else
         ext.sample(site.lat, site.lon, t.tz_convert(None).to_datetime64(), site.elev_m, top, q, seed=seed) if e is None
         else ext.sample(site.lat, site.lon, t.tz_convert(None).to_datetime64(), site.elev_m, top, q, seed=seed, e=e))
    z_ext = site.elev_m + EXT_M[-1]
    flags = [f"above-{site.elev_m + TOP_AGL_M:.0f}m-msl-balloon-trained-extension-to-{z_ext:.0f}m-not-model-output",
             f"strat-extension-gate:{ext.gates.get('status', 'unknown')}", f"strat-extension-qbo:{src}"]
    if STRAT_COLUMNS is not None:
        flags.append("strat-extension-real-columns-s1211" + ("" if STRAT_COLUMNS_LIKE else "-without-likeness"))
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
    values come from the extension (flagged in info["quality"]). Default extension="balloon_msis_f1a" (0qs flip): balloon_msis with the F1a
    upper network T at 34-76 km (0qr; without its bundle the balloon_msis T, flagged). extension="balloon_msis" (0p9): the
    balloon-trained 19-34 km, then the NRLMSIS 2.1 temperature shape, then the msis splice (to 1000 km); it beats the
    standard atmosphere in every variable and band (docs/results/GLOBAL_STRAT_EXT.md, 0p5) though it misses GRAM's T at
    19-22 km by 0.2 K. extension="std76" is the old standard-atmosphere answer; "balloon" stops the balloon part at 34 km.
    subgrid=True (opt-in) adds statistical fine-scale u, v between the model heights (GX21; tempest_arknet/subgrid.py); subgrid="raw" the raw-sonde refit (FR-6).
    subgrid_t=True (needs subgrid="raw") adds shear-sheet sub-grid T' below 10 km (0m9); rho, sos follow at fixed p. On by default with realism="flight" (subgrid_t=False turns it off).
    subgrid_amp="cond" (needs subgrid="raw"; default "cond" with realism="flight", else "stationary") scales the sub-grid wind per model layer from each draw's own N2, shear, Ri, tropopause distance, latitude and season (FR-4).
    subgrid_peak=True (V3 s1.201 opt-in, needs subgrid_amp="cond") draws that amplitude with patchiness s .5/.4/.2 and neighbour likeness 0/.8/.8 per band, so the largest 100-200 m wind changes at 2-10 km match raw sondes; default api.SUBGRID_PEAK (False).
    subgrid_per_member=True (V3 mr.49 opt-in, needs subgrid_amp="cond") draws the sub-grid wind and T' of each member from its own fixed stream: member 0 is the same for every n and step_m; default SUBGRID_PER_MEMBER = False.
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
def _load_forecast(bundle: str, rough: bool):
    from tempest.output.global_forecast import GlobalForecast
    gf = GlobalForecast(bundle)
    table = Path(f"{bundle}_ties.npz")       # beside the bundle, so the bundle keeps its sha256
    if rough and table.exists():
        try:
            gf.set_ties(table, rough="A", mirror=True, patches=True, day_from=FORECAST_ROUGH_DAY)
        except (ValueError, KeyError, OSError, SystemExit) as e:    # another bundle's table, a damaged file, a mix bundle
            warnings.warn(f"{table}: {e}; forecast members stay smooth")
    elif rough and bundle == FORECAST_BUNDLE:
        warnings.warn(f"{table} is missing; forecast members stay smooth")
    return gf


def _global_forecast(bundle: str):
    return _load_forecast(bundle, bool(FORECAST_ROUGH))


FORECAST_ROUGH = True    # V3 fc.10 (D-34, user 2026-12-26): forecast members with balloon-like small-scale wind and temperature, needs <bundle>_ties.npz;
                         # flag "modeF-ties-..." in info["quality"]; False = the smooth members as before (bit-for-bit)
FORECAST_ROUGH_DAY = 4   # on from this lead day: days 4-10 were judged (2022); before it the members stay as they were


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
                      aux: dict | None = None, scale: float | dict = 1.0, station: str | None = None) -> tuple[pd.DataFrame, dict]:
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
    A dict scales per variable (T-1, A9; keys u v wind T RH t2m sp rh2m, others 1.0), e.g. {"wind": 1.5}: stressed, not calibrated.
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
    if KEYED_RANDOM and chain is None:                                  # mr.11 / s1.222; a chain keeps its one seed across dates
        seed = _run_seed(seed, lat, lon, t)
        if mode != "forecast":
            extra["keyed"] = True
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
    if PAD_WIND_SHIFT and info.get("dz_m"):
        x, info = _pad_wind(x, info["dz_m"]), dict(info, quality=list(info.get("quality", [])) + ["pad-height-wind-shift-mr08"])
    if note:
        info = dict(info, mode="climate", quality=list(info.get("quality", [])) + [note])
    return pd.DataFrame(x, columns=physical_names()), info


def global_atmosphere_places(lats, lons, when, tz: str | None = None, *, n: int = 199, seed: int = 0, elevation=None,
                             forecast_bundle: str = FORECAST_BUNDLE, now=None, tied: bool = True) -> tuple[list[pd.DataFrame], list[dict]]:
    """The corrected forecast at several places in one run (V3 fc.01, D-33): row k of every table is the same state of the air.

    Returns ([samples per place], [info per place]) in the order given, each as global_atmosphere(mode="forecast") returns them. The first place
    has exactly that call's numbers for the same seed; a repeated place has equal rows. Each place keeps its own distribution, tied or not.
    elevation: None, or one value (m above MSL, or None) per place. tied=False: separate noise at each place. Forecast only, no station=:
    see tempest.output.global_forecast.GlobalForecast.sample_places. Mix bundles are refused."""
    from tempest.scoring.score import physical_names
    lats, lons = np.atleast_1d(np.asarray(lats, float)), np.atleast_1d(np.asarray(lons, float))
    if lats.ndim != 1 or lats.shape != lons.shape or not len(lats):
        raise ValueError("lats and lons must be equally long lists")
    elev = [None] * len(lats) if elevation is None else list(np.atleast_1d(np.asarray(elevation, object)))
    if len(elev) != len(lats):
        raise ValueError("elevation needs one value per place")
    elev = [None if e is None else _check_elevation(e) for e in elev]    # before any fetch
    t = _utc(when, tz)
    if KEYED_RANDOM:                                                    # keyed on the first place, as its own call would be
        seed = _run_seed(seed, float(lats[0]), float(lons[0]), t)
    x, info = _global_forecast(str(forecast_bundle)).sample_places(lats, lons, t, n=n, seed=seed, now=now, tie=None if tied else False)
    got = [_forecast_site_shift(*q) for q in zip(x, info, elev)]
    return [pd.DataFrame(q, columns=physical_names()) for q, _ in got], [i for _, i in got]
