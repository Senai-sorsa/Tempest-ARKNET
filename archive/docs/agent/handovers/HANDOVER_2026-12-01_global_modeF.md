# Handover 2026-12-01: corrected forecast mode everywhere (global mode F)

**For:** a separate agent working on its own on the laptop (Windows, repo `C:\Users\Senai\Tempest-ARKNET`, branch `earthgram-comparison`).

**Goal:** answer three questions, then finish whatever the answers allow.
1. **Does it fit?** Can one learned forecast corrector, trained on the WeatherBench2 IFS HRES archive against ERA5, improve forecasts **everywhere on Earth** at leads up to 10 days?
2. **What does it beat?** It must beat the honest baselines. Raw HRES alone is not enough.
3. **If yes:** set it up fully. That means an exported model, a runtime, API and CLI access, routing, tests, docs and a final report.

**Working rhythm:** a **30-minute improvement loop** with a **backup snapshot every 2 hours** (§9), exactly as in `HANDOVER_2026-12-01_site_elevation.md`.

**Cost:** 0 SU. Everything this needs is on the laptop, and so is a GPU (§2.6).

**This document contains no code on purpose.** You write the code. It tells you what, where, why, how to check it, and when to stop.

**Read the site-elevation handover too** (same folder). It has the same rules and loop. The two jobs touch some of the same files (§10).

---

## 0. Rules you must follow (read first)

1. **"Dont break anything"** (project CLAUDE.md).
   - **Regional (NM/TX) behaviour must not change.** That covers `tempest_weather/`, `tempest_weather_v2/`, regional mode F, and the `tempest_arknet` routing for places inside the regional assets.
   - **`tempest_arknet.api.global_atmosphere`** with its current arguments must keep returning today's climate-generator output, bit-identical.
   - New behaviour is opt-in until the fit gate (§6) passes. Even then, it becomes a default only outside the regional area (§7.4).
2. **Never use 2026 data for training, tuning or scoring.**
   - Never set `TEMPEST_FINAL_GLOBAL=1`. Never run G6. Never read the stations in `configs/global_holdout.toml`.
   - **Do not read** these directories, which hold 2026 data: `data/raw/asos_2026`, `data/raw/igra_2026`, `data/raw/era5_2026h2`, `data/raw/era5_cds_2026h2`, `data/raw/era5_em_2026h2`, `data/raw/indices_2026h2*`, `data/raw/igra_denver_2026`.
   - Today is in 2026, so **any live forecast fetched now is 2026 data**. It may be used **only** for a plumbing smoke test: it runs, the shapes are right, there are no NaNs, the time is reasonable. It must never be scored against observations, never used to choose anything, and never logged as a result.
3. **Data years** (already fixed in `tempest/forecast/modeF_global.py`): train 2016–2020, validate 2021, **test 2022**. Score the test year once per final candidate and log every test scoring. Never pick a variant because it did better on 2022.
4. **Do not modify** the shipped global bundle (`models/global/bundle_v3`), the regional assets (`tempest_weather/assets*`), the ERA5 store, the HRES archive, or the statics and indices.
5. **Never overwrite existing results.**
   - Protected: everything in `results/`, `data/pack_home/`, `data/train/` (existing files), and `docs/results/` (existing files).
   - New outputs go to new names. A good home is `results/MF_global/` plus `data/train/mfg_*.npz`.
6. **No `rm` and no `git checkout --`.** The hooks block them. Use new names, and list leftovers in the final report for the user to delete.
7. **No commits.** The user commits.
8. **Privacy.** Live fetches send only coordinates and times to Open-Meteo. Never send the user's name or email anywhere.
9. **Running things:** use `.venv/Scripts/python -W ignore ...` from the repo root. The shell is Git Bash: use forward slashes. Long jobs go to the background with their output in a log file.

---

## 1. Background: where forecasts stand today

### 1.1 What the system does now

`tempest_arknet` (`tempest_arknet/api.py`, function `_atmospheres`, around line 198) picks a source by lead time:

| Lead | Source |
|---|---|
| 0.75–7.5 days, inside the NM/TX regional assets, solar hour 02–20 | **Regional mode F**: Tempest's corrected IFS forecast (`tempest_weather/api.py`, `FORECAST_LEAD = (0.75, 7.5)` around line 386, `_forecast_phys` around line 430) |
| 3 days back to about 15 days ahead, anywhere | **Raw** live ensemble: ECMWF IFS ENS (51 members) plus Google WeatherNext 2 (64 members), from Open-Meteo (`tempest_arknet/nearterm.py`, `ensemble_set`). The info is flagged `raw-ensemble-no-tempest-correction`. |
| Older dates | ERA5 (with a store) |
| Beyond | The climate generator |

Outside NM/TX, `tw.atmosphere_set` refuses places outside the trained area. So **outside NM/TX there is no corrected forecast**, only raw members.

### 1.2 What exists for a global corrector

- **The code:** `tempest/forecast/modeF_global.py` (272 lines; subcommands `rows`, `train`, `score`).
  - Its docstring describes it as "one forecast corrector for every place and lead".
  - **Rows:** WeatherBench2 HRES records at random ERA5 store points. Truth is the ERA5 store profile at the valid time. The forecast profile is built by `tempest.geo.global_store.profiles`, with 100 m wind = 1.4 × 10 m wind and a 2 m dew point taken from the lowest level above ground.
  - **Network:** an MLP. Its inputs are:
    - a DeepSets summary of the members: mean, standard deviation, and log M. HRES has M = 1, so the std is 0 and log M is 0;
    - the lead (hours / 240), the season, the solar hour, sin(lat), and the surface height;
    - optionally, a climatology prior from `tempest.geo.clim_global`.

    Its output is a Gaussian (mean shift and log spread) for each of the 176 profile columns (u, v, T, RH × 44 heights), trained on the closed-form Gaussian CRPS.
  - **Not covered:** t2m, sp and rh2m are not predicted.
- **The G3 run on the cluster** (`scripts/global/g3.sh`, lines 76–88) trained on a **North America box** (15–75 N, 170–50 W), 2.54 M rows, 30 epochs. Its best validation CRPS (standardised) was 0.4074.
  - It was scored at NM/TX in 2022. Results: `data/pack_home/x/results_G3_generator_global_20261130/results/G3/mf_na_at_nmtx.csv`, with a box-only comparison in `mf_nmtx_at_nmtx.csv`.
  - Skill (1 − CRPS_corrected / CRPS_raw):

    | Lead | u | v | T | RH |
    |---|---|---|---|---|
    | 0 days | 0.28 | 0.26 | 0.29 | 0.61 |
    | 5 days | 0.31 | 0.30 | 0.28 | 0.43 |
    | 10 days | 0.38 | 0.41 | 0.33 | 0.42 |

  - **Big caveat:** "raw" is the deterministic HRES scored as a point (CRPS = MAE). Part of that skill is only the act of *adding a spread*. Nobody has yet shown that the corrector beats **raw HRES dressed with a lead-dependent climatological error spread**, or the climate generator at long leads. **That is what "does it fit" means here.**
  - The `.pt` models were not packed; they are still on cluster scratch. **Do not depend on them. Retrain locally.**
- **Never done:**
  - training globally;
  - verifying against balloons;
  - export;
  - a runtime path, API, CLI or routing.

---

## 2. Facts about data and code (verified 2026-12-01)

### 2.1 HRES archive: `data/raw/wb2_hres_global/` (6.5 GB)

- 84 monthly files, `201601.npz` … `202212.npz`, plus `points.npz`.
- Each month has these keys:
  - `u, v, t, q, z` with shape (records, 13 levels, 7,483 points);
  - `u10, v10, t2m, sp` with shape (records, 7,483);
  - `start`, `lead_h`, `valid`, `level` (13) and `code`.
- **Leads:** 6 to 240 h every 6 h (40 leads). Starts at 00Z and 12Z.
- **Sampling:** about 79 records per month. Each record is one start/lead pair whose valid time matches the store's hour of that day.
- Read it via `tempest.geo.global_store.hres(name)`. That runs `holdout.check` on the valid times.
- **Levels** are 13 pressure levels, 1000 → 50 hPa after the flip in `hres_month`.

### 2.2 ERA5 store: `data/raw/era5_global/` (about 11 GB)

- 420 monthly files from 1991-01 to 2025-12, plus `points.npz`. These are the same 7,483 points as the HRES archive; `rows()` asserts this.
- `tempest.geo.global_store`: `STORE = "data/raw/era5_global"`, `HRES = "data/raw/wb2_hres_global"`, `LAST_YEAR = 2025`, `EXTRA = "data/raw/era5_global_extra"`.
- Functions: `points`, `months`, `month`, `extra`, `hres`, `profiles`, `q_to_rh`.

### 2.3 Balloons for an independent check

- `data/igra_heights/` holds 986 station files of IGRA soundings already on the 44 heights. The loader is `load_station` in `scripts/global/earthgram_global.py`.
- 2022 soundings exist for the test year.
- **Exclude** `configs/global_holdout.toml` stations.

### 2.4 Regional precedent (read it; reuse what fits; do not change it)

- **`tempest_weather/api.py`:**
  - `_forecast_phys` (around line 430): live Open-Meteo `ecmwf_ifs025` fields at the hour, then a 44-height profile, then learned error draws, then the range map, then "real error-profile dependence". Read how it builds **vertically coherent** samples from per-column error distributions: this matters for shear.
  - The AU-3 fix fetches surface fields at the grid elevation.
  - The forecast-lead and solar-hour gating are around lines 386–390 and 515–520.
- **`tempest_weather/forecast.py`:** `fields_from_openmeteo`, `profiles_from_levels`, `forecast_profile`, `interp_columns`, `ens_vector`, `condition`.
- **`tempest/forecast/modeF.py`:** the regional training code (`_td_from_rh`, `DEFAULT_BL`, `lead_bin`).
- **`tempest/forecast/modeP.py`, `router.py`, `sigma.py` and `tailcal.py`:** check whether `router.py` already has a mode-routing concept to reuse.
- **`tempest_arknet/nearterm.py`:**
  - `_download` caches each model's download for its 6-hour cycle. On failure it falls back to the newest cache, flagged with its age.
  - `ensemble_set(lat, lon, elev_m, t_utc, n, seed, now, models)` returns `(atm, info)` in the `atmosphere_set` dict layout.
  - Reuse the caching and fallback pattern for any new fetch.

### 2.5 Global runtime and API

- `tempest/output/global_atmosphere.py` (`GlobalAtmosphere.sample`) is the climate generator, with an AOA check and a 2° climatology blend.
- `tempest_arknet/api.py`:
  - `global_atmosphere(lat, lon, when, tz=None, *, n=199, seed=0, bundle=...)` around line 359;
  - `_global_runtime` (an lru_cache) around line 354;
  - `MODES = ("auto", "past", "forecast", "ensemble", "recent", "week", "medium", "ai")` around line 45.
- `tempest_arknet/__main__.py`: `python -m tempest_arknet global ...` forwards to `global_atmosphere.main`.
- The column order of `tempest.scoring.score.physical_names()` is u, v, T, RH × 44 heights, then t2m, sp, rh2m.
- The G5 ONNX export pattern is in `tempest/export_onnx.py`, with gates in `models/global/bundle_v3/gates.json` (checked at load, `global_atmosphere.py` around line 56). The runtime refuses a bundle whose gates did not pass. **Copy that discipline.**

### 2.6 Machine

- **GPU:** NVIDIA RTX 5070 Laptop, 12 GB.
- **Software:** torch 2.11.0+cu128, CUDA available.
- **Disk:** about 117 GB free.
- **Expected run times:** G3's North America training took 30 epochs on an A100. Global rows will be a similar count (the `--points` draws per record, not per area), so expect hours, not days, on this GPU. **Measure it** with a small `--points` run first.

### 2.7 Tests (record the counts before you change anything)

- `tempest_arknet/tests/test_tempest_arknet.py`: 20 passed on 2026-11-30.
- `tests/test_global_stages.py`: 19 passed. It already references `modeF_global`; read those tests.
- Find and run any regional mode F and routing tests: grep `tests/` for `modeF`, `_atmospheres`, `nearterm` and `FORECAST_LEAD`.
- Record the pass counts in the progress log in iteration 1.

---

## 3. Questions the work must answer ("does it fit?")

Answer each one with numbers, in the progress log and then in the final doc.

- **Q1, global skill on ERA5 (2022 test).** Per lead day (0–10) and per variable, and per latitude zone (tropics, mid-latitudes, polar), land vs ocean, and band (0–1, 1–5, 5–12, 12–18 km), what is the CRPS of the corrected forecast against **each** baseline?
  - **B1, raw HRES as a point:** what G3 reported. Only a sanity floor.
  - **B2, dressed HRES:** raw HRES plus a Gaussian with zero mean and a per-column, per-lead-day error sd fitted on the train years. This is **the honest baseline**: it shows how much of the skill is just adding spread.
  - **B3, bias-corrected and dressed HRES:** B2 plus a per-column, per-lead-day, per-zone mean shift. A cheap statistical corrector; the network must beat it to justify itself.
  - **B4, the global climate generator** (`GlobalAtmosphere.sample`) at the same place and time. At long leads, forecasts lose to climatology somewhere. Find the **crossover lead** per variable and zone.
- **Q2, unseen places.** Does it work at places it did not train on? Use a spatial hold-out: train without some longitude sectors (or the G4-style blocks) and score on them. The runtime is queried anywhere, not only at the 7,483 points.
- **Q3, balloons.** Is it still better against **real 2022 radiosondes** at the 44 comparison stations (`data/kit/global_stations.csv`), not just against ERA5? Score at the valid times where an HRES record exists at the nearest store point. Report n honestly; it may be small.
- **Q4, does it hurt NM/TX?** Inside NM/TX, compare the global corrector with the shipped regional mode F, if a like-for-like score is possible (`mf_nmtx_at_nmtx.csv` and the regional F-V2 numbers: skill +0.71 / +0.61 / +0.44 / +0.24 at 1/3/5/7 days at 17 h solar). It is expected to be worse there. That is fine, because the regional path stays in charge there.
- **Q5, ensemble inputs.** Training only ever saw M = 1 (std = 0, log M = 0). Feeding the live IFS ENS (M = 51) is **off-distribution**. Decide what the runtime feeds:
  - the deterministic IFS (`ecmwf_ifs025` on Open-Meteo, as the regional path uses), which matches training (**recommended**); or
  - the ENS mean with std forced to 0;
  - **never** the raw ENS std, unless you train with ensemble members. There is no ENS archive locally; fetching the WB2 ENS archive is a stretch goal that needs the user's go-ahead because of its size.
- **Q6, vertical coherence.** The network gives an independent Gaussian per column. Samples drawn independently per column have **no vertical correlation**, so wind shear will be wrong. Check this with an energy score, a variogram score, or shear CRPS on the 0–1 km and 1–5 km wind differences, against the alternatives in §5 R4.

---

## 4. The fit gate (what "it fits" means)

Decide on the **validation year (2021)**. Confirm once on **2022**.

**Pass (all of these):**
- (a) Corrected CRPS is lower than **B3** for u, v and T at every lead day from 1 to 10, averaged globally, with a station- or point-block bootstrap interval below 0, **and** in each latitude zone (the point estimate at least).
- (b) It is not worse than **B4** (the climate generator) at any lead where it is served. Leads past the crossover are routed to the climate generator or a blend (§7.3), not served raw.
- (c) The spatial hold-out sectors (Q2) keep at least half of the in-sample skill over B3.
- (d) On 2022 balloons (Q3), there is no significantly-worse cell against B3 for u, v and T in any band.
- (e) The vertical-coherence check (Q6) is no worse than raw HRES dressed with **correlated** errors.

**Partial pass:** ship it opt-in only, with clear flags on which leads, zones and variables it helps, and route only those.

**Fail:** do not route to it. Document the negative result, and say whether B3 (a cheap statistical corrector) is worth shipping instead. B3 alone might be most of the gain, and it is a valid outcome.

---

## 5. What to build (requirements)

### R1. Training rows, global

- Use `modeF_global rows` with no `--box` (global).
- Start with a small `--points`, e.g. 30, to measure time and memory. Then go to the size that fits RAM and GPU.
- Save to a **new** file, e.g. `data/train/mfg_rows_p<points>.npz`.
- Keep the 2016–2022 years only.
- Check that `holdout.check` passes and that no 2026 time appears.

### R2. Baselines B2 and B3

- These are statistical fits, not networks. Put them where scoring can use them.
- Fit only on the train years. Choose the zone and lead binning on the validation year.

### R3. Model variants (one change per iteration; choose on 2021)

1. **The current architecture as-is**, global rows, no climatology prior. This is the reference.
2. **Add the `--clim` prior** (`tempest.geo.clim_global` table): it may help at long leads and in unseen places.
   - Find the table that G3 v2 or G4 used, or fit one on ≤ 2023 as `g3.sh` line 13 describes.
   - **It must not include 2024+ data if it is used as an input when scoring 2022?** No: that is a different leak. The rule is that the table is fitted on years that do not include the scored year. Check it, and **refit on ≤ 2020 if needed for an honest 2021/2022 score.**
3. **Width, depth and epochs:** small sweeps only, at most 3 settings.
4. **Optional:** train-time member augmentation, so that ENS inputs are in distribution. Only if Q5 says the runtime should use ENS. Without an ENS archive this is a synthetic approximation; say so.

- **Keep `modeF_global.py`'s defaults and current CLI behaviour working.** Add options; do not change existing ones. Existing tests reference this module.

### R4. Coherent samples

From the per-column Gaussians, generate n **whole profiles** with realistic vertical correlation. Options, chosen on 2021 by the Q6 check:
- **(a) Gaussian copula:** draw correlated standard normals using a residual correlation matrix estimated on the train years, binned by lead (and by zone if that helps), then map each column through its predicted Gaussian.
- **(b) Schaake shuffle:** reorder independent draws using the rank structure of historical residual profiles of a similar lead, zone and season.
- **(c) Imitate the regional "range map plus error-profile dependence"** in `_forecast_phys`, if it transfers.

Whichever wins, the samples must be deterministic for a given seed.

### R5. Surface fields

- t2m, sp and rh2m are not predicted by the network.
- **Recommended:** follow the regional rule. Take t2m and rh2m from the forecast, shifted by the corrected lowest-level change (as `tempest_weather/api.py` does around line 381). Take sp from the forecast.
- Clip RH to [0, 100].
- If the site-elevation work (handover 1) has landed, apply the same site shift to forecast output when an elevation is given.

### R6. Export

- Export the chosen corrector as **ONNX**. The runtime must not need torch.
- Put it in a **new** directory, e.g. `models/global/modeF_v1/`, containing:
  - the ONNX model;
  - the normalisation constants (xm, xs, ys);
  - the correlation or shuffle tables for R4;
  - the B3 tables if they are used as a fallback;
  - a `manifest.json` (training years, lead range, variables, input recipe, rows file sha256, code version);
  - a `gates.json` (the §4 results, and pass, partial or fail).
- **Parity test:** the ONNX output matches torch to about 1e-4 on 1,000 rows.
- The runtime refuses a bundle whose `gates.json` is fail (copy the G5 rule), unless an explicit override is given.

### R7. Live input: train/serve consistency (critical)

At run time the corrector must see **the same kind of profile it was trained on**:
- the same **13 pressure levels** (1000 → 50 hPa), even though Open-Meteo serves more;
- the same conversion to 44 heights (`tempest.geo.global_store.profiles`);
- the same 100 m = 1.4 × 10 m rule and the same 2 m dew-point rule;
- the same surface height: the **store point / grid orography**, not the site (as AU-3 does regionally);
- the same lead definition (hours since the model start, not since now).

Build the live profile through the **same function** as the training rows, fed from the Open-Meteo response. Do not write a second converter.

**Consistency test:** for a 2022 date (training data, so allowed), push an archived HRES record through the live conversion path, as if it were an Open-Meteo-shaped response, and check it equals the training-row profile.

Also check what Open-Meteo `ecmwf_ifs025` actually serves:
- which levels and variables;
- the forecast length: how many days, and whether that differs by start hour (00/12Z vs 06/18Z).

Use one small live request for this; that is a plumbing check, not data use. If it does not serve something the rows need, adapt the rows to what is served (retrain if necessary). **Never** the other way round.

### R8. Runtime and API

- **A new module**, e.g. `tempest/output/global_forecast.py` or `tempest/forecast/global_runtime.py`, with a class like the climate runtime. Given lat, lon, valid time, n, seed and now (for testing), it:
  1. fetches the live deterministic IFS through the cache pattern of `nearterm._download` (fallback to the newest cache, flagged with its age);
  2. builds the profile (R7);
  3. runs the corrector;
  4. draws coherent samples (R4);
  5. fills the surface fields (R5);
  6. returns (n, 179) plus an info dict with: `mode`, `source`, `start_utc`, `lead_h`, `model_version`, `gate_status`, `quality` flags, `ground_m`, and `elevation_m` if handover 1 landed.
- **A test seam:** a `fetch=` argument (as the regional `_forecast_phys` has), so tests run offline from a recorded response.
- **API:**
  - add opt-in forecast use to `tempest_arknet.api.global_atmosphere`, e.g. `mode="climate"` (the **default, unchanged**), `"forecast"` and `"auto"`;
  - or add a separate `global_forecast(...)`. Choose one and keep it consistent with `MODES`.
  - `"auto"`: the corrected forecast when the lead is in the served range and the fetch works; otherwise the climate generator, with the reason in `quality`.
- **CLI:** `python -m tempest_arknet global ... --mode forecast|auto`. The existing calls without `--mode` are unchanged.

### R9. Routing for launch-site users (`tempest_arknet.profile`, `monte_carlo`, `launch_window`)

- **Inside the regional assets area: no change.** Regional mode F, the ensemble and the rest stay exactly as now.
- **Outside the regional area, only if the gate passes:** in `_atmospheres`, at leads inside the served range, use the global corrected forecast instead of the raw ensemble. Keep the raw ensemble as the fallback when the global path fails, flagged.
- Put this behind an option that defaults **on only if the gate passed**, and **off** for partial or fail. Write the decision and the date in the progress log and in the README.

### R10. Days 10–15 (stretch, only after R1–R9 are done)

- The HRES archive stops at 240 h, so the corrector cannot be trained beyond day 10.
- The cheapest honest option is a lead-dependent blend from the day-10 corrected distribution toward the climate generator, reaching about full climatology by the crossover lead found in Q1. The live raw ensemble is the other source for days 10–15.
- Only do this if time remains. Validate the blend shape on 2021 at days 7–10 and extrapolate with a stated assumption. Otherwise list it as next work.

---

## 6. Validation protocol

1. **Measure first.** Build rows with a small `--points` and train for 2 epochs, to get the per-epoch time and memory. Plan the full sizes from this.
2. **Tune on 2021 (validation) only.** All choices are made here: the variants, the copula vs the shuffle, the B3 binning, and the crossover leads.
3. **Score 2022 once** for the final candidate (plus at most one runner-up). Log every 2022 scoring with a timestamp. If you exceed two, say so in the final report.
4. **Spatial hold-out (Q2):**
   - Retrain once without a set of longitude sectors (e.g. 4 of 12, chosen to include ocean, tropics and polar). Score on those sectors on 2021.
   - Hold-out training uses the same settings as the final model.
5. **Balloons (Q3):** a 2022-only score at the 44 comparison stations (and more IGRA stations if n is small), excluding `configs/global_holdout.toml`. Truth is above the station; the forecast is above the grid. Note the height mismatch, or apply handover 1's shift if it landed.
6. **Statistics:** use a block bootstrap over points or stations for intervals (2,000 draws, 95 %), as in `scripts/global/earthgram_global.py` (`boot`). Report the mean CRPS, the skill vs B2, B3 and B4, cov90, and the PIT or rank histogram flatness per lead.
7. **The NM/TX side check (Q4)**, for the record only.
8. **Live smoke test (2026 plumbing only):** five places (e.g. the tropics, Antarctica, the mid-Pacific ocean, a mountain site and a mid-latitude city), lead 2 days.
   - Check: it runs, the shapes are right, there are no NaNs, the values are physically plausible, the info flags are present, and the time per query is reasonable.
   - **Not scored, not kept as a result.**

---

## 7. Integration details

### 7.1 Files you will probably touch

- **New:**
  - the global forecast runtime module;
  - the B2/B3 fitting and scoring code (inside `modeF_global.py` as new subcommands, or a new script under `scripts/global/`, e.g. `modeF_global_eval.py`);
  - the export step;
  - new tests.
- **Changed:**
  - `tempest/forecast/modeF_global.py`: added options and subcommands only;
  - `tempest_arknet/api.py`: the global API mode and the routing outside the region;
  - `tempest_arknet/__main__.py`: CLI;
  - `tempest_arknet/README.md`;
  - `tempest_arknet/__init__.py`, if it exports API names.
- **Unchanged:**
  - `tempest_weather/*`;
  - `tempest/output/global_atmosphere.py`, except perhaps a docstring cross-reference;
  - the shipped bundles.

### 7.2 Info and quality flags

Follow the existing style: short kebab-case strings, such as `raw-ensemble-no-tempest-correction`. Suggested:
- `global-modeF-v1`
- `forecast-lead-days:<x>`
- `forecast-start:<iso>`
- `cache-age-h:<x>` when a cached fetch was used
- `beyond-corrected-range:climate-generator`
- `gate:partial-<what>` when only partly validated

### 7.3 Lead ranges

- **Served corrected range:** from the lead where the corrector beats B3 and B4 up to the crossover lead (Q1), at most 10 days.
- **Before 0.25 days:** the analysis is essentially truth. Decide whether to serve or flag this, by the validation numbers.
- **Beyond the served range:** the climate generator (or the R10 blend), flagged.

### 7.4 Defaults

- `global_atmosphere()` with no new arguments: **unchanged**.
- Launch-site routing inside NM/TX: **unchanged**.
- Launch-site routing outside NM/TX: switches to global mode F **only** if §4 is a full pass. Otherwise it stays opt-in.

---

## 8. Step-by-step plan

Each step is one or more 30-minute iterations. Long jobs run in the background while you write code or tests.

1. **Housekeeping and baseline.**
   - Run `git status`.
   - Run the tests from §2.7 and record the counts.
   - Make the first snapshot and start the progress log.
   - Read `modeF_global.py` in full, and `tests/test_global_stages.py` where it touches mode F.
   - Read the regional `_forecast_phys` and `forecast.py`.
2. **Measure:** small rows (`--points 30`, global), plus 2 training epochs. Record the times, RAM and VRAM.
3. **Full rows build** (background). Meanwhile, write the B2/B3 fits and the scoring by lead, zone, band and variable, and its tests.
4. **Train the reference** (variant 1, background). Meanwhile, do the R7 consistency work: check what Open-Meteo serves (one live call), and build the train/serve conversion test on archived 2022 records.
5. **Score on 2021** against B1–B4: Q1, and the crossover leads.
6. **Variants** (one per iteration): the clim prior, then the size sweep. Choose on 2021.
7. **Coherent sampling (R4):** copula vs shuffle on 2021, plus the Q6 check.
8. **Spatial hold-out retrain** (Q2), in the background.
9. **Gate decision on 2021** (§4). Write it down **before** looking at 2022.
10. **Confirm on 2022, once:** ERA5 and balloons (Q3), plus the NM/TX side check (Q4).
11. **Export** (R6) with the parity test.
12. **Runtime, API and CLI** (R8), with offline tests through the `fetch=` seam.
13. **Routing** (R9), with the default set by the gate result. Add tests that NM/TX routing is unchanged.
14. **Live smoke test** (§6, step 8). Plumbing only.
15. **Stretch:** days 10–15 (R10), only if the loop budget remains.
16. **Docs** (§11) and the final regression: all old tests plus the new ones. Check that the climate `global_atmosphere` output is still bit-identical to the output saved in iteration 1.
17. **Final report** (§13).

---

## 9. Autonomous working loop: 30-minute iterations, 2-hour backups

This is the same scheme as the site-elevation handover. Repeated here so this file stands alone.

If you are running under `/loop` (dynamic, self-paced):
- schedule the next wake-up about 1,800 s after each iteration;
- while a background job runs (rows build, training), you are re-invoked when it finishes, so do not poll;
- a fallback wake-up goes at the scheduler's maximum (it clamps at 3,600 s), never a short poll.

### 9.1 Each iteration (about 30 minutes)

1. **Read** the last block of the progress log. It is your memory.
2. **State** one hypothesis or task (from §8).
3. **Do it.**
4. **Run** the relevant tests.
5. **Log a fixed-format block:**
   - iteration number and timestamp;
   - the files changed;
   - the commands run and the background jobs started or finished;
   - the key numbers: 2021 skill vs B3 and B4 per lead bin (1–3, 4–6, 7–10 days) for u, v, T and RH; the crossover leads; any zone where it is worse; the hold-out skill fraction; the coherence score;
   - the decision;
   - the test counts.
6. **If two consecutive iterations bring no improvement** on 2021, move on to the next step. Do not keep tuning.

### 9.2 Every 2 hours (and before steps 9, 10 and 13)

- **Snapshot:** copy every file you changed or created (code, tests, scripts, docs, the progress log, small csv/json results, and `models/global/modeF_v1/` once it exists, since it is small) to a **new** directory, `C:/Users/Senai/Tempest-ARKNET_backups/modeF_global_<YYYYMMDD_HHMM>/`.
  - Keep the relative paths.
  - Include a `git diff` patch of tracked files and a list of the added untracked files.
  - For large files (row npz, `.pt` checkpoints), record the path, size and sha256 instead of copying. Copy the final chosen `.pt` once (it is small).
  - Never delete older snapshots.
- **Restore point:** "snapshot N at <path>; state: <one line>".
- **Self-review:** re-read §0 and §4.
  - Did a default change early?
  - Did you look at 2022?
  - Did anything read 2026 data or the holdout stations?

### 9.3 The progress log

- **File:** `docs/agent/handovers/PROGRESS_2026-12-01_global_modeF.md`.
- It is append-only. It starts with the test counts, the measured timings and the plan.
- **A fresh agent must be able to resume from it alone**, including which background jobs were running and where their logs are.

### 9.4 Stop conditions

Stop when any of these is true:
- the definition of done (§12) is met;
- **48 iterations** (about 24 h of loop time) have passed. Report what is done and what is left;
- a blocker needs the user. Examples:
  - missing data;
  - an existing test that fails before your change;
  - the GPU being unusable;
  - Open-Meteo not serving something essential;
  - a hook refusing a needed action;
  - a download that would exceed a few GB.

When blocked: write it in the log, take a snapshot, and end with **all** the commands or actions the user must take, listed together at the start of the message. Do not retry a failing action more than twice.

---

## 10. Working alongside the site-elevation agent

The site-elevation handover touches `tempest/output/global_atmosphere.py`, `tempest_arknet/api.py`, `tempest_arknet/__main__.py`, `tempest_arknet/README.md` and the results docs.

- **Recommended:** run the site-elevation job **first**. It is short (hours), and the forecast job can then reuse its shift for R5.
- **If both run at once:**
  - keep your work in **new modules** until step 12;
  - before editing any shared file, re-read it, and read the other agent's progress log (`PROGRESS_2026-12-01_site_elevation.md`);
  - make small additive edits, and never reformat;
  - record in your log which shared files you edited and when.
- Never edit the other agent's progress log.

---

## 11. Docs to update when done

Match each file's existing style.

1. **New:** `docs/results/GLOBAL_MODEF.md`. Include:
   - the setup: data, years, rows, model, baselines;
   - the Q1–Q6 answers with tables: skill by lead × variable vs B2, B3 and B4; by zone; by band; the crossover leads; hold-out; balloons; NM/TX; coherence;
   - the gate verdict, and what is served by default and what is opt-in;
   - the limitations.

   Put the outputs (csv) in a new `docs/results/global_modeF/` directory.
2. **`docs/results/GLOBAL_PROJECT_REPORT.md`:** update the summary, §5 limitation 4 ("The climate generator is not a forecast…"), and §6 next step 3. Add a row to the stage table.
3. **`docs/plans/GLOBAL_PLAN.md`:** a dated decision-log row. **This file uses CRLF; preserve it.**
4. **`docs/notes/Global work on supercomputer.md`:** a short new section, with §16 open items updated.
5. **`tempest_arknet/README.md`:**
   - the global forecast mode;
   - the routing change (or that it is opt-in);
   - the lead range;
   - the info flags;
   - one example command line.
6. **Docstrings:**
   - the `modeF_global.py` header: new subcommands and options;
   - the new runtime module;
   - `tempest_arknet.api.global_atmosphere` and `_atmospheres` if routing changed;
   - the `nearterm.py` header, which currently says "no Tempest correction is applied (that only exists for the IFS run at 0.75–7.5 days, Tempest's mode F)". Update it if the routing changes.

---

## 12. Definition of done

- [ ] Global rows are built. B2 and B3 are fitted. The reference and variants are trained and chosen on 2021.
- [ ] Q1–Q6 are answered with numbers, and the gate (§4) is decided on 2021 **before** the 2022 scoring, with every 2022 scoring logged.
- [ ] The ONNX export is in `models/global/modeF_v1/` with its manifest and gates. The parity test passes.
- [ ] The train/serve consistency test passes (R7).
- [ ] The runtime, API and CLI work, with offline tests through the fetch seam. The live smoke test ran (not scored).
- [ ] Routing is set according to the gate. Regional NM/TX behaviour is unchanged, with a test for it. The climate `global_atmosphere` default is bit-identical, with a test for it.
- [ ] All pre-existing tests pass (counts as in iteration 1), plus the new tests.
- [ ] The §11 docs are updated, and the CRLF in GLOBAL_PLAN.md is preserved.
- [ ] The final snapshot is taken, and the progress log is complete.
- [ ] No commits, no 2026 data in training or scoring, no SU, no bundle or asset changes, no deletions.
- [ ] The final report to the user is written (§13).

**If the gate fails:** "done" means the negative result is documented, nothing is routed by default, the B3 recommendation is stated, and the code is left opt-in or unwired as appropriate. That is an acceptable outcome.

---

## 13. Final report to the user (format)

Short and plain. Actions for the user come first.

1. **Anything the user must do:**
   - leftovers to delete (exact paths);
   - a suggested commit command;
   - blocked items;
   - whether to copy `.pt` or rows files off the laptop.
2. **One paragraph:**
   - does it fit (pass, partial or fail);
   - how much it beats dressed and bias-corrected HRES and climatology, by lead;
   - the crossover lead;
   - unseen-place skill;
   - the balloon result.
3. **A table:** skill vs B3 and B4 at leads 1, 3, 5, 7 and 10 days, for u, v, T and RH (2022).
4. **What is new for users:** the mode, the routing, the lead range, and one example.
5. **The files changed or added.**
6. **What was not checked, and the risks:**
   - ENS inputs off-distribution;
   - days 10–15;
   - live verification impossible without 2026 data;
   - the balloon n;
   - any extra 2022 looks.

---

## 14. Known risks and traps

- **"Skill vs raw HRES" overstates the value.** A point forecast scored by CRPS is always beaten by any sensible spread. Lead with B3 and B4, never B1.
- **Train/serve skew (R7) is the most likely way to fail silently.** The levels, the surface height, the 100 m wind rule, the dew-point rule, and the lead definition must all match.
- **Truth is ERA5, not the real atmosphere.** The corrector learns HRES → ERA5. Near the surface and in data-sparse regions, ERA5 is itself a model. The balloon check (Q3) is the reality check.
- **Spatial leakage:** random points per record share weather with nearby training points on the same day. In-sample point scores look better than they are; Q2 exists for this.
- **The clim prior must be fitted on years before the scored year.** Check which years the existing table used.
- **Vertical coherence:** independent per-column draws look fine on per-column CRPS and fail on shear. A flight sim cares about shear.
- **Open-Meteo:** forecast length and levels differ by model and start hour. Fetch failures must fall back cleanly (to the cache, then the climate generator), never crash a user call.
- **Memory:** global rows times 176 columns, times obs plus fc, in float32 is several GB. Check RAM before the full build, and use a points count that fits.
- **Windows and Git Bash:** forward slashes, background jobs, logs to files. No PowerShell syntax in the Bash tool.
- **The `.tmp.driveupload/` folder** in the repo is not yours. Ignore it, and leave it out of snapshots.
- **Hooks block `rm` and `git checkout --`.** Use new names.
