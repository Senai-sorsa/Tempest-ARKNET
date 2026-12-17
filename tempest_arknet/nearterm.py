"""Near-term sources for tempest_arknet: the live ensemble forecast (today, the last days, up to 16 days ahead)
and the latest station report (METAR) for same-day runs.

    atm, info = ensemble_set(lat, lon, elev_m, t_utc, n=200, seed=1)    # same dict layout as tempest_weather.api.atmosphere_set
    atm, info = apply_latest_metar(atm, info, lat, lon, elev_m, t_utc)  # ground wind / temperature moved toward the newest nearby report

Ensemble: Open-Meteo's ECMWF IFS ENS (51 members) and Google WeatherNext 2 (64 members), the same feed as
tempest.ops.logger, converted to the 44 Tempest heights by tempest.nearterm.ensemble.to_profiles. These are the raw
members: no Tempest correction is applied (that only exists for the IFS run at 0.75-7.5 days, Tempest's mode F).
Outside the regional (NM/TX) area, auto mode now answers -0.5..10.5 days with the global corrected forecast instead
(tempest.output.global_forecast, routing R9 in api._atmospheres); these raw members are its flagged fallback.
Each download is cached for its 6-hour model cycle. If a fetch fails, the newest cached download for the place is used
and flagged with its age ("the most recent forecast").
"""
import gzip
import json
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from tempest.nearterm import ensemble as _ens
from tempest.ops import logger as _log
from tempest_weather import _core

PAST_DAYS = 3                      # the ensemble response starts this many days back, so today's earlier hours are served too
FORECAST_DAYS = 16
CACHE = Path(tempfile.gettempdir()) / "tempest_arknet_cache"
OBS_MAX_AGE_H = 6.0                # a METAR older than this (relative to the launch time) is not used
OBS_TOP_M = 300.0                  # the observation's effect fades to zero by this height above ground (as Tempest's HRRR anchor)
SOURCE = "ECMWF IFS ENS + Google WeatherNext 2 (Open-Meteo), raw members"


def _key(lat, lon, elev_m, model):
    return f"{lat:.3f}_{lon:.3f}_{elev_m:.0f}_{model}"


def _slot(now):
    return f"{now:%Y%m%d}_{now.hour // 6 * 6:02d}z"


def _download(lat, lon, elev_m, model, now):
    """-> (doc, note). Cached per 6 h cycle; a failed fetch falls back to the newest cached copy for this place."""
    CACHE.mkdir(parents=True, exist_ok=True)
    key = _key(lat, lon, elev_m, model)
    path = CACHE / f"{key}_{_slot(now)}.json.gz"
    if path.exists():
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return json.load(f), None
    url = _log.request_url(dict(lat=lat, lon=lon), model, days=FORECAST_DAYS) + f"&past_days={PAST_DAYS}&elevation={elev_m:.0f}"
    try:
        doc = json.loads(_log.fetch(url, tries=2, timeout=120))
        if "hourly" not in doc:
            raise RuntimeError(f"no hourly block: {str(doc)[:200]}")
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")   # audit S1-14: a unique temp file, so two workers refreshing one cache cannot collide
        with open(fd, "wb") as raw, gzip.open(raw, "wt", encoding="utf-8") as f:
            json.dump(doc, f)
        Path(tmp).replace(path)
        return doc, None
    except Exception as e:  # noqa: BLE001  (network or bad response: use the most recent forecast we have)
        old = sorted(CACHE.glob(f"{key}_*.json.gz"))
        if not old:
            raise RuntimeError(f"{model}: fetch failed ({type(e).__name__}: {e}) and no earlier download is cached") from e
        with gzip.open(old[-1], "rt", encoding="utf-8") as f:
            return json.load(f), f"{model}-fetch-failed-using-cached-run-{old[-1].stem.split('_', 4)[-1].replace('.json', '')}"


def _fill_top(x):
    """Heights above the highest valid level copy it (as tempest_weather.api._fill_forecast_top). x: (M, 44)."""
    x = x.copy()
    for row in x:
        ok = np.isfinite(row)
        if ok.any() and not ok.all():
            top = int(np.flatnonzero(ok)[-1])
            row[top + 1:] = row[top]
    return x


def _at_time(prof, t_utc):
    """(M, T, ...) arrays -> (M, ...) linearly interpolated to t_utc (naive UTC). None if t is outside the response."""
    times = prof["time"].astype("datetime64[s]").astype(np.int64)
    ts = np.datetime64(t_utc.replace(tzinfo=None), "s").astype(np.int64)
    if not times[0] <= ts <= times[-1]:
        return None
    i = max(min(int(np.searchsorted(times, ts, "right")) - 1, len(times) - 2), 0)
    if len(times) == 1:                                                 # audit AUD-018: one time step gave 0/0 = NaN
        return {k: prof[k][:, 0].astype(np.float64) for k in ("u", "v", "T", "RH", "t2m", "sp", "rh2m")}
    gap = times[i + 1] - times[i]
    w = (ts - times[i]) / gap if gap else 0.0
    return {k: (1 - w) * prof[k][:, i].astype(np.float64) + w * prof[k][:, i + 1].astype(np.float64)
            for k in ("u", "v", "T", "RH", "t2m", "sp", "rh2m")}


def ensemble_set(lat, lon, elev_m, t_utc, n, seed=0, now=None, models=None):
    """n atmospheres from the pooled live ensemble members at t_utc (aware or naive UTC datetime). -> (atm, info) as atmosphere_set.
    With n above the member count, members repeat evenly (no new information); flagged."""
    now = now or datetime.now(timezone.utc)
    t_utc = t_utc.astimezone(timezone.utc) if t_utc.tzinfo else t_utc.replace(tzinfo=timezone.utc)
    models = list(models or _log.MODELS)
    with ThreadPoolExecutor(len(models)) as ex:
        docs = list(ex.map(lambda m: _download(lat, lon, elev_m, m, now), models))
    parts, flags, used = [], [], []
    for m, (doc, note) in zip(models, docs):
        if note:
            flags.append(note)
        x = _at_time(_ens.to_profiles(doc, elevation=elev_m), t_utc)
        if x is None:
            flags.append(f"{m}-does-not-cover-the-time")
            continue
        for k in ("u", "v", "T", "RH"):
            x[k] = _fill_top(x[k])
        good = np.all([np.isfinite(x[k]).all(axis=-1) if x[k].ndim == 2 else np.isfinite(x[k]) for k in x], axis=0)
        if not good.any():
            flags.append(f"{m}-no-data-at-the-time")
            continue
        parts.append({k: v[good] for k, v in x.items()})
        used.append(f"{m}:{int(good.sum())}")
    if not parts:
        raise LookupError(f"no ensemble member covers {t_utc:%Y-%m-%d %H:%M} UTC ({', '.join(flags)}); "
                          f"the ensemble runs from {PAST_DAYS} days back to about {FORECAST_DAYS - 1} days ahead")
    pool = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    m = len(pool["t2m"])
    rng = np.random.default_rng(seed)
    rows = np.concatenate([rng.permutation(m) for _ in range(-(-n // m))])[:n]   # every member once before any repeats
    if n > m:
        flags.append(f"n-{n}-above-the-{m}-members:members-repeat")
    atm = {k: v[rows] for k, v in pool.items()}
    th = _core.thermo_column(_core.HEIGHTS, atm["T"], atm["RH"], atm["sp"], t_sfc=atm["t2m"], rh_sfc=atm["rh2m"], z_sfc=elev_m)
    atm.update(p=th["p"], rho=th["rho"], a=th["a"], w=None, gust_mu=None, gust_beta=None)
    lead = (t_utc - now).total_seconds() / 86400.0
    info = dict(mode="ensemble", source=SOURCE, n=n, valid_utc=str(t_utc.replace(tzinfo=None)), members=m,
                quality=["raw-ensemble-no-tempest-correction", f"members:{'+'.join(used)}", f"lead-days:{lead:.2f}", *flags])
    return atm, info


def apply_latest_metar(atm, info, lat, lon, elev_m, t_utc, now=None, fetch=None):
    """Move the ground wind and temperature of every atmosphere toward the newest usable METAR of the nearest stations
    (tempest_weather_v2.obs: Tempest's station list for southern NM / west TX, its fitted age / distance / height gains).
    Gaussian update with gain g: the median moves g of the way to the report and the spread about it shrinks by sqrt(1 - g),
    fading out by OBS_TOP_M above ground. -> (atm, info); unchanged (with a note) if no report is usable."""
    from tempest_weather_v2 import obs as O
    now = now or datetime.now(timezone.utc)
    t_utc = t_utc.astimezone(timezone.utc) if t_utc.tzinfo else t_utc.replace(tzinfo=timezone.utc)
    stop = min(t_utc, now)
    info = dict(info, quality=list(info.get("quality", [])))
    near = O.nearest(lat, lon, k=3, max_km=150.0)
    if not near:
        info["quality"].append("no-metar-station-within-150km")
        return atm, info
    for sid, dist, el in near:
        try:
            t_rep, rep = O.latest_report(sid, stop, hours=OBS_MAX_AGE_H, fetch=fetch)
        except Exception:  # noqa: BLE001  (network: try the next station)
            continue
        if rep is None or rep.wind_speed_ms is None or (rep.wind_speed_ms > 0 and (rep.wind_from_deg is None or rep.variable)):
            continue
        age = (t_utc - t_rep).total_seconds() / 3600.0
        if age > OBS_MAX_AGE_H:
            continue
        sh = float(info.get("solar_hour", (t_utc.hour + t_utc.minute / 60 + lon / 15.0) % 24))
        g = O.effective_gain(age, dist, el - elev_m, O.night_weight(sh))
        atm = dict(atm)
        z = np.asarray(_core.HEIGHTS, float)
        taper = np.clip(1.0 - (z - z[0]) / (OBS_TOP_M - z[0]), 0.0, 1.0)
        d = np.radians(rep.wind_from_deg or 0.0)
        target = {"u": -rep.wind_speed_ms * np.sin(d), "v": -rep.wind_speed_ms * np.cos(d)}
        if rep.temp_c is not None:
            dz = el - elev_m                                      # the station's temperature moved to the pad height (standard lapse rate)
            target["t2m"] = rep.temp_c + 273.15 + _core.LAPSE * dz
        shrink = np.sqrt(1.0 - min(g, 0.999))            # shortcut: the temperature uses the wind's gain (obs.py fits wind only); fit a temperature gain if it matters
        for k in ("u", "v"):
            x = np.asarray(atm[k], float)
            med = np.median(x, axis=0, keepdims=True)
            x = med + (x - med) * (1.0 + (shrink - 1.0) * taper) + g * (target[k] - med[:, :1]) * taper
            atm[k] = x
        if "t2m" in target:
            t2 = np.asarray(atm["t2m"], float)
            shift = g * (target["t2m"] - np.median(t2))
            atm["t2m"] = t2 + shift                               # temperature shift only (no spread change), fading out by OBS_TOP_M
            atm["T"] = np.asarray(atm["T"], float) + shift * taper
            th = _core.thermo_column(_core.HEIGHTS, atm["T"], atm["RH"], atm["sp"], t_sfc=atm["t2m"], rh_sfc=atm["rh2m"], z_sfc=elev_m)
            atm.update(p=th["p"], rho=th["rho"], a=th["a"])
        info["quality"].append(f"metar-{sid}-{t_rep:%d%H%MZ}-{dist:.0f}km-age-{age:.1f}h-gain-{g:.2f}")
        info["observation"] = dict(station=sid, time_utc=str(t_rep), distance_km=round(dist, 1), age_h=round(age, 2), gain=round(g, 3),
                                   wind_ms=rep.wind_speed_ms, wind_from_deg=rep.wind_from_deg, temp_c=rep.temp_c)
        return atm, info
    info["quality"].append(f"no-usable-metar-in-{OBS_MAX_AGE_H:g}h-from-{'/'.join(s for s, _, _ in near)}")
    return atm, info
