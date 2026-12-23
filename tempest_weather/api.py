"""The four calls. See README.md for examples.

    values(lat, lon, when, variables)                           ordered dict of best estimates (median of the atmospheres)
    distribution(lat, lon, when, variables, setting=0)           per variable: {"type", "params", "units", "note"}  (+ samples on request)
    couple(lat, lon, when, variables, method="whole_sample")    a coupling object: .draw(k) gives jointly consistent rows; .spec() describes it
    atmosphere(lat, lon, when, percentiles=(15, 50, 85))        single-value inputs for the simulator at points along the worst-to-best order

Settings of `distribution` / `couple`: 0 standard types, with model error | 1 standard types, without | 2 empirical, with model error | 3 empirical, without.
"With model error" = the full uncertainty set (generator members, drawn climate indices, range-calibration map); "without" = the predicted set (indices at their
expected values, no range map). Every answer includes mode, source and quality flags. Times: aware strings/datetimes are exact; a naive time is local solar time at the longitude.
"""
import hashlib
import json
import os

from datetime import datetime, timedelta, timezone

import numpy as np

from tempest_weather import _core, bias as _bias, coherence as _coh, coupling, distributions, forecast, modes, outputs, ranking, registry, ur5 as _ur5
from tempest_weather.engine import Net
from tempest_weather.sources import era5_local, openmeteo
from tempest_weather.sources.indices import Indices

HERE = os.path.dirname(os.path.abspath(__file__))
BOX = dict(lat=(31.0, 34.0), lon=(-108.0, -101.0))      # default only; the assets carry their own grid and the check in atmosphere_set uses it
M_CAL = 199
OPTIONS = {"permute_blocks": True, "forecast_single_shift": True, "forecast_grid_elevation": True, "forecast_fill_top": True, "unbiased_blend": True, "ur5_sequence": True, "gust_speed_switch": True, "coherence_fine_law": False, "coherence_fine_retie": True}   # forecast_fill_top / unbiased_blend: audit 2026-11-14 plain bugs, ON by default, False = old behaviour (see _fill_forecast_top, _blend_rows)
#   # ur5_sequence (WD1, New_Plan 28.11 item 12, ON by default; False = old sequences): climate-mode sequences get the 10 m speed map + spread scale + regime chain of tempest_weather/ur5.py when the assets carry post/ur5
#   # IL-139 (plain bug, ON by default since 2026-11-08; False = old slicing): shuffle the members inside every M_CAL block before the first n rows are kept, so a partial last block is a random subset, not its first rows; forecast_single_shift (AU-2, plain bug, ON by default; False = old line): forecast and past rows all move by elev - grid elevation; forecast_grid_elevation (AU-3, plain bug, ON by default; False = old request): Open-Meteo surface values asked for at the grid height, and moved there with a flag when the response is at another height


def _cut(x, groups, n, rng, *also):
    """(groups * M_CAL, D) rows -> first n rows. With OPTIONS['permute_blocks'] and a partial last block, the members of every block are permuted first (the same permutation for the arrays in `also`,
    which share the row order); otherwise exactly x[:n] as before. -> x_cut, *also_cut."""
    if OPTIONS["permute_blocks"] and groups * M_CAL > n:
        perm = (np.argsort(rng.random((groups, M_CAL)), axis=1) + (np.arange(groups) * M_CAL)[:, None]).reshape(-1)
        x, also = x[perm], tuple(a[perm] if a is not None and len(a) == len(perm) else a for a in also)
    return (x[:n],) + tuple(a[:n] if a is not None else None for a in also)
_ASSETS = {}


def _load_post(z, manifest):
    """Optional shape post-processing assets (IL-91 / F-16): Schaake-shuffle templates (month x 2-hour bin), shear-space map, seasonal widths. None when not exported."""
    if not manifest.get("post_included"):
        return None
    post = {}
    if "post/tpl" in z.files:
        post["tpl"] = z["post/tpl"]
    if "post/rank" in z.files:
        post["rank"], post["cell"] = z["post/rank"], int(z["post/cell"])
        if "post/rank_extra" in z.files:                                     # G3: K - 1 further template draws; block g of 199 atmospheres uses set g mod K
            post["rank_extra"] = z["post/rank_extra"]
    if "post/smap_grid" in z.files:
        post["smap"] = dict(grid=z["post/smap_grid"], gain=z["post/smap_gain"])
    if "post/lmap_xk" in z.files:                                       # L21b (opt-in asset, export_tool --post-lmap): lapse-rate quantile map after the shear map
        post["lmap"] = dict(xk=z["post/lmap_xk"], yk=z["post/lmap_yk"])
    if "post/amap_grid" in z.files:                                     # AV35 (adopted 2026-11-17, export_tool --post-amap): balloon shear map for 5-18 km, applied last, nothing below 5 km changes
        post["amap"] = dict(grid=z["post/amap_grid"], gain=z["post/amap_gain"])
    if "post/ur5_xt" in z.files:                                       # WD1 (New_Plan 28.11 item 12): 10 m wind table, used by atmosphere_sequence only (not _post_process)
        post["ur5"] = {k: z[f"post/ur5_{k}"] for k in ("lat", "lon", "xt", "xe", "ok", "rho", "s")}
    if "post/seasonal" in z.files:
        post["seasonal"] = z["post/seasonal"]
    if "post/pit_ginv" in z.files:
        post["pit"] = (z["post/pit_ginv"], z["post/pit_groups"], float(z["post/pit_damp"]))
    return post


def _post_process(A, x, doy, sh, pts=None, grid=None):
    """x (groups, M_CAL, D) range-calibrated samples -> seasonal widths, then the shuffle with the template of the query's month x 2-hour bin, then the shear map (the order the scorer uses)."""
    post = A.get("post")
    if not post:
        return x
    month, hb = min(int(doy / 365.25 * 12), 11), int(sh / 2) % 12   # audit AUD-068: doy 366 wrapped to January
    if "pit" in post:                                                    # loop 2 H1 (opt-in asset): PIT recalibration at a damped strength, right after the range map
        x = _core.pit_apply(post["pit"][0], post["pit"][1], x, post["pit"][2])
    if "seasonal" in post:
        x = _core.seasonal_apply(post["seasonal"], x, np.full(len(x), month + 1))
    if "rank" in post and pts is not None:                           # templates per block of grid points (IL-95): each range-map block comes from one point, so it gets its block's ranks
        ncol = -(-len(np.unique(np.round(grid["lon"], 3))) // post["cell"])   # longitudes per grid row (29 for NM/TX)
        step = float(np.diff(np.unique(np.round(grid["lat"], 4))).min())     # the grid's own spacing (0.25 deg in every shipped set; was hard-coded)
        lat_i = np.rint((grid["lat"][pts] - grid["lat"].min()) / step).astype(int) // post["cell"]
        step_lon = float(np.diff(np.unique(np.round(grid["lon"], 4))).min())   # audit S3-008: the lon spacing (was the lat step; equal in every shipped set)
        lon_i = np.rint((grid["lon"][pts] - grid["lon"].min()) / step_lon).astype(int) // post["cell"]
        r = post["rank"][lat_i * ncol + lon_i, month * 12 + hb]               # (groups, 199, 179)
        if "rank_extra" in post:                                         # G3: a different template draw for each block (set g mod K), so a pool > 199 does not repeat one copula
            K = 1 + len(post["rank_extra"])
            r = r.copy()
            for g in range(len(r)):
                if g % K:
                    r[g] = post["rank_extra"][g % K - 1][lat_i[g] * ncol + lon_i[g], month * 12 + hb]
        ok = r.max(axis=(1, 2)) > 0
        if ok.any():
            x = x.copy()
            x[ok] = _core.shuffle_apply_ranks(x[ok], r[ok])
    if "tpl" in post:
        tpl = post["tpl"][month * 12 + hb].astype(np.float32)
        if np.any(tpl):                                                  # an empty bin (no training rows) leaves the order as it is
            x = _core.shuffle_apply(x, np.broadcast_to(tpl, x.shape))
    if "smap" in post:
        x = _core.shear_apply(post["smap"], x)
    if "lmap" in post:                                                   # L21b: the order the scorer uses (shuffle, shear map, lapse map)
        x = _core.lapse_apply(post["lmap"], x)
    if "amap" in post:                                                   # AV35: heights below 5 km (u and v) are copied back unchanged
        y = _core.shear_apply(post["amap"], x)
        low = np.flatnonzero(_core.HEIGHTS < 5000.0)
        cols = np.concatenate([low, _core.NH + low])
        y[..., cols] = x[..., cols]
        x = y
    return x


def regions(root=None):
    """R-7: the asset sets next to this file (folders `assets*` with a manifest) and the area each one was trained for -> {folder name: {"lat": [lo, hi], "lon": [lo, hi]}}."""
    root = root or HERE
    out = {}
    for name in sorted(os.listdir(root)):
        mf = os.path.join(root, name, "manifest.json")
        if name.startswith("assets") and os.path.exists(mf):
            try:
                out[name] = json.load(open(mf, encoding="utf-8"))["area"]
            except (OSError, KeyError, ValueError):
                continue
    return out


def _solar_window(root, name):
    try:
        lo, hi = json.load(open(os.path.join(root, name, "manifest.json"), encoding="utf-8")).get("solar_hours", [6.0, 21.0])
        return float(lo), float(hi)
    except (OSError, ValueError):
        return 6.0, 21.0


def region_assets(lat, lon, root=None, solar_hour=None):
    """Folder of the asset set whose trained area contains (lat, lon); the default `assets` first, then the others alphabetically. None if no set covers the point.
    A24 (2026-11-10): with `solar_hour`, among the sets that cover the point the one whose manifest solar_hours contain that hour is chosen, the NARROWEST window first (a day
    specialist by day, an all-hours set at night); if none contains it, the first covering set as before (which then refuses the hour with its own message)."""
    root = root or HERE
    reg = regions(root)
    cover = [n for n in sorted(reg, key=lambda n: (n != "assets", n)) if reg[n]["lat"][0] <= lat <= reg[n]["lat"][1] and reg[n]["lon"][0] <= lon <= reg[n]["lon"][1]]
    if not cover:
        return None
    if solar_hour is not None:
        fits = [n for n in cover if _solar_window(root, n)[0] <= float(solar_hour) <= _solar_window(root, n)[1]]
        if fits:
            return os.path.join(root, min(fits, key=lambda n: (_solar_window(root, n)[1] - _solar_window(root, n)[0], cover.index(n))))
    return os.path.join(root, cover[0])


def region_solar_window(lat, lon, root=None):
    """A24: the union of the solar-hour windows of every asset set that covers (lat, lon) -> (lo, hi), or None (no set covers the point). Windows are assumed to overlap or touch."""
    root = root or HERE
    reg = regions(root)
    w = [_solar_window(root, n) for n in reg if reg[n]["lat"][0] <= lat <= reg[n]["lat"][1] and reg[n]["lon"][0] <= lon <= reg[n]["lon"][1]]
    return (min(x[0] for x in w), max(x[1] for x in w)) if w else None


def _assets(path=None):
    path = path or os.path.join(HERE, "assets")
    if path in _ASSETS:
        return _ASSETS[path]
    mf = os.path.join(path, "manifest.json")
    if not os.path.exists(mf):
        raise FileNotFoundError(f"model assets not found in {path}; copy the assets folder or run `python -m tempest.export_tool` in the main repo")
    manifest = json.load(open(mf, encoding="utf-8"))
    for name, want in manifest["files"].items():
        with open(os.path.join(path, name), "rb") as f:
            got = hashlib.file_digest(f, "sha256").hexdigest()
        if got != want:
            raise RuntimeError(f"asset {name} does not match its manifest hash (corrupted or from another release); re-copy the assets")
    unlisted = {"model.npz", "indices.npz", "grid.npz"} - set(manifest["files"])   # audit #20: every file we load must be hash-checked
    if unlisted:
        raise RuntimeError(f"assets {sorted(unlisted)} have no manifest hash; re-export the assets")
    z = np.load(os.path.join(path, "model.npz"), allow_pickle=False)
    net = Net.load(os.path.join(path, "model.npz"))
    a = dict(manifest=manifest, net=net, calib=dict(qz=z["calib/qz"], qu=z["calib/qu"], m=z["calib/m"]),
             head=Net.load(os.path.join(path, "model.npz"), prefix="head_") if manifest.get("head_included") else None,
             modep=Net.load(os.path.join(path, "model.npz"), prefix="modep_") if manifest.get("modep_included") else None,
             modep_calib=dict(qz=z["modep_calib/qz"], qu=z["modep_calib/qu"], m=z["modep_calib/m"]) if manifest.get("modep_included") else None,
             modef=Net.load(os.path.join(path, "model.npz"), prefix="modef_") if manifest.get("modef_included") else None,
             modef_calib=dict(qz=z["modef_calib/qz"], qu=z["modef_calib/qu"], m=z["modef_calib/m"]) if manifest.get("modef_included") else None,
             modefens=Net.load(os.path.join(path, "model.npz"), prefix="modefens_") if manifest.get("modef_ens_included") else None,
             modefens_calib=dict(qz=z["modefens_calib/qz"], qu=z["modefens_calib/qu"], m=z["modefens_calib/m"]) if manifest.get("modef_ens_included") else None,
             modef_bl=dict(ratio=z["modef_bl/ratio"], dpd_a=float(z["modef_bl/dpd_a"]), dpd_b=float(z["modef_bl/dpd_b"])) if manifest.get("modef_included") else None,
             modef_tpl={L: z[f"modef_tpl/L{L}"].astype(np.float32) for L in (1, 3, 5, 7)} if manifest.get("modef_included") else None,
             modef_coarse=int(z["modef/coarse"]) if manifest.get("modef_included") else 4,
             wcalib=dict(qz=z["wcalib/qz"], qu=z["wcalib/qu"], m=z["wcalib/m"]) if manifest.get("wcalib_included") else None,
             post=_load_post(z, manifest),
             coherence=z["coherence/rho"] if manifest.get("coherence_included") else None,
             coherence_regime=dict(rho=z["coherence/rho_regime"], edges=z["coherence/shear_edges"]) if "coherence/rho_regime" in z.files else None,
             coherence_dist=dict(rho=z["coherence_dist/rho"], km=z["coherence_dist/km"]) if manifest.get("coherence_dist_included") else None,
             coherence_kappa=z["coherence/kappa"] if (manifest.get("coherence_included") and "coherence/kappa" in z.files) else None,
             modef_ridge={L: dict(mu=z[f"modef_ridge/L{L}/mu"], sd=z[f"modef_ridge/L{L}/sd"], W=z[f"modef_ridge/L{L}/W"], res=z[f"modef_ridge/L{L}/res"]) for L in (1, 3, 5, 7)} if manifest.get("modef_ridge_included") else None,
             sta=dict(cols=z["modep_sta/cols"], a=z["modep_sta/a"], b=z["modep_sta/b"], pool=z["modep_sta/pool"], n=z["modep_sta/n"], cuts=z["modep_sta/cuts"]) if manifest.get("modep_sta_included") else None,
             sfc_pool=dict(res=z["modep_sfc/res"], key=z["modep_sfc/key"]) if manifest.get("modep_sfc_included") else None,
             gust=(dict(theta=z["gust/theta"], phi=z["gust/phi"], **({"phys_model": dict(theta=z["gust/phys_model_theta"], phi=z["gust/phys_model_phi"]), "phys_model_cap": float(z["gust/phys_model_cap"]),
                                                                       "phys_measured": dict(theta=z["gust/phys_measured_theta"], phi=z["gust/phys_measured_phi"]), "phys_measured_cap": float(z["gust/phys_measured_cap"]),
                                                                       "station": float(z["gust/phys_station"])} if "gust/phys_model_theta" in z.files else {}))   # IL-183: a region's own physical gust law (export --gust-phys)
                   if manifest.get("gust_included") else None),
             indices=Indices(np.load(os.path.join(path, "indices.npz"))), grid=dict(np.load(os.path.join(path, "grid.npz"))))
    _ASSETS[path] = a
    return a


def _time(when, lon):
    """-> (naive UTC datetime, solar hour). A datetime/ISO string with an offset is an exact instant; a naive one is local solar time at the longitude."""
    t = when if isinstance(when, datetime) else datetime.fromisoformat(str(when).strip().replace(" ", "T", 1) if " " in str(when).strip() and "T" not in str(when) else str(when).strip())
    if t.tzinfo is None:
        return t - timedelta(hours=lon / 15.0), t.hour + t.minute / 60
    u = t.astimezone(timezone.utc).replace(tzinfo=None)
    return u, (u.hour + u.minute / 60 + lon / 15.0) % 24


_GUST_SITES = {"MAF": (31.9425, -102.2019), "TCS": (33.2369, -107.2672)}


def _gust_station(lat, lon):
    """1 for the Truth or Consequences side (Spaceport America), 0 for Midland: the flag the gust model was fitted with."""
    d = {k: (lat - a) ** 2 + (lon - b) ** 2 for k, (a, b) in _GUST_SITES.items()}
    return 1.0 if d["TCS"] < d["MAF"] else 0.0


GUST_WS_CAP = 12.0     # m/s, the highest 10 m wind at which the gust law is evaluated directly (see _gust_params)


# W8d: the PHYSICAL gust (highest 5-second peak in the 10 minutes before the report), fitted on ASOS ONE-MINUTE data 2016-2020 (scripts/gust_1min.py; TCS + MAF), instead of the METAR gust
# group, which is only written for about 10 kt peak-to-lull variation (and never below 14 kt), so the METAR-fitted laws learned gust = wind at light winds (median factor 1.00; the
# physical factor is 1.44 at 2-5 m/s, 1.40 at 5-8, 1.38 at 8-12, 1.33-1.35 above). Validation 2021-23 against the physical gust (39,118 hours): measured-wind law CRPS 1.73 -> 0.61,
# 90 % coverage 0.42 -> 0.89; model-wind law 1.34 -> 1.06, median factor 1.00 -> 1.40 (observed 1.44). Gumbel of the total gust, features 1, min(ws, 20), min(ws, 20)^2 / 10,
# sin / cos day of year, sin / cos UTC hour, station; draws clipped at the wind. GUST_PHYSICAL = False restores the METAR-convention laws (asset law and W8c).
GUST_PHYSICAL = True
DAY_ONLY_HEADS = ("whead_clean.pt", "whead.pt")   # w heads trained on the 06-21 h day file only (W-NIGHT 2026-11-10: models/whead_a24 is the all-hours head)
GUST_PHYS_MEASURED = dict(theta=(0.16972, 1.29927, -0.01981, 0.04733, -0.15682, -0.34964, 0.24143, 0.29770), phi=(-0.63631, 0.05833, -0.00158, 0.05074, -0.08359, -0.16047, 0.17639, 0.17495))
GUST_PHYS_MODEL = dict(theta=(3.25937, 0.15392, 0.93780, 0.12288, -0.39788, -0.65199, 0.56084, 0.53527), phi=(-0.22505, 0.16732, -0.04382, 0.03208, -0.05818, 0.04936, 0.04311, 0.29220))
GUST_PHYS_MODEL_CAP = 9.0      # m/s of MODEL wind; above it the gust factor is held (the ws^2 term rises to factor 2.3 at 20 m/s where ERA5 has few cases)
GUST_SWITCH_WS = 5.0           # m/s of MODEL wind: AV13 (New_Plan 28.11 item 8), a region's own law is used at / above it, the built-in law below (OPTIONS['gust_speed_switch'])


def _gust_physical(law, cap, ws, doy, hour, station):
    ws0 = np.asarray(ws, float)
    w = np.clip(ws0, 0.0, cap)
    a, h = 2 * np.pi * doy / 365.25, 2 * np.pi * hour / 24.0
    X = np.stack([np.ones_like(w), w, w ** 2 / 10.0, np.full_like(w, np.sin(a)), np.full_like(w, np.cos(a)), np.full_like(w, np.sin(h)), np.full_like(w, np.cos(h)), np.full_like(w, station)], 1)
    k = np.where(w > 0, ws0 / np.maximum(w, 1e-9), 1.0)
    return (X @ np.asarray(law["theta"])) * k, np.exp(np.clip(X @ np.asarray(law["phi"]), -6, 4)) * k


def _hour_utc(t):
    """The nearest whole UTC hour (the bias state is kept per hour; t.hour truncated 10:50 to 10)."""
    return int(round(t.hour + t.minute / 60.0)) % 24


def _sub_seed(x):
    """Seed offset of a time offset / distance: int(x) as before for whole numbers; fractional values get their own (0.5 h shared the seed of 0 h)."""
    return int(x) if float(x).is_integer() else 1_000_000 + int(round(float(x) * 3600.0))


def _gust_params(g, ws, doy, hour, station=0.0):
    """hour = UTC hour of the query (the model was fitted with the UTC hour of the reports). Above GUST_WS_CAP the law is held at the gust FACTOR (location and scale per m/s) of the cap: the airport reports it was
    fitted on have few winds above 12 m/s and the ws^2 term then runs away (20 m/s gave a median gust of 59 m/s); a storm must not produce an impossible gust."""
    if GUST_PHYSICAL:                                                       # W8d: physical gust (one-minute data), model-wind law
        if g is not None and "phys_model" in g:                             # IL-183: the region's own law from its assets (its own station flag)
            r = _gust_physical(g["phys_model"], g["phys_model_cap"], ws, doy, hour, g["station"])
            if not OPTIONS["gust_speed_switch"]:
                return r
            b = _gust_physical(GUST_PHYS_MODEL, GUST_PHYS_MODEL_CAP, ws, doy, hour, station)
            hi = np.asarray(ws, float) >= GUST_SWITCH_WS                    # AV13: region law only where it beat the built-in law (kit b52, cross-station +1.09 %)
            return np.where(hi, r[0], b[0]), np.where(hi, r[1], b[1])
        return _gust_physical(GUST_PHYS_MODEL, GUST_PHYS_MODEL_CAP, ws, doy, hour, station)
    ws0 = np.asarray(ws, float)
    ws = np.minimum(ws0, GUST_WS_CAP)
    a, h = 2 * np.pi * doy / 365.25, 2 * np.pi * hour / 24.0
    X = np.stack([np.ones_like(ws), ws, ws ** 2 / 10.0, np.full_like(ws, np.sin(a)), np.full_like(ws, np.cos(a)), np.full_like(ws, np.sin(h)),
                  np.full_like(ws, np.cos(h)), np.full_like(ws, station)], 1)
    k = np.where(ws > 0, ws0 / np.maximum(ws, 1e-9), 1.0)
    return (X @ g["theta"]) * k, np.exp(np.clip(X @ g["phi"], -5, 5)) * k


# W8c: the gust after a MEASURED sustained wind (Launch.observe(wind_10m=...)). The law above is a function of the MODEL (ERA5 / generator) wind; fed a station's wind it overstated the gust
# (median factor 1.15 vs 1.00 reported, 2.4-4.8 vs 1.4 at 16+ m/s). Fitted on the OBSERVED wind (scripts/gust_measured_fit.py, ASOS TCS + MAF 2000-2020, winds >= 2 m/s) as a two-part law:
# P(a gust group | ws, season, UTC hour, station) (logistic, features 1, min(ws, 20), min(ws, 20)^2 / 10, sin/cos day of year, sin/cos UTC hour, station) times a Gumbel of the excess gust - ws
# (location and log-scale linear in the same features), carried in the runtime's (gust_mu, gust_beta) format as the Gumbel of the total gust whose draws clipped at the wind have the same
# no-gust share and the same median reported gust ("add2 as Gumbel"). Validation 2021-23: CRPS 0.927 -> 0.510 (all), 4.14 -> 1.21 (12-16 m/s), 12.95 -> 1.40 (16+ m/s), 90 % coverage 0.94-0.98 in every band.
# Same definition of the gust as the model-wind law (G = max(reported gust, wind): an hour without a METAR gust group counts as gust = wind; see plan W8d for the physical gust at low winds).
GUST_MEASURED = dict(p=(-7.43023, 0.87712, -0.04187, 0.23106, -0.63393, -1.21744, 0.82497, 1.16042),
                     loc=(5.60147, -0.61517, 0.34478, 0.12329, 0.04021, 0.09683, 0.03803, 0.23798),
                     lbeta=(0.01688, -0.05168, 0.04379, 0.04383, -0.02242, -0.02208, 0.09563, 0.12847))
GUST_MEASURED_WS_CAP = 20.0   # m/s; above it the excess is held at the cap's gust factor (few reports above 20 m/s)


def _gust_params_measured(ws, doy, hour, station=0.0, g=None):
    """(gust_mu, gust_beta) of the gust for a MEASURED 10 m wind ws (m/s); hour = UTC hour. Draws must be clipped at the wind (G >= ws by definition): the clipped mass is the share of hours without a gust group."""
    if GUST_PHYSICAL:                                                       # W8d: physical gust (one-minute data), measured-wind law
        if g is not None and "phys_measured" in g:                          # IL-183: the region's own law (g = the assets' gust dict)
            return _gust_physical(g["phys_measured"], g["phys_measured_cap"], ws, doy, hour, g["station"])
        return _gust_physical(GUST_PHYS_MEASURED, GUST_MEASURED_WS_CAP, ws, doy, hour, station)
    ws0 = np.asarray(ws, float)
    w = np.clip(ws0, 0.0, GUST_MEASURED_WS_CAP)
    a, h = 2 * np.pi * doy / 365.25, 2 * np.pi * hour / 24.0
    X = np.stack([np.ones_like(w), w, w ** 2 / 10.0, np.full_like(w, np.sin(a)), np.full_like(w, np.cos(a)), np.full_like(w, np.sin(h)), np.full_like(w, np.cos(h)), np.full_like(w, station)], 1)
    k = np.where(w > 0, ws0 / np.maximum(w, 1e-9), 1.0)                          # above the cap: excess grows with the wind (gust factor held)
    p = np.clip(1.0 / (1.0 + np.exp(-(X @ np.asarray(GUST_MEASURED["p"])))), 1e-4, 1 - 1e-4)
    beta_e = np.exp(np.clip(X @ np.asarray(GUST_MEASURED["lbeta"]), -6, 4))
    med_e = np.maximum(X @ np.asarray(GUST_MEASURED["loc"]) - beta_e * np.log(-np.log(0.5)), 0.05) * k
    L = lambda q: -np.log(-np.log(q))
    beta = med_e / (L(1 - p / 2) - L(1 - p))
    return ws0 - beta * L(1 - p), beta


# RA 1a (New_Plan 28.11 item 8, kit b6_realair_rows): the gap between the grid-box wind (ERA5 / the ensemble) and the wind ONE balloon meets, sd per wind component (m/s) by band of height
# above ground, fitted 2016-20 on kept stations. Adding it moved the 90 % coverage at left-out stations (2022) from 0.83-0.90 to 0.90-0.92 in every band. (band top m, sd); the 10-17 km sd is used above 17 km.
REAL_AIR_GAP = ((11.0, 1.54), (1500.0, 1.63), (3000.0, 1.49), (6000.0, 1.49), (10000.0, 1.83), (np.inf, 1.98))


def real_air_gap(u, v, heights_agl, seed=0):
    """RA 1a: (u, v) + independent N(0, gap^2) per component at each height (kit b6 method). Returns new arrays; the inputs are unchanged.
    shortcut: the noise is independent between heights (the kit checked each level's coverage, not the vertical structure); a correlated gap needs a new fit."""
    z = np.asarray(heights_agl, float)
    sd = np.array([g for _, g in REAL_AIR_GAP])[np.minimum(np.searchsorted([t for t, _ in REAL_AIR_GAP], z, side="right"), len(REAL_AIR_GAP) - 1)]
    rng = np.random.default_rng(seed)
    u, v = np.asarray(u, float), np.asarray(v, float)
    return u + rng.standard_normal(u.shape) * sd, v + rng.standard_normal(v.shape) * sd


ANCHOR_SPREAD = 1.0        # spread factor of the near-ground wind about its median when anchored on ERA5: 1.0 = unchanged (narrowing to 0.8 or 0.6 made the CRPS and the coverage worse, scripts/gw_past_anchor.py)
ANCHOR_TOP_M = 300.0


def _anchor_to_era5(phys, e, weight, nh):
    """Past mode: shift the median of the 10 m u, v samples toward the ERA5 10 m wind (weight 1 = onto it) and scale the spread about the median by ANCHOR_SPREAD, both tapering linearly to nothing at ANCHOR_TOP_M. Returns a copy."""
    z = np.asarray(_core.HEIGHTS, float)
    taper = np.clip(1.0 - (z - z[0]) / (ANCHOR_TOP_M - z[0]), 0.0, 1.0)
    out = phys.copy()
    for off, key in ((0, "u"), (nh, "v")):
        x = out[:, off:off + nh].astype(float)
        med = np.median(x, axis=0, keepdims=True)
        x = med + (x - med) * (1.0 + (ANCHOR_SPREAD - 1.0) * taper)
        x = x + weight * (float(e[key][0]) - float(np.median(out[:, off]))) * taper
        out[:, off:off + nh] = x.astype(phys.dtype)
    return out


STATIONS = [(31.8728, -106.6981), (31.9475, -102.1894)]  # Santa Teresa, Midland: the station index the past-date network was trained with


def _past_phys(A, store, lat, lon, t_utc, n, rng):
    """Past dates: ERA5 profile for that hour + learned balloon-minus-ERA5 residual draws, range-calibrated. -> ((n, 179) physical, ERA5 dict)."""
    e = era5_local.profile(store, lat, lon, t_utc)
    st = int(np.argmin([(lat - a) ** 2 + (lon - b) ** 2 for a, b in STATIONS]))
    a = 2 * np.pi * t_utc.timetuple().tm_yday / 365.25
    hour12 = 1.0 if 6 <= t_utc.hour < 18 else 0.0
    era = np.concatenate([e["u"], e["v"], e["T"], e["RH"]]).astype(np.float32)
    cond = np.concatenate([[st, np.sin(a), np.cos(a), hour12], era]).astype(np.float32)
    if A["manifest"].get("modep_post2022"):                        # F-11 part 2: the network was trained with the post-2022 indicator (1 from 2022 on = the current humidity sensors)
        cond = np.concatenate([cond, [1.0 if t_utc.year >= 2022 else 0.0]]).astype(np.float32)
    groups = int(np.ceil(n / M_CAL))
    res = A["modep"].sample(np.tile(cond, (groups * M_CAL, 1)), rng).reshape(groups, M_CAL, -1)
    x = era[None, None, :] + res
    i = 3 * _core.NH
    x[..., i:i + _core.NH] = np.clip(x[..., i:i + _core.NH], 0, 100)
    x = _cut(_core.calibrate(A["modep_calib"], x, clip=False).reshape(groups * M_CAL, -1), groups, n, rng)[0]
    nh = _core.NH
    sta = A.get("sta")
    if sta is not None:                                            # F-11: where the station correction beat the network on 2021-23 (RH 12-18 km), serve it: a + b ERA5 + a leftover profile of the same group and moisture class
        gid = (st * 4 + (t_utc.month % 12) // 3) * 2 + int(hour12)
        wet = float(e["RH"][(_core.HEIGHTS >= 5000) & (_core.HEIGHTS <= 13000)].mean())
        j = int(wet > sta["cuts"][gid, 0]) + int(wet > sta["cuts"][gid, 1])
        nj = int(sta["n"][gid, j])
        cols = sta["cols"]
        sc = sta["a"][gid] + sta["b"][gid] * era[cols]
        left = sta["pool"][gid, j, (rng.random(n) * nj).astype(np.int64)].astype(np.float64) if nj > 0 else 0.0
        x[:, cols] = np.clip(sc[None, :] + left, 0, 100)
    pool = A.get("sfc_pool")
    if pool is not None:                                           # F-12: surface values = ERA5 + a whole (t2m, sp, rh2m) residual row of the same station x season x launch hour (joint, empirical)
        key = (st * 4 + (t_utc.month % 12) // 3) * 2 + int(hour12)
        rows = pool["res"][pool["key"] == key]
        if len(rows):
            d = rows[rng.integers(0, len(rows), n)]
            sfc = np.stack([e["t2m"] + d[:, 0], e["sp"] + d[:, 1], np.clip(e["rh2m"] + d[:, 2], 0, 100)], 1)
            return np.concatenate([x, sfc], 1).astype(np.float32), e
    t2m = e["t2m"] + (x[:, 2 * nh] - e["T"][0])
    rh2m = np.clip(e["rh2m"] + (x[:, 3 * nh] - e["RH"][0]), 0, 100)
    return np.concatenate([x, t2m[:, None], np.full((n, 1), e["sp"]), rh2m[:, None]], 1).astype(np.float32), e


FORECAST_LEAD = (0.75, 7.5)       # days: the leads mode F was tested at are 1, 3, 5 and 7
FORECAST_SOLAR = (2.0, 20.0)      # hours of local solar time. Was (14, 20): the training cases are all valid at 00 UTC, about 17 h solar (AUTOPILOT F-8a). F-V2 (2026-11-10, scripts/fv2_eval.py on the
                                  # 00Z + 12Z refetch, test year 2022, hour-aware climatology): the shipped mode F has CRPS skill +0.67 / +0.56 / +0.38 / +0.19 at 05 h and +0.74 / +0.60 / +0.40 / +0.21 at 11 h
                                  # (1 / 3 / 5 / 7 d bins) against +0.71 / +0.61 / +0.44 / +0.24 at 17 h, better than raw HRES everywhere; same 3 h margin around the tested hours as before. 23 h (06 UTC) untested.


def _blend_rows(pts, wts, groups, rng):
    """Audit 2026-11-14 (plain bug): grid point of every row, whole blocks of M_CAL rows per point, so that the EXPECTED share of the n rows kept by _cut equals the bilinear weights.
    The old way (largest-remainder counts, blocks in point order, the end of the last block cut) served e.g. 0.97 / 0.03 instead of 0.845 / 0.115 at Spaceport America and always
    shortchanged the last point (the north-east corner). Here: floor(w * groups) blocks each, the leftover blocks go to points with probability equal to their remainders (systematic
    sampling: unbiased, never twice), and the block order is shuffled, so the partial block is a random one."""
    exact = np.asarray(wts, float) * groups
    c = np.floor(exact + 1e-12).astype(int)
    rest = int(groups - c.sum())
    if rest > 0:
        rem = np.clip(exact - c, 0.0, None)
        rem = rem / rem.sum() * rest                                     # sums to `rest`, each <= 1 up to rounding
        pos = rng.random() + np.arange(rest)
        c += np.bincount(np.minimum(np.searchsorted(np.cumsum(rem), pos, "right"), len(c) - 1), minlength=len(c))
    blocks = np.repeat(np.asarray(pts), c)
    return np.repeat(blocks[rng.permutation(len(blocks))], M_CAL)


def _fill_forecast_top(prof):
    """Audit 2026-11-14 (plain bug): over ground above ~2.6 km the top heights (18 km above ground) lie above the highest served level (50 hPa), so the converter left them NaN;
    the network then returned NaN for those heights (or whole rows, when a NaN height is one of its inputs) with no flag. As tempest.profiles.to_heights.fill_top does for the
    climate data: heights above the highest valid one copy its value (u, v, RH constant, T isothermal). Only a gap at the TOP is filled (a NaN below a valid height stays).
    In place on prof; -> the lowest filled height (m above ground), or None if nothing was filled."""
    lowest = None
    for k in ("u", "v", "T", "RH"):
        x = np.asarray(prof[k], float)
        ok = np.isfinite(x)
        if ok.all() or not ok.any():
            continue
        top = int(np.flatnonzero(ok)[-1])
        if top + 1 < len(x) and not ok[top + 1:].any():
            x = x.copy()
            x[top + 1:] = x[top]
            prof[k] = x.astype(np.asarray(prof[k]).dtype)
            h = float(_core.HEIGHTS[top + 1])
            lowest = h if lowest is None else min(lowest, h)
    return lowest


def _forecast_phys(A, lat, lon, p, z_sfc, t_utc, lead, n, rng, fetch, predicted, bias_dir=None, ens=None):
    """Forecast mode: Open-Meteo / IFS fields of that hour -> the 44-height profile -> learned forecast-error draws -> range map -> real error-profile dependence.
    -> ((n, 179) physical, the forecast profile dict, quality flags)."""
    t_hr = (t_utc + timedelta(minutes=30)).replace(minute=0, second=0, microsecond=0)   # nearest forecast hour (14:50 -> 15:00, which may be the next day)
    day = t_hr.strftime("%Y-%m-%d")
    fix = OPTIONS["forecast_grid_elevation"]
    doc = fetch(lat, lon, day) if fetch else openmeteo.fetch(lat, lon, day, elevation=z_sfc if fix else None)   # AU-3: Mode F was trained on grid-height surface fields
    times = list((doc.get("hourly") or {}).get("time") or [])
    key = t_hr.strftime("%Y-%m-%dT%H:00")
    fields = forecast.fields_from_openmeteo(doc, times.index(key) if key in times else int(t_hr.hour))   # audit #32: match the hour by its timestamp (a multi-day or non-GMT response is not indexed by hour of day)
    flag = ["forecast-source:open-meteo-ecmwf_ifs025", f"forecast-lead-days:{lead:.2f}"]
    if fix and doc.get("elevation") is not None and abs(float(doc["elevation"]) - z_sfc) > 5.0:   # a response at another height (a caller's fetch, or the default terrain downscaling): t2m and sp to the grid height, as _core.site_shift does
        dz = z_sfc - float(doc["elevation"])
        fields["sp"] *= float(np.exp(-_core.G0 * dz / (_core.RD * (fields["t2m"] - _core.LAPSE * dz / 2))))
        fields["t2m"] -= _core.LAPSE * dz
        flag.append(f"forecast-surface-values-moved-from-source-height:{float(doc['elevation']):.0f}m")
    state = _bias.find(bias_dir or os.environ.get("TEMPEST_BIAS_DIR"), lat, lon)
    if state is not None:                                          # IL-98 item B: the live feed's recent surface bias at this site (EWMA, gated), subtracted before the profile is built
        dT, dW = _bias.apply_to_fields(fields, state, lead, _hour_utc(t_utc))
        if dT or dW:
            flag.append(f"surface-bias-corrected:dT={dT:+.2f}K,dWS={dW:+.2f}m/s(state-through-{state['updated']})")
    prof = forecast.forecast_profile(fields, z_sfc, A["modef_bl"])
    if OPTIONS["forecast_fill_top"]:
        lo_top = _fill_forecast_top(prof)
        if lo_top is not None:
            flag.append(f"forecast-top-heights-filled-above-{lo_top:.0f}m-agl(above-the-50hPa-level)")
    if min(abs(lead - x) for x in (1, 3, 5, 7)) > 0.6:
        flag.append("lead-between-the-tested-1-3-5-7-day-leads")
    nh = _core.NH
    base = forecast.flat(prof)
    if predicted:
        row = np.concatenate([base, [prof["t2m"], prof["sp"], prof["rh2m"]]]).astype(np.float32)
        return np.tile(row, (n, 1)), prof, flag
    groups = int(np.ceil(n / M_CAL))
    cond = forecast.condition(prof, float(lat), float(lon), z_sfc, t_utc.timetuple().tm_yday, lead, A["modef_coarse"])
    net, cal = A["modef"], A["modef_calib"]
    if ens is not None:                                            # ASK_LATER 21 (opt-in): the caller's 24 IFS-ensemble features -> the ensemble-feature network (CRPS -1.9 to -3.1 % at 1-7 d, 3 seeds, test 2022)
        net, cal, cond = A["modefens"], A["modefens_calib"], np.concatenate([cond, ens])      # ens checked in atmosphere_set
        flag.append("forecast-ifs-ensemble-features")
    res = net.sample(np.tile(cond, (groups * M_CAL, 1)), rng).reshape(groups, M_CAL, -1)
    x = base[None, None, :] + res
    i = 3 * nh
    x[..., i:i + nh] = np.clip(x[..., i:i + nh], 0, 100)
    x = _core.calibrate(cal, x, clip=False)
    tpl = A["modef_tpl"][min((1, 3, 5, 7), key=lambda L: abs(L - lead))]          # real forecast-error profiles of the nearest tested lead
    ranks = np.argsort(np.argsort(tpl[rng.integers(0, len(tpl), (groups, M_CAL))], axis=1), axis=1)
    x = _cut(np.take_along_axis(np.sort(x, axis=1), ranks, axis=1).reshape(groups * M_CAL, -1), groups, n, rng)[0]
    x[:, i:i + nh] = np.clip(x[:, i:i + nh], 0, 100)
    if A.get("modef_ridge") is not None:                          # IL-80: half of the samples (per row, at random) from the per-lead ridge + its own residual pool: CRPS skill +0.005 / +0.005 / +0.007 / +0.015 at 1 / 3 / 5 / 7 d
        r = A["modef_ridge"][min((1, 3, 5, 7), key=lambda L: abs(L - lead))]
        b_in = np.where(np.isfinite(base), base, r["mu"])                 # a level the converter could not fill (below ground, odd input) counts as "average", it must not turn the whole ridge row into NaN
        pred = np.concatenate([(b_in - r["mu"]) / r["sd"], [1.0]]) @ r["W"]
        lin = pred[None, :] + r["res"][rng.integers(0, len(r["res"]), n)].astype(np.float64)
        lin[:, i:i + nh] = np.clip(lin[:, i:i + nh], 0, 100)
        use = rng.random(n) < 0.5
        x[use] = lin[use].astype(x.dtype)
        flag = flag + ["forecast-mixture:network-and-ridge-50-50"]
    t2m = prof["t2m"] + (x[:, 2 * nh] - prof["T"][0])
    rh2m = np.clip(prof["rh2m"] + (x[:, 3 * nh] - prof["RH"][0]), 0, 100)
    return np.concatenate([x, t2m[:, None], np.full((n, 1), prof["sp"]), rh2m[:, None]], 1).astype(np.float32), prof, flag


def atmosphere_set(lat, lon, when, n=1024, predicted=False, seed=0, elevation=None, mode=None, assets=None, now=None, era5_store=None, fetch=None, bias_dir=None, era5_anchor=0.0, ens_features=None):
    """-> (atm dict of arrays with the sample first, info dict). The shared engine behind all four calls.
    ens_features (opt-in, forecast mode only; None = HRES-only as before): the 24 IFS-ensemble values at the place and valid time, in forecast.ENS_FEATURES order (ASK_LATER 21).
    era5_anchor (opt-in, past mode only; 0 = off): weight in 0-1 of re-centring the median of the near-ground wind ensemble on the ERA5 10 m wind, fading out by 300 m (gw_past_anchor.py, 250 hours: speed CRPS -5 % at TCS, -11 % at MAF; not yet confirmed on other seeds or hours)."""
    if assets is None:                                                   # R-7: the asset set that covers the place; none covers it -> the default set answers with its clear refusal
        assets = region_assets(lat, lon, solar_hour=_time(when, lon)[1])   # A24: and, among those, the one trained for this solar hour
    A = _assets(assets)
    if ens_features is not None:                                         # checked here, not in the forecast branch, whose fetch-failure fallback would hide a bad input
        ens_features = forecast.ens_vector(ens_features)
        if A.get("modefens") is None:
            raise ValueError("ens_features given, but these assets have no ensemble mode F network (export with --modef-ens models/modeF_ens.pt)")
    box = dict(lat=(float(A["grid"]["lat"].min()), float(A["grid"]["lat"].max())), lon=(float(A["grid"]["lon"].min()), float(A["grid"]["lon"].max())))   # the assets define the trained area
    if not (box["lat"][0] <= lat <= box["lat"][1] and box["lon"][0] <= lon <= box["lon"][1]):
        raise ValueError(f"({lat}, {lon}) is outside the trained area {box}; asset sets available: {regions()}. Other regions need their own assets (docs/plans/REGION_PLAN.md)")
    rng = np.random.default_rng(seed)
    t_utc, sh = _time(when, lon)
    lo_h, hi_h = A["manifest"].get("solar_hours", [6.0, 21.0])                 # assets exported before 2026-11-07 are the 06-21 h models
    if not lo_h <= sh <= hi_h:
        raise ValueError(f"solar time {sh:.1f} h is outside the trained {lo_h:02.0f}-{hi_h:02.0f} h window")
    store_path = era5_store or era5_local.default_path()
    avail = {"past"} if (store_path and A["modep"] is not None) else set()
    lead = modes.lead_days(t_utc, now)
    why_not = []
    if A["modef"] is not None:
        if not FORECAST_LEAD[0] <= lead <= FORECAST_LEAD[1]:
            why_not.append(f"forecast-mode-lead-outside-{FORECAST_LEAD[0]}-{FORECAST_LEAD[1]}-days")
        if not FORECAST_SOLAR[0] <= sh <= FORECAST_SOLAR[1]:
            why_not.append(f"forecast-mode-only-trained-for-solar-hours-{FORECAST_SOLAR[0]:g}-{FORECAST_SOLAR[1]:g}")
        if not why_not:
            avail.add("forecast")
    used, quality = modes.choose(lead, mode, avail)
    if used == "ai" and "fallback-mode" in quality and why_not and (mode in (None, "recent", "week", "forecast")):
        quality = quality + why_not
    g = A["grid"]
    dlon = (g["lon"] - lon + 180.0) % 360.0 - 180.0
    p = int(np.argmin((g["lat"] - lat) ** 2 + (dlon * np.cos(np.deg2rad(lat))) ** 2))  # nearest grid point (antimeridian- and latitude-safe)
    pts, wts = _core.bilinear(g["lat"], g["lon"], lat, lon)             # the four points around the query and their bilinear weights (F-6)
    elev_grid = float(g["elev"][p])
    elev = float(np.dot(wts, g["elev"][pts])) if elevation is None else float(elevation)   # the site (bilinear grid elevation unless given); the model runs at each point's elevation, then moves to the site
    if used == "past" and predicted:
        quality = quality + ["past-without-model-error-is-the-ERA5-value"]
    if used == "ai":                                                  # the generator extrapolates a straight-line year trend past its training data (2025)
        yb = t_utc.year - 2025
        if yb > 5:
            quality = quality + [f"year-trend-extrapolated-{yb}-years-beyond-the-training-data" + ("-unreliable" if yb > 25 else "")]
    groups = 1 if predicted else int(np.ceil(n / M_CAL))
    total = n if predicted else groups * M_CAL
    drv, drv_note = A["indices"].draws(t_utc, total, rng, expected=predicted)
    if drv_note.startswith("date before the index record"):                # audit D3-002: the climate-driver indices for this date are a stand-in, not the observed values
        quality = quality + ["climate-indices-before-record-stand-in"]
    names = A["net"].names
    # each block of M_CAL atmospheres (one range-map unit) comes from one of the four surrounding grid points, blocks allocated by the bilinear weights: smooth in space and every atmosphere stays whole
    if used == "past" or len(pts) == 1:
        row_pt = np.full(total, pts[int(np.argmax(wts))] if used != "past" else p)
    elif predicted:
        row_pt = rng.choice(pts, size=total, p=wts)
    else:
        row_pt = _blend_rows(pts, wts, groups, rng) if OPTIONS["unbiased_blend"] else np.repeat(np.repeat(pts, _core.allocate(wts, groups, rng)), M_CAL)
    elev_row = g["elev"][row_pt].astype(float)
    cond = _core.feature_matrix(names, g["lat"][row_pt], g["lon"][row_pt], elev_row, elev_row, t_utc.timetuple().tm_yday, sh, t_utc.year, drv[:, 0], drv[:, 3], drv[:, 1], drv[:, 2],
                                gmst=A["indices"].gmst_at(t_utc) if "gmst" in names else None,
                                oni_lag3=A["indices"].oni_lag(t_utc) if "oni_lag3" in names else None)   # audit S6-001
    if used == "past":
        store = era5_local.open_store(store_path)
        if predicted:                                    # no model error: the ERA5 value itself, every sample identical
            _, e = _past_phys(A, store, lat, lon, t_utc, M_CAL, rng)
            phys = np.tile(np.concatenate([e["u"], e["v"], e["T"], e["RH"], [e["t2m"], e["sp"], e["rh2m"]]]).astype(np.float32), (n, 1))
        else:
            phys, e_past = _past_phys(A, store, lat, lon, t_utc, n, rng)
            if era5_anchor:
                phys = _anchor_to_era5(phys, e_past, float(era5_anchor), _core.NH)
        cond = cond[:n] if len(cond) >= n else np.tile(cond[:1], (n, 1))
    elif used == "forecast":
        try:
            phys, fprof, fflags = _forecast_phys(A, lat, lon, p, elev_grid, t_utc, lead, n, rng, fetch, predicted, bias_dir, ens_features)
            state = _bias.find(bias_dir or os.environ.get("TEMPEST_BIAS_DIR"), lat, lon)
            if state is not None and not predicted:                      # IL-101: widen the lowest wind levels to the observed forecast-error spread at the site
                k0 = _bias.widen_wind(phys, state, lead, _hour_utc(t_utc), _core.NH, heights=_core.HEIGHTS)
                if k0 > 1.0:
                    fflags = fflags + [f"wind-widened-to-station-scale:x{k0:.2f}"]
                kt = _bias.widen_temperature(phys, state, lead, _hour_utc(t_utc), _core.NH, heights=_core.HEIGHTS)
                if kt > 1.0:
                    fflags = fflags + [f"temperature-widened-to-station-scale:x{kt:.2f}"]
            quality = quality + fflags
            ep = np.full(n, elev_grid)                                   # audit #14: the forecast profile is the one at grid point p; the w head must see p's inputs, not the bilinear rows'
            cond = _core.feature_matrix(names, np.full(n, g["lat"][p]), np.full(n, g["lon"][p]), ep, ep, t_utc.timetuple().tm_yday, sh, t_utc.year, drv[:n, 0], drv[:n, 3], drv[:n, 1], drv[:n, 2],
                                        gmst=A["indices"].gmst_at(t_utc) if "gmst" in names else None,
                                oni_lag3=A["indices"].oni_lag(t_utc) if "oni_lag3" in names else None)   # audit S6-001
        except Exception as e:  # noqa: BLE001  (network, unexpected response: the climate generator answers, and says so)
            if mode == "forecast":                                          # audit S1-06: an explicit forecast request fails closed, never a silent climatology
                raise RuntimeError(f"mode='forecast' was requested but the forecast failed: {type(e).__name__}: {e}") from e
            used, quality = "ai", ["fallback-mode", f"forecast-fetch-failed:{type(e).__name__}"]
            phys = None
    else:
        phys = None
    if phys is None:
        phys = A["net"].profiles(cond, rng)
        if not predicted:
            phys, cond = _cut(_post_process(A, _core.calibrate(A["calib"], phys.reshape(groups, M_CAL, -1)), t_utc.timetuple().tm_yday, sh, row_pt[::M_CAL], g).reshape(total, -1),
                              groups, n, rng, cond)
    nh = _core.NH
    w_site = None
    if A["head"] is not None:                                         # the vertical-wind head saw grid-elevation inputs: sample BEFORE the site shift
        if A.get("wcalib") is not None and used == "ai" and not predicted:     # F-27: w range map fitted on generated profiles; needs whole blocks of M_CAL atmospheres (padded by cycling the rows)
            pad = np.arange(total) % n
            w_all = A["head"].sample(np.concatenate([cond[pad], phys[pad].astype(np.float32)], 1), rng)
            w_site = _core.calibrate(A["wcalib"], w_all.reshape(groups, M_CAL, -1), clip=False).reshape(total, -1)[:n]
        else:
            w_site = A["head"].sample(np.concatenate([cond, phys.astype(np.float32)], 1), rng)
        if not 6.0 <= sh <= 21.0 and A["manifest"].get("head_source", "whead_clean.pt") in DAY_ONLY_HEADS:   # A24: a head trained on the 06-21 h day file extrapolates at night (manifests before 2026-11-10 carry no head_source: day-trained)
            quality = quality + ["vertical-wind-w-trained-on-solar-06-21-h-only"]
    if OPTIONS["forecast_single_shift"]:                              # AU-2 (plain bug, ON by default; False = old line): only the climate generator ran at each row's own grid point; forecast and past profiles were built once at the grid height
        dz_row = (elev - elev_row[:n]) if used == "ai" else np.full(n, elev - elev_grid)
    else:
        dz_row = (elev - elev_row[:n]) if used != "past" else np.full(n, elev - elev_grid)
    if np.any(dz_row != 0):                                           # temperature, pressure and humidity to the site elevation (standard lapse rate fading with height, hypsometric)
        _core.site_shift(phys, dz_row)
    atm = dict(u=phys[:, :nh], v=phys[:, nh:2 * nh], T=phys[:, 2 * nh:3 * nh], RH=phys[:, 3 * nh:4 * nh], t2m=phys[:, 4 * nh], sp=phys[:, 4 * nh + 1], rh2m=phys[:, 4 * nh + 2])
    th = _core.thermo_column(_core.HEIGHTS, atm["T"], atm["RH"], atm["sp"], t_sfc=atm["t2m"], rh_sfc=atm["rh2m"], z_sfc=elev)
    atm.update(p=th["p"], rho=th["rho"], a=th["a"])
    atm["w"] = w_site
    atm["gust_mu"] = atm["gust_beta"] = None
    if A["gust"] is not None:
        atm["gust_mu"], atm["gust_beta"] = _gust_params(A["gust"], np.hypot(atm["u"][:, 0], atm["v"][:, 0]), t_utc.timetuple().tm_yday, t_utc.hour + t_utc.minute / 60.0, _gust_station(lat, lon))
    src = ("ERA5 + learned balloon correction" if not predicted else "ERA5 value") if used == "past" else ("IFS forecast (Open-Meteo) + learned forecast error" if used == "forecast" else
        "tempest generator (calibrated)" if not predicted else "tempest generator (predicted set, no range map)")
    info = dict(mode=used, source=src, quality=quality,
                valid_utc=str(t_utc), solar_hour=sh, grid_point=p, spatial_blend=dict(points=[int(x) for x in pts], weights=[round(float(x), 4) for x in wts]), elevation_m=elev, grid_elevation_m=elev_grid, indices=drv_note, kind="predicted" if predicted else "uncertainty",
                model=A["manifest"]["model_source"], n=n)
    if "fallback-mode" in quality:
        info["note"] = "the corrected-prediction source for this lead is not available; the climate generator answered"
    return atm, info


def _refresh_w(atm, old_flat, new_flat, chunk=512):
    """IL-133: the coherence step reorders u, v, T, RH but left the vertical wind `w` of the old rows. Give every new row the w of its nearest original atmosphere (standardised u, v, T, RH,
    so w keeps its relation to the horizontal wind of the same sample). No-op when the set carries no w."""
    if atm.get("w") is None:
        return
    sd = np.where(old_flat.std(0) > 0, old_flat.std(0), 1.0)
    P = old_flat / sd
    pp = (P ** 2).sum(1)
    q = new_flat / sd
    idx = np.concatenate([np.argmin(pp[None, :] - 2 * q[i:i + chunk] @ P.T, 1) for i in range(0, len(q), chunk)])
    atm["w"] = np.asarray(atm["w"])[idx]


def atmosphere_sequence(lat, lon, when, offsets=(-3, -2, -1, 0, 1, 2, 3, 4, 5, 6), n=1024, seed=0, assets=None, rho=None, fix_w=True, **kw):
    """Group C1: the same n atmospheres over several hours as ONE coherent sequence. `offsets` are hours relative to `when`; every hour is sampled by `atmosphere_set` (so each hour keeps its own
    calibrated distribution) and the samples are then tied across hours with a Gaussian copula in time (tempest_weather.coherence; lag correlations of ERA5 anomalies by season and column).
    -> (list of atm dicts, one per offset, sample j = the same trajectory in all of them; list of info dicts). Hours outside the served window (manifest solar_hours, 06-21 solar for older assets) raise like a normal query.
    shortcut: forecast-mode hours are tied with the ERA5 climate lag table, not forecast-error lags; flagged in quality, upgrade with a Mode F lag table."""
    own = _assets(assets or region_assets(lat, lon, solar_hour=_time(when, lon)[1]))   # 2026-11-10: the serving region's assets (was always the default set when assets=None)
    A = own if (assets or rho is not None or own.get("coherence") is not None) else _assets(None)   # a region without its own lag table borrows the default one, flagged below
    borrowed = A is not own
    table = rho if rho is not None else A.get("coherence")
    if table is None:
        raise ValueError("these assets carry no lag-correlation table (export with --coherence models/coherence_lagcorr.npz)")
    t0, _ = _time(when, lon)
    sets = []
    for o in offsets:
        t = t0 + timedelta(hours=float(o))
        sets.append(atmosphere_set(lat, lon, t.replace(tzinfo=timezone.utc).isoformat(), n=n, seed=seed + 1000 + _sub_seed(o), assets=assets, **kw))
    season = ((t0.month % 12) // 3)
    nh = _core.NH
    def flat(a):
        return np.concatenate([a["u"], a["v"], a["T"], a["RH"], a["t2m"][:, None], a["sp"][:, None], a["rh2m"][:, None]], 1)
    cols = [flat(a) for a, _ in sets]
    rho_s = np.asarray(table)[season]                                              # (lags, 176)
    sfc = np.stack([rho_s[:, 2 * nh], rho_s[:, 2 * nh], rho_s[:, 3 * nh]], 1)      # t2m and sp follow the 10 m temperature, rh2m the 10 m humidity
    rho_full = np.concatenate([rho_s, sfc], 1)
    kap = A.get("coherence_kappa")
    kap_full = None if kap is None else np.concatenate([kap, [kap[2 * nh], kap[2 * nh], kap[3 * nh]]])
    reg_kw = {}
    cr = A.get("coherence_regime")
    if cr is not None and rho is None:                                             # audit #38: a caller's own rho wins over the regime tables; C3: calm / middle / windy trajectories (terciles of the 0-3 km shear) have somewhat different time correlation
        I3 = int(np.argmin(np.abs(_core.HEIGHTS - 3000)))
        rr = cr["rho"][:, season]                                                  # (3, lags, 176)
        sfc_r = np.stack([rr[:, :, 2 * nh], rr[:, :, 2 * nh], rr[:, :, 3 * nh]], 2)
        reg_kw = dict(rho_regime=np.concatenate([rr, sfc_r], 2),
                      regime_of=lambda x: np.digitize(np.hypot(x[:, I3] - x[:, 0], x[:, nh + I3] - x[:, nh]), cr["edges"]))
    if OPTIONS["coherence_fine_law"] and kap_full is not None:                    # FR-13 R8-S1 (opt-in): the nugget of u and v decorrelates by the lidar law, not at once; T, RH and the surface columns keep the instant re-draw
        D = rho_full.shape[1]
        def _fine(lag_h):
            f = np.broadcast_to(np.eye(lag_h.shape[0])[..., None], lag_h.shape + (D,)).copy()
            w = _coh.fine_rho(_core.HEIGHTS, 60.0 * lag_h)
            f[..., :nh], f[..., nh:2 * nh] = w, w
            return f
        reg_kw["fine"] = _fine
    out = _coh.sequence(cols, list(offsets), rho_full, np.random.default_rng(seed + 7), kap_full, **reg_kw)
    elev = sets[0][1]["elevation_m"]
    T5 = (own.get("post") or {}).get("ur5")
    if OPTIONS["ur5_sequence"] and T5 is not None and all(i["mode"] == "ai" for _, i in sets):   # WD1: climate-mode 10 m wind (speed map, spread, regime chain); 10 m column only
        tts = [(t0 + timedelta(hours=float(o))).replace(tzinfo=None) for o in offsets]
        u5, v5, _ = _ur5.apply(T5, _ur5.nearest(T5, lat, lon), tts, [x[:, 0] for x in out], [x[:, nh] for x in out], np.random.default_rng(seed + 11), anchor=True)
        taper = np.clip(1.0 - (_core.HEIGHTS - _core.HEIGHTS[0]) / (300.0 - _core.HEIGHTS[0]), 0.0, 1.0)   # the 10 m change fades out by 300 m (as Launch site_cal), so 10-50 m shear stays sane
        for x, a, b in zip(out, u5, v5):
            x[:, :nh] += (a - x[:, 0])[:, None] * taper[None, :]
            x[:, nh:2 * nh] += (b - x[:, nh])[:, None] * taper[None, :]
        for _, i in sets:
            i["quality"] = list(i["quality"]) + ["sequence-10m-wind:ur5-wd1"]
    if OPTIONS["coherence_fine_retie"]:                                           # FR-13 0mf variant 2 (ON by default since 2026-12-12, 0o8; False = old behaviour): afternoon re-tie of the fine u, v residual 100-3000 m (validated with coherence_fine_law off)
        if OPTIONS["coherence_fine_law"]:
            raise ValueError("coherence_fine_retie was validated with coherence_fine_law off; switch one of them off")
        rr = np.random.default_rng(seed + 13)
        for c in (slice(0, nh), slice(nh, 2 * nh)):
            for x, y in zip(out, _coh.fine_retie([x[:, c] for x in out], _core.HEIGHTS, offsets, rr)):
                x[:, c] = y
        for _, i in sets:
            i["quality"] = list(i["quality"]) + ["sequence-fine-retie:afternoon-law-sgp-16-18utc"]
    for k, ((atm, info), x) in enumerate(zip(sets, out)):
        if fix_w:
            _refresh_w(atm, cols[k][:, :4 * nh], x[:, :4 * nh])
        atm["u"], atm["v"], atm["T"], atm["RH"] = x[:, :nh], x[:, nh:2 * nh], x[:, 2 * nh:3 * nh], np.clip(x[:, 3 * nh:4 * nh], 0, 100)
        atm["t2m"], atm["sp"], atm["rh2m"] = x[:, 4 * nh], x[:, 4 * nh + 1], np.clip(x[:, 4 * nh + 2], 0, 100)
        th = _core.thermo_column(_core.HEIGHTS, atm["T"], atm["RH"], atm["sp"], t_sfc=atm["t2m"], rh_sfc=atm["rh2m"], z_sfc=elev)
        atm.update(p=th["p"], rho=th["rho"], a=th["a"])
        if atm.get("gust_mu") is not None and own["gust"] is not None:
            tt = datetime.fromisoformat(info["valid_utc"])
            atm["gust_mu"], atm["gust_beta"] = _gust_params(own["gust"], np.hypot(atm["u"][:, 0], atm["v"][:, 0]), tt.timetuple().tm_yday, tt.hour + tt.minute / 60.0, _gust_station(lat, lon))
        info["coherent_sequence_offsets_h"] = list(offsets)
        if borrowed:
            info["quality"] = list(info["quality"]) + ["sequence-coherence:lag-table-borrowed-from-the-default-region"]
        if info["mode"] == "forecast":
            info["quality"] = list(info["quality"]) + ["sequence-coherence:climate-lag-table-not-forecast-error"]
    return [a for a, _ in sets], [i for _, i in sets]


def atmosphere_downrange(lat, lon, when, bearing_deg=90.0, distances_km=(0, 10, 20, 30, 40, 50, 60), n=1024, seed=0, assets=None, fix_w=True, **kw):
    """Group C2: the same n atmospheres at several points along a line from (lat, lon) in direction `bearing_deg` (0 = north, 90 = east), `distances_km` away, as ONE coherent set (sample j is the same
    weather system at every point). Each point is sampled by `atmosphere_set` (own bilinear blend and site elevation), then tied with a Gaussian copula in distance (lag table of ERA5 anomalies by
    distance and season, with the nugget kappa of the time table: ERA5 is smoother than the real atmosphere). Every point must lie inside the trained box.
    -> (list of atm dicts, list of info dicts) in the order of `distances_km`."""
    own = _assets(assets or region_assets(lat, lon, solar_hour=_time(when, lon)[1]))   # 2026-11-10: the serving region's assets (was always the default set when assets=None)
    A = own if (assets or own.get("coherence_dist") is not None) else _assets(None)    # a region without its own distance table borrows the default one, flagged below
    borrowed = A is not own
    if A.get("coherence_dist") is None:
        raise ValueError("these assets carry no distance-correlation table (export with --coherence-dist models/coherence_distcorr.npz)")
    t_utc, _ = _time(when, lon)
    th_, nh = np.radians(bearing_deg), _core.NH
    sets = []
    for d in distances_km:
        la = lat + d * np.cos(th_) / 111.0
        lo = lon + d * np.sin(th_) / (111.0 * np.cos(np.radians(lat)))
        sets.append(atmosphere_set(la, lo, t_utc.replace(tzinfo=timezone.utc).isoformat(), n=n, seed=seed + 2000 + _sub_seed(d), assets=assets, **kw))   # one UTC instant for every point (a naive local `when` was re-read at each point's own longitude)
    season = (t_utc.month % 12) // 3
    flat = lambda a: np.concatenate([a["u"], a["v"], a["T"], a["RH"], a["t2m"][:, None], a["sp"][:, None], a["rh2m"][:, None]], 1)
    rho = A["coherence_dist"]["rho"][season]
    rho = np.nan_to_num(rho, nan=1.0)
    rho_full = np.concatenate([rho, np.stack([rho[:, 2 * nh], rho[:, 2 * nh], rho[:, 3 * nh]], 1)], 1)
    kap = A.get("coherence_kappa")
    kap_full = None if kap is None else np.concatenate([kap, [kap[2 * nh], kap[2 * nh], kap[3 * nh]]])
    cols = [flat(a) for a, _ in sets]
    out = _coh.sequence(cols, list(distances_km), rho_full, np.random.default_rng(seed + 9), kap_full, rho_x=A["coherence_dist"]["km"])
    for k, ((atm, info), x) in enumerate(zip(sets, out)):
        if fix_w:
            _refresh_w(atm, cols[k][:, :4 * nh], x[:, :4 * nh])
        atm["u"], atm["v"], atm["T"], atm["RH"] = x[:, :nh], x[:, nh:2 * nh], x[:, 2 * nh:3 * nh], np.clip(x[:, 3 * nh:4 * nh], 0, 100)
        atm["t2m"], atm["sp"], atm["rh2m"] = x[:, 4 * nh], x[:, 4 * nh + 1], np.clip(x[:, 4 * nh + 2], 0, 100)
        th = _core.thermo_column(_core.HEIGHTS, atm["T"], atm["RH"], atm["sp"], t_sfc=atm["t2m"], rh_sfc=atm["rh2m"], z_sfc=info["elevation_m"])
        atm.update(p=th["p"], rho=th["rho"], a=th["a"])
        if atm.get("gust_mu") is not None and own["gust"] is not None:
            atm["gust_mu"], atm["gust_beta"] = _gust_params(own["gust"], np.hypot(atm["u"][:, 0], atm["v"][:, 0]), t_utc.timetuple().tm_yday, t_utc.hour + t_utc.minute / 60.0, _gust_station(lat, lon))
        info["coherent_downrange_km"] = list(distances_km)
        if borrowed:
            info["quality"] = list(info["quality"]) + ["downrange-coherence:distance-table-borrowed-from-the-default-region"]
    return [a for a, _ in sets], [i for _, i in sets]


def _need(variables):
    if isinstance(variables, str):
        variables = [variables]
    return list(variables)


def values(lat, lon, when, variables, mode=None, n=1024, seed=0, **kw):
    """Best estimate of each requested variable (median across the atmospheres; wind direction from the vector median). Returns an ordered dict."""
    names = _need(variables)
    atm, info = atmosphere_set(lat, lon, when, n, False, seed, mode=mode, **kw)
    ev = registry.evaluate(atm, [v for v in names if not v.startswith("wind_dir@")], np.random.default_rng(seed + 1))
    out = {}
    for v in names:
        if not v.startswith("wind_dir@"):
            out[v] = float(np.median(ev[v]))
        else:
            z = v.split("@")[1]
            e = registry.evaluate(atm, [f"u@{z}", f"v@{z}"])
            out[v] = float(np.degrees(np.arctan2(-np.median(e[f"u@{z}"]), -np.median(e[f"v@{z}"]))) % 360.0)
    return dict(values=out, units={v: registry.units_of(v) for v in names}, **{k: info[k] for k in ("mode", "source", "quality", "valid_utc")})


def _set_for(lat, lon, when, setting, n, seed, mode, kw):
    if setting not in (0, 1, 2, 3):
        raise ValueError("setting must be 0, 1, 2 or 3")
    return atmosphere_set(lat, lon, when, n, predicted=setting in (1, 3), seed=seed, mode=mode, **kw)


def distribution(lat, lon, when, variables, setting=0, n=1024, seed=0, mode=None, samples=False, **kw):
    """One description per variable: {"type", "params", "units", "note"[, "samples"]}. Standard types for settings 0/1, empirical tables for 2/3."""
    names = _need(variables)
    atm, info = _set_for(lat, lon, when, setting, n, seed, mode, kw)
    ev = registry.evaluate(atm, names, np.random.default_rng(seed + 1))
    out = {}
    for v in names:
        u_ = registry.units_of(v)
        sup = "real" if u_ in ("degC", "degF") else None              # 2026-11-10: degrees C / F have no natural zero, so never a positive-only family (Weibull, lognormal) because one sample happens to be all above 0 (summer afternoons); other variables as before
        spec = distributions.describe(ev[v], setting in (0, 1), support=sup, units=u_)
        if samples:
            spec["samples"] = ev[v]
        out[v] = spec
    return dict(variables=out, setting=setting, **{k: info[k] for k in ("mode", "source", "quality", "valid_utc", "kind", "indices")})


def couple(lat, lon, when, variables, method="whole_sample", setting=0, n=1024, seed=0, mode=None, **kw):
    """A coupling object over the requested variables (draw(k) -> (indices, rows), spec()). `whole_sample` rows are real atmospheres from one set."""
    names = _need(variables)
    if method == "gaussian_copula" and any(v.startswith("wind_dir@") for v in names):
        raise ValueError("wind_dir is a circular angle (1 and 359 degrees are neighbours) and cannot enter a Gaussian copula; ask for u@z and v@z (and derive the direction) "
                         "or use method='whole_sample'")
    atm, info = _set_for(lat, lon, when, setting, n, seed, mode, kw)
    ev = registry.evaluate(atm, names, np.random.default_rng(seed + 1))
    table = np.stack([ev[v] for v in names], 1)
    marg = [distributions.describe(table[:, j], setting in (0, 1), support="real" if registry.units_of(v) in ("degC", "degF") else None, units=registry.units_of(v)) for j, v in enumerate(names)]   # audit #38: as distribution() if method == "gaussian_copula" else None
    key = registry.evaluate(atm, ["mean_wind@10-3000"])["mean_wind@10-3000"]
    c = coupling.make(method, names, table, marg, key=key)
    c.info = {k: info[k] for k in ("mode", "source", "quality", "valid_utc", "kind")}
    return c


def atmosphere(lat, lon, when, percentiles=(15, 50, 85), extras=(), n=1024, seed=0, mode=None, score_fn=None, **kw):
    """Single-value simulator inputs at each percentile of the worst-to-best order of the day's atmospheres (0 = worst, 100 = best). -> list of dicts
    (see outputs.inputs_from_values) each with meta: percentile, flight_score, sample index, mode, source, quality."""
    atm, info = atmosphere_set(lat, lon, when, n, False, seed, mode=mode, **kw)
    score = (score_fn or ranking.flight_score)(atm)
    ev = registry.evaluate(atm, ["wind_speed@100", "u@100", "v@100", *extras], np.random.default_rng(seed + 1), score_fn=score_fn)
    out = []
    for pc in percentiles:
        i = ranking.pick(score, pc)
        g = _core.HEIGHTS
        d = outputs.inputs_from_values(lat, lon, info["elevation_m"], atm["t2m"][i], atm["sp"][i], np.clip(atm["rh2m"][i], 0, 100) / 100.0, ev["u@100"][i], ev["v@100"][i],
                                       extras={k: ev[k][i] for k in extras},
                                       meta=dict(percentile=pc, flight_score=float(score[i]), sample=i, **{k: info[k] for k in ("mode", "source", "quality", "valid_utc", "indices")}))
        out.append(d)
    return out
