# Handover 2026-12-01: site-elevation correction for the global runtime

**For:** a separate agent working on its own on the laptop (Windows, repo `C:\Users\Senai\Tempest-ARKNET`, branch `earthgram-comparison`).
**Goal:** finish the whole job. That means design, implementation, tests, validation against the balloons and Earth-GRAM, docs, and a final report. Work in a **30-minute improvement loop**, with a **backup snapshot every 2 hours** (§8).
**Cost:** 0 SU. Nothing runs on the cluster.
**This document contains no code on purpose.** You write the code. It tells you what, where, why, how to check it, and when to stop.

---

## 0. Rules you must follow (read first)

1. **"Dont break anything"** (the project CLAUDE.md).
   - The correction is **opt-in**.
   - With no elevation given, the runtime, the API and the CLI must produce **bit-identical** output to today's: same seed, same numbers, same info keys plus any new keys.
   - The regional tool (`tempest_weather/`, `tempest_weather_v2/`) must not change behaviour.
2. **Never use 2026 data.**
   - Never set `TEMPEST_FINAL_GLOBAL=1`.
   - Never run G6.
   - Never read the stations in `configs/global_holdout.toml`.
   - The evaluation cases are 2024–25 only.
3. **Do not modify the shipped bundle** (`models/global/bundle_v3`, including `curve.npz` and `aoa_v3.npz`), the ERA5 statics, or the indices.
4. **Never overwrite the baseline results.**
   - Baseline files: `data/kit/global_model.npz`, `data/kit/global_model_info.csv`, and `docs/results/global_gram/*.csv`.
   - Every new output goes to a new filename or directory.
5. **No `rm`, no `git checkout --`.** The hooks block them. If something must go, use a new name instead and list the leftovers in the final report for the user to delete.
6. **No commits.** The user commits.
7. **Privacy.** Do not put the user's email or name in anything sent outside the machine. Nothing in this task needs the network.
8. **Python:** use the project venv, `.venv/Scripts/python -W ignore ...`, run from the repo root. The shell is Git Bash: use forward slashes and POSIX syntax.
9. **Tuning vs test split** (§5). **2024 cases are for design choices. 2025 cases are the test**, scored once per final candidate, with every 2025 scoring logged. Never pick a variant because it scored better on 2025.

---

## 1. Background: why this job exists

The global runtime (`tempest/output/global_atmosphere.py`, class `GlobalAtmosphere`) returns n sampled atmospheres for any place and UTC time:

- **Columns:** u, v, T and RH at 44 heights from 10 m to 18 km, then t2m, sp and rh2m. That is 179 columns, named by `tempest.scoring.score.physical_names()` as `u_10 … RH_18000, t2m, sp, rh2m`.
- **Height reference:** heights are **above the 0.25° ERA5 grid orography** at the nearest grid point (`info["ground_m"]`), not above the launch site.
- **Why there is no site input:** the model was trained with `elev_site = elev_grid = orography` on every row. The features call passes `st["oro_m"]` twice, around line 106. So the model has never seen a site-minus-grid difference, and **must not be fed a different elev_site**: that input would be off-distribution. The fix has to be a physical post-processing shift, as in the regional tool.

The 2026-11-30 comparison (`docs/results/GLOBAL_EARTHGRAM_COMPARISON.md`) used 44 IGRA stations and 704 cases in 2024–25. Truth and Earth-GRAM are both measured above the **station**. Results:

| Mean CRPS | u | v | T |
|---|---|---|---|
| Tempest global (baseline) | 4.448 | 4.342 | 2.155 |
| Earth-GRAM 2016 NCEP | 4.504 | 4.425 | 2.196 |
| Station 1991–2020 balloon climatology | 4.436 | 4.353 | 2.099 |

- **Model vs station climatology:** **worse in 0–1 km** for u, v and T, by +0.21, +0.10 and +0.21. Ties elsewhere, and better at u 5–12 km.
- **The loss follows the height mismatch.** Station-mean (model − clim) correlates with `dz_ground = ground_m − elev` at **r = 0.65**.
- **With |dz| < 300 m** (41 stations): model − clim = −0.001 (a tie), and model − GRAM = −0.087 (34 of 41 better).
- **Clear losses to GRAM:**

  | Station | ID | dz_ground | Model | GRAM |
  |---|---|---|---|---|
  | Tenerife | SPM00060018 | +688 m | 3.33 | 2.69 |
  | Réunion | REM00061980 | +478 m | 3.24 | 2.85 |
  | Durban | SFM00068592 | +296 m | 4.01 | 3.87 |

  Small losses: Hilo (+164 m, 2.90 vs 2.85) and Perth (+128 m, 3.83 vs 3.76).
- **dz spread:** 38 of 44 stations have |dz| < 150 m. A good correction should therefore move the big-dz stations a lot and barely touch the rest.
- **T 0–1 km coverage** is 0.81 (nominal 0.90). This is the same mismatch.

**Expected outcome:** the 0–1 km gap to station climatology shrinks, and the Tenerife, Réunion and Durban losses to GRAM shrink or flip. Overall CRPS moves only a little, because few stations have large dz. That is fine; report it honestly.

---

## 2. Facts about the code you will touch (verified 2026-12-01)

### 2.1 Runtime: `tempest/output/global_atmosphere.py`

- **The docstring** (top of file) says: "Output heights are above the grid orography (the model's ground); there is no site-elevation input." Update it.
- **`GlobalAtmosphere.cond(...)`**, around lines 100–110:
  - It builds inputs at the nearest grid point and returns `(cond, z0)`, where `z0 = float(st["oro_m"][0])`.
  - `sfc_inputs(..., st["oro_m"], self.sp0)` and `features(la, lo, st["oro_m"], st["oro_m"], ...)` stay as they are. **Do not feed the site elevation to the model.**
- **`GlobalAtmosphere.sample(self, lat, lon, when, n=M_CAL, seed=0)`**, around line 126, runs in this order:
  1. validate lat/lon/n;
  2. drivers;
  3. `cond`;
  4. ONNX → `to_physical` → `spread.apply` in blocks of `M_CAL = 199`;
  5. `cb.table_quantiles(..., np.array([z0]), ...)`: the 2° climatology quantiles at the **grid** height;
  6. AOA r;
  7. `blend_block` per block;
  8. `out[:n]` as float32;
  9. `info = dict(lat, lon, time_utc, ground_m=z0, n, drivers, aoa_r, aoa, blend_w)`.
- **Where the shift goes:** apply it **after the blend, to the final `out`**. The model and the blend table both describe the grid column, so shifting the finished column is consistent, and leaves the fitted blend untouched.
- **`main(argv)`** (CLI, `python -m tempest.output.global_atmosphere`) has `--bundle --lat --lon --when --n --seed --out`. Add an optional elevation argument there too.

### 2.2 API and CLI wrapper: `tempest_arknet/`

- **`tempest_arknet/api.py` around line 359:** `global_atmosphere(lat, lon, when, tz=None, *, n=199, seed=0, bundle="models/global/bundle_v3") -> (DataFrame, info)`.
  - It calls `_global_runtime(str(bundle)).sample(...)`. `_global_runtime` is the lru_cache around line 354.
  - Its docstring says: "Not the launch-site profile above: no site elevation …". Update it.
  - Add a keyword-only `elevation` (metres above mean sea level, default None = today's behaviour).
- **`tempest_arknet/__main__.py`:** `argv[:1] == ["global"]` forwards to `global_atmosphere.main(argv[1:])`. The usage line around line 6 lists the global options. Add the new option there.
- **`tempest_arknet/README.md`:** document the new option, the new info keys and the meaning of heights.
- **`tempest_arknet/__init__.py`:** check whether it re-exports `global_atmosphere`. If the signature is documented there, keep it in sync.

### 2.3 The regional precedent to reuse or imitate: `tempest_weather/_core.py`

**`site_shift(phys, dz, shift_mode=None, top_m=1500.0)`**, around line 137:

- It works in place on (n, 179) rows. `dz` is the **site minus grid** (positive = site higher) and can be a scalar or one value per row.
- **sp:** hypsometric, `sp × exp(−g·dz / (Rd · (t2m − LAPSE·dz/2)))`.
- **Profile T:** `− LAPSE · dz · w(h)`, with `w = exp(−h / 1500 m)` (`SHIFT_SCALE = 1500`).
  - Optional `shift_mode` `"const"` keeps the full shift up to `top_m`, then fades.
  - Optional `shift_mode` `"pbl"` uses each profile's own boundary-layer top: the first height where theta has risen 1 K.
- **RH:** keeps the dew point where T changed (AU-9). `RH_SHIFT_BLEND = False`.
- **rh2m:** dew point kept. **t2m:** `− LAPSE·dz`.
- **u, v:** unchanged.
- **Constants:** `LAPSE = 0.0065`. `HEIGHTS` in `_core` is the same 44-level list as `tempest/profiles/to_heights.py`; check this with an equality assert before relying on it.

**How the regional tool uses it** (`tempest_weather/api.py` around lines 530 and 597–602): `elev` is the given site elevation, or the bilinear grid elevation by default. `dz_row = elev − elev_grid`. `_core.site_shift(phys, dz_row)` runs when any dz ≠ 0. Info carries `elevation_m` and `grid_elevation_m`.

**Package direction:** check whether anything under `tempest/` already imports `tempest_weather` (grep for it).
- If nothing does, do **not** create a new `tempest → tempest_weather` dependency just for this. Either:
  - move the shared maths into `tempest/` and have `_core.site_shift` keep calling the same maths. Only do this if it is behaviour-identical; prove it with the regional tests. Or:
  - implement the global variant inside `tempest/` and leave `_core` untouched. **This is the safer default.**
- Do not change `_core.site_shift`'s behaviour in any case.

Also relevant:
- `tempest/generator/sample.py`: `standard_pressure(z)` and `LAPSE = 0.0065`.
- `tempest/output/coupled.build(phys, elev_site, ...)`, which calls `thermo.column(HEIGHTS, T, RH, sp, t_sfc=t2m, rh_sfc=rh2m, z_sfc=elev_site)`. This is how a downstream user would get p, rho and a, and it already takes a site elevation. Make sure the shifted output is consistent with it: pass the **site** elevation.

### 2.4 The validation harness: `scripts/global/earthgram_global.py`

- **Subcommands:** `cases | gram | model | score | selfcheck`.
- **Arguments:** `--per-station 16 --seed 0 --jobs 12 --limit 0 --bundle models/global/bundle_v3`.
- **Paths:** `KIT = data/kit` and `OUTDIR = docs/results/global_gram`.
- **`data/kit/global_cases.csv` columns:** `case, station, lat, lon, elev, time_utc`. `elev` is the IGRA station elevation in metres. There are 704 rows, 16 per station, 8 per year.
- **`cmd_model`**, around lines 115–135:
  - For each case it calls `ga.sample(r.lat, r.lon, r.time_utc, 199, seed=i)` (seed = row index).
  - It keeps the first `M = 100` draws, and **only u, v and T** at the 44 heights.
  - It writes `global_model.npz` (keys `case`, `u`, `v`, `T`, each (704, 100, 44)) and `global_model_info.csv` (`case, ground_m, aoa_r, aoa, drivers`).
- **`cmd_score`**, around lines 180–250:
  - It reads `global_model.npz` and `global_earthgram_ncep.npz`.
  - It builds the station-climatology bank (`clim_bank`: same month, launch hour ± 2 h, years ≤ 2020, M = 100).
  - It loads truth from `data/igra_heights/<station>.npz`.
  - It computes CRPS (NaN-aware), bias and cov90 for u, v and T in 4 bands (0–1, 1–5, 5–12, 12–18 km).
  - It computes paired differences with a station-block bootstrap (2,000 draws, 95 %) and per-station means.
  - It adds `dz_ground = ground_m − elev` from the info csv.
  - It writes `scores.csv`, `paired.csv`, `stations.csv` and `cases.csv` to `OUTDIR`.
- **What scoring cannot do today:**
  - choose a different model file or output directory;
  - filter by year;
  - score RH, t2m, sp or rh2m.

  You will add the first two, and probably T-only near-surface diagnostics; see §5. Keep the defaults exactly as they are, so a plain `score` still reproduces the baseline.
- **Timing:** the model step was about 15 s for the first query, including model load. Per-query time after that is not recorded. **Measure it** with `--limit 20` before planning: 704 cases could take 10 minutes or 3 hours.

### 2.5 Tests (record the counts before you change anything)

- `.venv/Scripts/python -W ignore -m pytest tempest_arknet/tests/test_tempest_arknet.py -q`: 20 passed on 2026-11-30.
- `.venv/Scripts/python -W ignore -m pytest tests/test_global_stages.py -q`: 19 passed.
- Also find and run every other test that imports `global_atmosphere`, `tempest_weather._core` or `tempest_arknet.api` (grep under `tests/` and `tempest_arknet/tests/`). Run the regional site-shift tests if they exist.
- Run all of these **before** the first change. Write the pass counts into the progress log (§8). After the work, the same tests must pass, plus your new ones.

---

## 3. What to build (requirements)

### R1. Opt-in elevation input

- `GlobalAtmosphere.sample(..., elevation=None)`: metres above MSL, a float, keyword-only or at the end, so positional callers do not break.
- The same option goes through:
  - `tempest_arknet.api.global_atmosphere(..., elevation=None)`;
  - the CLI `--elevation` in both `python -m tempest.output.global_atmosphere` and `python -m tempest_arknet global`.
- **`elevation=None` → no shift at all.** Bit-identical output and the same info as today, plus the new keys below with `elevation_m = None`.
- **`elevation == ground_m` → dz = 0 → output identical** to None.
- **Validate the input.** Reject a non-finite value, or one outside about −450 m to 9,000 m, with a clear `ValueError`.
- **Large |dz|:** decide a policy and document it. Above roughly 1,500 m the shift is an extrapolation. Recommended: still shift, but add a quality note in info (`site_shift_note`) when |dz| > 1,000 m. Do not refuse.

### R2. New info keys (keep every existing key unchanged)

| Key | Meaning |
|---|---|
| `ground_m` | Unchanged meaning: the grid orography. Existing callers rely on it. |
| `elevation_m` | The site elevation used, or None. |
| `grid_elevation_m` | Same as `ground_m`. It is named for parity with the regional tool's info. |
| `dz_m` | elevation − grid. Positive = site above grid. None when there is no shift. |
| `heights_above` | `"grid"` or `"site"`, so a reader knows what the 44 heights mean. |
| `site_shift` | The method name or version actually applied, e.g. `"fade1500"` or whichever variant wins. None when off. |

### R3. The shift itself: the variants to test

Start with the variants below. Pick on **2024** (§5). Every variant must be fully vectorised over the n rows.

- **V0, "none":** the baseline.

- **V1, "regional fade":** exactly the regional `site_shift` maths with default settings.
  - T shift `−LAPSE·dz·exp(−h/1500)`, dew point kept for RH, sp hypsometric, t2m and rh2m shifted, winds unchanged.
  - Heights stay "above ground": the column is treated as the same air above a lower or higher ground.
  - This is the proven regional method. It is the **first thing to implement and the fallback answer** if nothing beats it.

- **V2, "regional const or pbl":** V1 with `shift_mode = "const"` (top 1,500 m) or `"pbl"`.

- **V3, "re-index by altitude":** treat each sample's column as a function of **absolute altitude** (grid z0 + h). Re-read it at site + h for each of the 44 output heights.
  - **Interpolation:** linear in height. Wind components linear. T linear. Humidity: interpolate the dew point or the vapour pressure, then turn it back into RH at the new T. Do not interpolate RH blindly across a big T change.
  - **Site below grid** (dz < 0, the Tenerife, Réunion and Durban case): the lowest output heights fall **below the model's ground** and must be extrapolated downward.
    - T: use the sample's own lapse rate over its lowest layer (e.g. 10 m to 500 m), clipped to a sane range (e.g. between dry adiabatic and a modest inversion), or the standard lapse. Test both on 2024.
    - Wind: hold the lowest model wind (10 m) constant downward, or apply a log-profile reduction toward the new surface. Test both on 2024.
    - RH: keep the dew-point depression of the lowest level, or keep the dew point.
  - **Site above grid** (dz > 0): the bottom is interpolation inside the column. The **top** (heights above 18 km − dz) needs an upward extrapolation: hold the 18 km gradient, or hold the value. dz is ≤ about 150 m at the stations with dz > 0, so this is small; state what you did.
  - **Surface fields:** t2m and rh2m come from the extrapolated or interpolated near-surface T and humidity, or use V1's t2m rule; pick one and say which. sp is always hypsometric with the layer-mean T.
  - **Why V3 might win:** V1 only fixes the bottom ~1.5 km. If the grid ground at Tenerife is 688 m too high, then **every** model height there is 688 m above the station height of the same label. That is about 4.5 K at standard lapse through the whole troposphere, and wind shear differences too. Check the 1–5 km and 5–12 km **bias** at the three big-dz stations in the baseline first (§6, step 2). If the bias is there aloft, V3 or V4 is needed. If it is not, the blend or calibration may already absorb it, and V1 is enough.

- **V4, "hybrid":** V3 (re-index) above some height, V1-style fade or extrapolation near the surface, with a smooth weight between them.
  - Try it only if V1 and V3 each fail somewhere different.
  - Keep the number of free knobs to **one or two**, so you do not over-fit 22 stations' worth of 2024 data.

**Not in scope** (mention these in the report, do not build them):
- a DEM lookup for the site elevation when the user does not give one;
- retraining the model with a site input;
- changing the climatology blend's table height;
- any shift of the AOA.

### R4. Do not shift the stochastic structure

- The shift must be a deterministic function of each sample (and dz).
- Do not resample, reorder or add noise.
- Keep the same rng consumption, so that `seed` gives the same pre-shift draws as today. This is what makes the offline evaluation in §5 exact.

### R5. Bounds

- RH stays clipped to [0, 100] and sp positive.
- There are no NaN or inf values in the output for any finite input.
- Put this in a test.

---

## 4. Tests to add (in the existing test files; match their style)

In `tests/test_global_stages.py` and/or `tempest_arknet/tests/test_tempest_arknet.py`:

1. **No-op tests:**
   - `elevation=None` gives output byte-identical to calling without the argument (same seed).
   - `elevation = info["ground_m"]` gives output identical to None.
2. **Direction:** a site 500 m below grid gives a higher t2m (about +3.25 K for V1), a higher sp, and a warmer near-surface T on average. A site above grid gives the opposite. Aloft (12–18 km), V1 is unchanged, and V3 is changed only by the re-index.
3. **Bounds:** RH stays in [0, 100]. sp > 0. Everything is finite for dz in {−1,500, −700, 0, +700, +1,500}.
4. **Info:** the new keys are present, with correct values, and `ground_m` is unchanged.
5. **Validation:** NaN and absurd elevations raise `ValueError`.
6. **API and CLI:**
   - `tempest_arknet.api.global_atmosphere(..., elevation=...)` returns a DataFrame with the 179 columns, and its info shows the shift.
   - The CLI option parses and the `--out` npz carries the info.
7. **The regional tool is unchanged:** existing regional tests still pass, and `_core.site_shift` was not modified (or was proven identical).
8. **If you add a pure shift function:** a small self-check that V1 equals `tempest_weather._core.site_shift` on random rows, to 1e-5. This pins the reuse.

Check whether the global stage tests already skip when the bundle or statics are missing, and keep that behaviour, so the suite still runs on a machine without `models/global`.

---

## 5. Validation protocol (the honest way)

### 5.1 One expensive run, then cheap offline variants

The shift is post-processing of the final samples (R4). So you can:

1. **Run the model once for all 704 cases**, saving the first 100 draws of **all 179 columns**, not just u, v and T, plus the per-case `ground_m`.
   - Use exactly `seed = i` as in `cmd_model`.
   - Write a **new** file, e.g. `data/kit/global_model_full179.npz` with `global_model_full179_info.csv`.
   - Add this to the harness as a new option or subcommand. Keep `cmd_model`'s default output unchanged.
2. **Sanity check:** the u, v and T columns of this run equal the baseline `global_model.npz` exactly, or to float32 round-off. If they do not, stop and find out why before anything else: non-determinism, a different bundle, a changed code path.
3. **Each variant** is then a function applied offline to the (704, 100, 179) array with `dz = elev − ground_m` per case. It takes seconds, not hours. This is what makes 30-minute iterations possible.
4. **At the end, close the loop.** Re-run `cmd_model` through the **real runtime** with `elevation = station elev` for the chosen variant, on at least `--limit 50` cases spread over the big-dz stations, into another new file, e.g. `global_model_elev.npz`. Confirm it matches the offline result. Better still, do all 704 if time allows (measured in §2.4), and score from that file for the final numbers.

### 5.2 Split

- **Tune on 2024** (352 cases, 8 per station). **Test on 2025** (352 cases).
- Add a year filter to scoring, e.g. `--years 2024`. The default is all years, so the baseline reproduces.
- **Re-score the baseline on each split as well** (V0 on 2024 and on 2025), so each comparison is like-for-like.
- Score 2025 **only** for the final candidate, plus at most one runner-up if they tie on 2024. Log every 2025 scoring in the progress log with a timestamp. If you have to score 2025 more than twice, write in the final report that the test set has been looked at more than intended.
- **Also report all 704 cases**, to compare directly with the published baseline table.

### 5.3 What to measure for each variant

- **The four-band CRPS table** for u, v and T, and the paired differences with the station-block bootstrap:
  - variant − baseline (the main one);
  - variant − GRAM;
  - variant − station clim.
- **Per station:** mean CRPS, and the 0–1 km T bias, for Tenerife, Réunion, Durban, Hilo and Perth, and for the |dz| < 150 m group as a whole.
- **The correlation of station-mean (model − clim) with dz_ground**, which was r = 0.65 at baseline.
- **cov90 for T 0–1 km**, which was 0.81 at baseline.
- **Optional, cheap and recommended:** RH and t2m/sp against the balloons, model vs station clim only. GRAM has no RH. The truth npz may have RH; check `load_station`'s return. If it is there, report RH 0–1 km too, because the shift changes RH.

### 5.4 Success criteria (decide with 2024; confirm on 2025)

**Must:**
- (a) No band cell in variant − baseline is **significantly worse**: no bootstrap interval entirely above 0, in any of the 12 cells, on 2025.
- (b) T 0–1 km CRPS improves on average, with an interval below 0, or at least a point estimate below 0 if n is too small for significance at 352 cases. Say which.
- (c) The three big-dz stations improve in mean CRPS.
- (d) Stations with |dz| < 150 m change by less than about 0.01 in mean CRPS.
- (e) All tests pass.
- (f) The default behaviour is bit-identical.

**Should:**
- the dz correlation drops clearly (target r < 0.3);
- T 0–1 km cov90 moves toward 0.90;
- Tenerife and Réunion stop losing to GRAM, or the gap at least halves.

**If no variant meets the "must" list:** ship nothing as the default. Keep V1 available as opt-in only if it passes (a) and (d), and report the negative result plainly. That is an acceptable outcome.

---

## 6. Step-by-step plan

Each numbered step should fit inside one or two 30-minute iterations.

1. **Baseline and housekeeping (iteration 1).**
   - Run `git status`.
   - Run the tests from §2.5 and record the counts.
   - Make the first backup snapshot (§8).
   - Create the progress log (§8).
   - Measure the per-query model time with a `--limit 20` run into a **scratch** output name. Do not overwrite `data/kit/global_model*.npz`. If `cmd_model` cannot write elsewhere yet, add the output-name option first.
2. **Diagnose before designing (iteration 1–2).** From the baseline `docs/results/global_gram/cases.csv` or `stations.csv` (or a quick re-score into a scratch directory):
   - the **bias** by band at Tenerife, Réunion and Durban for T, u and v;
   - is the T bias confined to 0–1 km, or present at 1–5 and 5–12 km too?

   Write the answer in the log. **This decides whether V1 (near-surface) or V3 (whole column) is the main candidate.**
3. **Harness extensions:**
   - a model-file option and an output-directory option for `score`;
   - a year filter for `score`;
   - the full-179-column model run into a new file;
   - all with defaults unchanged.

   Then confirm that a plain `score` still reproduces `docs/results/global_gram/scores.csv`: diff against a scratch re-run.
4. **Start the full-179 run** (704 cases) in the background, using Bash `run_in_background`. While it runs, implement the shift function and V1, with unit tests (§4, items 2, 3 and 8).
5. **Sanity check** the full-179 run against the baseline (§5.1, step 2).
6. **Offline variants on 2024:** V1, then V2 (const and pbl), then V3 with its extrapolation choices, then V4 only if justified. Use **one iteration per variant or choice**. Log a fixed-format results block per iteration (§8).
7. **Choose** the winning variant and its settings on 2024 only. Write the reason in the log.
8. **Wire it into the runtime:** `sample(elevation=...)`, the info keys, the API, both CLIs, the docstrings and the README. Add tests §4, items 1, 4, 5, 6 and 7.
9. **Closed-loop check** through the real runtime (§5.1, step 4).
10. **Score 2025 once.** Score all 704 for the headline table. Put the outputs in `docs/results/global_gram_elev/`, a new directory with the same four csv files plus a short README line on which variant it is.
11. **Docs** (§7).
12. **Final regression:** every test from §2.5 plus the new ones. Check the default is bit-identical: a fixed (lat, lon, when, seed) with no elevation, compared with output saved in iteration 1.
13. **Final report** to the user (§10).

---

## 7. Docs to update when done

All docs keep their existing structure and style: short sections, tables, plain words.

1. **`docs/results/GLOBAL_EARTHGRAM_COMPARISON.md`:**
   - Add a section, e.g. "7. With the site-elevation shift (2026-12-0x)": the variant chosen, the 2024 vs 2025 split, the new overall and band tables, the per-station changes at the five named stations, the dz correlation before and after, and cov90.
   - Update §6 "What would improve it", item 1, to say it is done, with the result.
   - Do not edit the original baseline numbers; they are the record.
2. **`docs/results/GLOBAL_PROJECT_REPORT.md`:** update the summary bullets if the headline changes, the §5 limitation 2 ("No site elevation"), and §6 next step 1 (mark it done and link to the new section).
3. **`docs/plans/GLOBAL_PLAN.md`:** add a dated row to the decision log (§7 of that file) with the variant, the split, the result and the decision.
   - **This file uses CRLF line endings.** Preserve them: edit in a way that keeps `\r\n`, and check with `file` or a byte check afterwards.
4. **`docs/notes/Global work on supercomputer.md`:** in §16, close the open item "Site-elevation shift for the global runtime's bottom levels". Add a short §18 summary.
5. **`tempest_arknet/README.md`:** the new option, the new info keys, and what the heights mean with and without elevation. Give one example command line with `--elevation`.
6. **Docstrings:** the module docstring of `global_atmosphere.py`, and the `api.global_atmosphere` docstring.

---

## 8. Autonomous working loop: 30-minute iterations, 2-hour backups

**How this document reads the request "a 30 min improvement loop (2hr backup)":**
- Work proceeds in **iterations of about 30 minutes**. Each one makes one change or tests one hypothesis, measures it and logs it.
- **Every 2 hours** (every 4th iteration, and before any risky step) a **backup snapshot** is taken, so nothing is lost and a fresh agent can resume.

If you are running under `/loop` (dynamic, self-paced):
- schedule the next wake-up about 1,800 s after each iteration;
- while a long background job runs (the full-179 run or the closed-loop run), you are re-invoked when it finishes, so do not poll;
- set any fallback wake-up at the maximum the scheduler allows (it clamps at 3,600 s), never a short poll.

### 8.1 Each iteration (about 30 minutes)

1. **Read** the progress log's last block. It is your memory.
2. **State** one hypothesis or one task, from §6, in the log.
3. **Do it:** code, a test, or an offline variant scoring on 2024.
4. **Run** the relevant tests, at least the fast ones you touched.
5. **Log a fixed-format block:**
   - iteration number and timestamp;
   - what changed (files);
   - the commands run;
   - the key numbers: 2024 T 0–1 km Δ vs V0 with its interval; the u/v 0–1 km Δ; any significantly-worse cell; the big-dz station means; the |dz| < 150 group change; the dz correlation;
   - the decision: keep, drop or next;
   - the test counts.
6. **Decide what comes next.** If two consecutive iterations bring no improvement on 2024, move on to the next step in §6. Do not keep tuning.

### 8.2 Every 2 hours (and before step 8 and step 10 of §6)

- **Snapshot.** Copy every file you have changed or created (code, tests, scripts, docs, the progress log and the small result csvs) into a **new** directory `C:/Users/Senai/Tempest-ARKNET_backups/site_elev_<YYYYMMDD_HHMM>/`.
  - Keep the relative paths.
  - Include a `git diff` of tracked files as a patch file, and a list of the untracked files you added.
  - Never delete older snapshots.
  - Do not copy the large npz files. Record their paths, sizes and sha256 instead.
- **Restore point.** Write in the log: "snapshot N at <path>; state: <one line>".
- **Self-review.** Re-read §0 and §5.4 and check you have not drifted:
  - Did a default change?
  - Did you look at 2025?
  - Did you touch the bundle?

### 8.3 The progress log

- **File:** `docs/agent/handovers/PROGRESS_2026-12-01_site_elevation.md`.
- It is append-only. It starts with the test counts and baseline numbers, and gets one block per iteration.
- **A fresh agent picking this up must be able to continue from it alone.**

### 8.4 Stop conditions

Stop and write the final report when any of these is true:
- the definition of done (§9) is met;
- **16 iterations** (about 8 hours) have passed. Report where you got to and what is left;
- a blocker needs the user. Examples: missing data files, a test that failed before your change, a non-deterministic baseline you cannot explain, a hook refusing a needed action, or disk space. Disk is about 117 GB free; the backup tar is 1.6 GB.

When blocked, write the blocker in the log, take a snapshot, and end with **all** the commands or actions the user must take, listed together at the start of the message (the user's standing preference). Do not loop on a failing action more than twice.

---

## 9. Definition of done

- [ ] The opt-in `elevation` works in `GlobalAtmosphere.sample`, `tempest_arknet.api.global_atmosphere`, `python -m tempest.output.global_atmosphere --elevation` and `python -m tempest_arknet global --elevation`.
- [ ] The default (no elevation) is bit-identical to before; there is a test for it.
- [ ] The new info keys are in place (R2), and `ground_m` is unchanged.
- [ ] The variant was chosen on 2024 and confirmed once on 2025, with the 2025 scorings logged.
- [ ] The §5.4 "must" criteria are met, or a documented negative result with nothing made default.
- [ ] Results are in `docs/results/global_gram_elev/`. The baseline files are untouched; verify their sha256 against iteration 1.
- [ ] The closed-loop runtime run matches the offline evaluation.
- [ ] All pre-existing tests pass (same counts as iteration 1), plus the new tests.
- [ ] The docs in §7 are updated, and the CRLF in GLOBAL_PLAN.md is preserved.
- [ ] The final snapshot is taken, and the progress log is complete.
- [ ] No commits, no 2026 data, no SU, no bundle changes, no deletions.
- [ ] The final report to the user is written (§10).

---

## 10. Final report to the user (format)

Keep it short and plain. Put actions for the user first.

1. **Anything the user must do:**
   - files to delete, if you left scratch leftovers (with exact paths);
   - a suggested commit command for them to run, if they want to commit;
   - anything that was blocked.
2. **One-paragraph answer:** which variant, and what it changed: the T 0–1 km Δ, the three big-dz stations, the overall CRPS before and after vs GRAM and vs clim. Give 2025 numbers and all-704 numbers.
3. **A table:** baseline vs new, for u, v and T overall, and the 0–1 km band, against GRAM and clim.
4. **What is new for users:** the option, the info keys, and one example.
5. **Files changed or added**, as a list.
6. **What was not checked, and the risks.** For example: RH was not scored against GRAM; the shift is an extrapolation for |dz| > 1 km; the sample is only 3 big-dz stations; any 2025 re-looks.

---

## 11. Known risks and traps

- **Small n.** Only 3 stations have |dz| ≥ 300 m, and only 22 per year have 8 cases. Per-station gains are noisy. Prefer simple physics (V1 or V3 with standard choices) over tuned knobs, and do not claim significance you do not have.
- **The blend already pulls toward a 2° table at grid height.** Shifting after the blend is consistent, but if the blend weight is high at a station, the shift acts on a mostly-climatology column. That is fine; just note `blend_w` for the big-dz stations in the log.
- **RH after the T shift:** keep the dew point, as in the regional AU-9 rule, and clip. Super-saturation or zero RH after extrapolation is a sign of a bad lapse choice.
- **Wind below the grid ground** (V3): there is no information there. Do not invent shear. Holding or log-reducing the 10 m wind is the most you can defend.
- **Station elevation in IGRA metadata** can be wrong by tens of metres. That does not matter at the big-dz sites.
- **Determinism:** the offline method depends on the seed giving the same draws. If ONNX Runtime threads or the bundle produce tiny differences, use a tolerance, not equality, and say so.
- **Windows and Git Bash:** paths need forward slashes. Long runs should go to the background with output logged to a file. Do not use PowerShell syntax in the Bash tool.
- **The `.tmp.driveupload/` folder** in the repo is not yours. Ignore it and do not add it to snapshots.
- **Hooks block `rm` and `git checkout --`.** Use new names.
