# tempest_arknet — launch-site weather from Tempest-ARKNET

Mean atmosphere, standard deviations and Monte Carlo atmospheres above a launch
site at a given local time. Same interface, command line and CSV files as the
`earthgram` tool in `dynamics/tools/weather/earthgram`. The engine is Tempest-ARKNET
(`tempest_weather.api.atmosphere_set`), not NASA Earth-GRAM.

**Model release: Tempest 1.001 "Initial Tempest"** (`tempest_arknet.MODEL_VERSION`): the regional models plus the 0–18 km global
generator `models/global/bundle_v3`, as compared with Earth-GRAM 2016. The 0–80 km rebuild (`docs/plans/REBUILD_PLAN.md`) will be Tempest 2.

## Setup

- This folder sits in the Tempest-ARKNET repo, next to `tempest_weather/` and its
  `assets*/` folders (the trained models). Nothing else to install: `uv sync` once.
- Tempest's own models answer only the trained regions: **NM/TX 31–34 N, 108–101 W** and
  **Denver 38–40 N, 106–104 W**. The live ensemble (3 days back to 15 days ahead) works
  anywhere, since it is raw ECMWF / WeatherNext 2 output. Outside the regions and the
  0–10 day forecast range, auto mode answers like earthgram, with a climatology: the global
  climate generator (`models/global/bundle_v3`) at the site elevation. It is flagged
  `global-climate-outside-regional-area`, and its unseen-place gate (G4) failed. A forced
  regional `mode=` outside the regions still raises an error.
- The ensemble and METAR need network. Downloads are cached per 6 h model cycle in
  `%TEMP%/tempest_arknet_cache`, and if a fetch fails, the newest cached forecast for the
  place is used (flagged with its run time).

## Use

```python
import tempest_arknet as ta     # run from the Tempest-ARKNET folder

site = ta.LaunchSite("West TX", lat=31.024, lon=-103.6616, elev_m=900)

prof = ta.profile(site, "2026-06-15 13:00", tz="America/Chicago", step_m=250)
prof.mean           # alt_m, temp, p, rho, u, v, rh (+ _sd for each), speed, speed_sd, sos, dir_from, w, w_sd
prof.info           # mode (ensemble / forecast / past / ai), source, quality flags, observation
prof.sigma(-3)      # mean - 3 sd for each quantity (a quick bounding case)
prof.at(3000)       # mean, interpolated to 3000 m MSL

mc = ta.monte_carlo(site, "2026-06-15 13:00", tz="America/Chicago", n=500, seed=1234)
mc.runs             # run, alt_m, temp, p, rho, u, v, speed, dir_from, w, w_sd, sos, rh
mc.run_profile(17)  # one atmosphere, e.g. for one dispersion sim
mc.percentiles([5, 50, 95])   # alt_m, temp_p5, temp_p50, temp_p95, ...

ta.launch_window(site, "2026-06-15", "America/Chicago", hours=range(9, 18))

ta.set_speed_of_sound("variable")   # opt-in: sos from moist cp/cv(T) (variable gamma, <= 0.2 % change); "fixed" (gamma 1.4) is the default; applies to all later calls
ta.openrocket_wind_csv(prof.mean, "wind.csv")
```

Command line (from the Tempest-ARKNET folder, with its `.venv` active):

```bash
python -m tempest_arknet -h
python -m tempest_arknet --lat 31.024 --lon -103.6616 --elev 900 --time "2026-06-15 13:00" --tz America/Chicago
python -m tempest_arknet ... --csv table.csv            # the printed table as a CSV
python -m tempest_arknet ... --mc 500 --out results     # mean_profile, openrocket_wind, monte_carlo_runs, percentiles CSVs
python -m tempest_arknet ... --mode ensemble --obs on   # force the live ensemble and the latest METAR
```

## Global mode (anywhere on Earth, G5 bundle)

The global model answers for any place, with the checks G4 found necessary: an area-of-applicability
flag (inside / near / outside the training inputs) and a per-band blend toward the 2 deg climatology
that grows to 1 outside it. It needs `models/global/bundle_v3` and `data/raw/era5_static` (copy them
from the cluster). Output: 179 columns (u, v, T, RH per height above the ground, then t2m, sp, rh2m),
no forecast or observations; climate indices are records through 2025-12, a ridge forecast after that.
G4 is a documented FAIL (some held-out regions remain below climatology).

**What the heights mean.** Without `elevation` the 44 heights are above the 0.25 deg ERA5 grid ground at the
nearest grid point (`info["ground_m"]`), which can be hundreds of metres off a coastal or island site
(Tenerife: grid 805 m, station 117 m). With `elevation` (m above MSL) they are above the site: the finished
samples are shifted after the model (the model never sees the site elevation; the draws are the same).
The default shift (`"reindex"`) reads each sample's temperature and humidity at the same altitude above
sea level, so a site 690 m under the grid gets the air the model put 690 m lower; winds stay as the model
gave them. `GlobalAtmosphere.sample(..., site_shift=...)` also takes `"reindex_all"` (winds re-read too) and
`"fade1500"` (the regional tool's rule: only the lowest ~1.5 km of T move).
`elevation=None` gives exactly today's output.

| info key | Meaning |
|---|---|
| `ground_m` | grid orography (unchanged) |
| `elevation_m` | the site elevation used, or None |
| `grid_elevation_m` | same as `ground_m` (name as in the regional tool) |
| `dz_m` | elevation − grid (positive = site above grid), None without elevation |
| `heights_above` | `"grid"` or `"site"` |
| `site_shift` | the shift method applied, None when nothing was shifted |
| `site_shift_note` | only when \|dz\| > 1000 m: the shift is an extrapolation there |

```python
df, info = ta.global_atmosphere(-75, 0, "2027-01-15 12:00", tz="UTC", n=199)   # info: aoa, aoa_r, blend_w, drivers
df, info = ta.global_atmosphere(28.32, -16.38, "2025-03-01 12:00", tz="UTC", elevation=117)  # heights above the site
```
```bash
python -m tempest_arknet global --lat -75 --lon 0 --when "2027-01-15 12:00" --n 199 --out g.npz   # time in UTC
python -m tempest_arknet global --lat 28.32 --lon -16.38 --when "2025-03-01 12:00" --elevation 117 --out tenerife.npz
```

### Global corrected forecast, 0–10 days (`mode=`; bundle `models/global/modeF_v1`)

A small network corrects the live ECMWF IFS forecast (Open-Meteo `ecmwf_ifs025`) toward ERA5 at any place, leads
0–240 h, and draws correlated samples (copula per lead bin). Same 179 columns, heights above the grid ground.
Validated on 2021, confirmed once on 2022 (fit gate: **pass**): skill vs the bias-corrected forecast u 8–16 %, v 7–19 %,
T 9–15 %, RH 20–30 % (days 1–10); never significantly worse than the climate generator; beats the bias correction against 44 IGRA
balloon stations overall, u/v/T 4–12 % (days 0–3 at 1–12 km some cells are 1–2 % worse). Details:
`docs/agent/handovers/PROGRESS_2026-12-01_global_modeF.md`.

| `mode` | Answer |
|---|---|
| `"climate"` (default) | the climate generator, exactly as before |
| `"forecast"` | the corrected forecast, or an error (lead outside 0–240 h, fetch failed and no cache) |
| `"auto"` | the corrected forecast when it answers, else the climate generator with the reason in `info["quality"]` |

`elevation=` works here too: the forecast samples get the same site shift (`reindex`) from the forecast's `ground_m`,
with the same info keys. It was chosen and scored on the climate generator only, so a shifted forecast carries
`"site-shift-unscored-on-forecast"` in `info["quality"]`.
```python
df, info = ta.global_atmosphere(67.89, 21.1, "2026-12-03 12:00", tz="UTC", mode="auto")
```
From lead day 4 on, the members carry balloon-like small-scale wind and temperature (checked on 2022 balloons, days 4-10: wind
shear error 0-12 km 18 % lower, 0-18 km 38 % lower; mean wind 2-6 km .3 % worse). `info["quality"]` then has a `modeF-ties-...` flag.
It needs the table file `<bundle>_ties.npz` beside the bundle; without it a warning is given and the members stay smooth, as they are
on days 0-3. Off: `tempest_arknet.api.FORECAST_ROUGH = False`.
Several places in one forecast run: row `k` of every table is the same state of the air (`tied=False`: separate noise at each place).
```python
dfs, infos = ta.global_atmosphere_places([67.89, 68.4], [21.1, 22.5], "2026-12-03 12:00", tz="UTC")
```
```bash
python -m tempest_arknet global --mode auto --lat 67.89 --lon 21.1 --when "2026-12-03 12:00" --n 199 --out kiruna.npz
```

## Where the numbers come from (`--mode auto`, by lead time from now)

| Launch time | Source (`info["mode"]`) |
|---|---|
| older than 3 days | ERA5 + balloon correction (`past`, needs a local ERA5 store), else climate (`ai`) |
| 3 days ago → 0.75 days ahead (incl. today) | live ensemble, 115 members (`ensemble`) |
| 0.75 → 7.5 days ahead, solar 02–20 h | Tempest's corrected IFS forecast (`forecast`); if it declines, the ensemble |
| 7.5 → 15 days ahead | live ensemble (`ensemble`) |
| beyond 15 days | Tempest climate generator (`ai`) |

**Outside the regional area (R9, decided 2026-12-01 because the global gate passed):** `profile`, `monte_carlo` and
`launch_window` in auto mode use the global corrected forecast for launches −0.5 to 10 days ahead
(`info["mode"] = "forecast"`, flag `global-corrector-outside-regional-area`; samples moved from the grid ground
to the site elevation, flag `site-shift-dz:<m>`). If it fails, the live raw ensemble answers, flagged
`global-forecast-unavailable:...`. `global_forecast=False` turns this off (the old behaviour); the default is on
only while `models/global/modeF_v1/gates.json` says `"pass"`. Inside the NM/TX area nothing changed.

`--obs auto` (the default) applies the newest METAR within 150 km and 6 h when the launch
is in the past or at most 6 h ahead. It moves the ground wind and temperature toward the
report, using Tempest's fitted gain for age, distance and height, and fades out by 300 m. The
station list (`tempest_weather_v2/obs.py`) covers southern NM / west TX only, so elsewhere
it adds the flag `no-metar-station-within-150km`.

A profile (1024 atmospheres) or 500 Monte Carlo atmospheres take about 5 s.
Example plot: `python tempest_arknet/examples/plot_monte_carlo.py`.

## Differences from earthgram

- **Top altitude:** `--top` defaults to 30 km like earthgram (max 86 km). The models stop
  18 km above the ground. Above that, temperature follows the 1976 standard atmosphere's
  shape from each run's top value, pressure and density are integrated hydrostatically, and
  the wind is held. This is flagged in `info` and printed as a note, and it is not model output.
  Python only, opt-in: `profile(..., extension="balloon")` instead uses an extension trained on
  balloon soundings from 19 to 34 km above the ground. It is far better than the standard one
  (for example, temperature CRPS is 28–82 % lower), but it failed its release gate: 19–22 km
  temperature inherits a +1.3 K warm bias from the model top (cov90 0.79). It is flagged
  `strat-extension-gate:fail`. Details are in `docs/results/GLOBAL_STRAT_EXT.md`.
- **Mean and sd** are statistics of `n` sampled atmospheres (`--n`, default 1024),
  not a separate climatology table. With `--mc`, the mean is that of the runs.
- **Source depends on the date** (table above, printed under the header). `--mode` forces
  one. Earth-GRAM is always monthly climatology.
- **Ensemble members are raw**, with no Tempest correction, and there are only 115 of them.
  A larger `--n` repeats members (flagged). Near the analysis time their spread is small,
  probably smaller than the real error. They carry no vertical wind, so `w` / `w_sd` are NaN.
- **Extra columns:** relative humidity `rh` (%), `speed` / `dir_from` in each run, `w` and
  `w_sd` in the mean as well.
- **Ground row:** 2 m temperature and humidity and surface pressure; the wind below
  the lowest model height (10 m) is the 10 m wind.
- **No GRAM inputs:** `mode=` and `obs=` pick the source. Other keywords go to
  `atmosphere_set` (`era5_store=`, `assets=`, `predicted=`, `now=`).

## What the numbers mean

- **Units:** SI. Altitude in m above MSL; u is toward east, v toward north; `dir_from`
  is the direction the wind blows from, in degrees clockwise from north.
- **Time:** local time with `--tz` (IANA name), converted to UTC before Tempest sees it.
- **Monte Carlo:** each run is a whole, vertically coherent atmosphere drawn by
  Tempest (no separate perturbation model). `sigma(k)` shifts every quantity
  independently and is not a physically consistent atmosphere.
- **Between model heights** (44 heights, 10 m–18 km above ground) values are linear,
  pressure and density log-linear.

## Tests

```bash
python tempest_arknet/tests/test_tempest_arknet.py
```

The offline tests use a synthetic sample set. The live tests run Tempest and are
skipped when no asset set is present. The repo's `pytest` run (testpaths = `tests`)
does not pick these up.
