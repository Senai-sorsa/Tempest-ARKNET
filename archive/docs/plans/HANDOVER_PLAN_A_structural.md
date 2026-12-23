# Plan A: structural fixes AUD-105 / AUD-112 / AUD-060 (2026-12-11)

These fixes come from the user's message of 2026-12-11 ("make these structural fixes to the system (i appove anything you need to do as long as it doesn't a damage my computer)"). Rules: `HANDOVER_RULES_AND_LOCKS.md`.

**Status:**
- AUD-112 and AUD-060 are done and verified.
- AUD-105 has its code, test and measurement done. The retrain is still open.
- **None of the three is logged yet** (no §7 row, no REBUILD section, no To-do line). Do that first; ids 0mb / 0mc / 0md are suggested.

---

## AUD-112: obsop mixer leakage guard. DONE

### User's instructions
1. Make 2021 the hard limit; going higher needs an explicit flag.
2. Add `holdout.check(row_time)` and drop `locked_mask` rows before sampling.
3. Make `draw_probs` raise when `w.sum()==0`.
4. Re-scan the mix files on disk.

### Done in `scripts/global/build_obsop_mix.py`
- **Guard:**
  ```python
  if a.max_year > 2023 or (a.max_year > 2021 and not a.allow_dev_years):
      raise SystemExit(...)
  ```
  The new flag is `--allow-dev-years`.
- **`held(d)`:** builds a `locked_mask` on the cond lat/lon. It prints the drop count. Both the fk and pool selections use `& ~held(...)`.
- **`draw_probs`:** raises `ValueError` when the weight sum is ≤ 0.
- **Final check:** `check(lat, lon, row_time, what=a.dst)` runs after the last assert.
- **Self-check:** with every row polar and weight 0, the build raises.
- **Verified:**
  - 2022 is refused without the flag;
  - 2024 is refused even with it;
  - the zero-weight error fires.
- **Scan** (scratchpad `scan_mix.py`):
  - all 6 `data/train/rebuild_obsop_mix*.npz` cover years 1991-2021, with the last time 2021-12-31T18;
  - 0 rows are at or after CUTOFF, and 0 rows are locked;
  - each `_ee` overlay matches its base's lat/lon.
  - Draws on clean data are unchanged.

### To do
- Log it: §7 row, REBUILD section, To-do line.
- Optional: copy `scan_mix.py` to `data/kit/rebuild/aud112_scan_mix.py` so it lasts, and save its output as `aud112/scan.log`.

---

## AUD-060: index forecast calendar. DONE

### User's instructions
1. Reindex to a full monthly calendar with `pd.date_range(freq="MS")`.
2. Drop only origins whose lag window or target holds a NaN.
3. Add a test that deletes one month.
4. Check that draws are byte-identical on today's table (561 months, 1980-01 to 2026-09).

### Done in `tempest/ingest/index_forecast.py`
The pre-patch copy is at scratchpad `index_forecast_before.py`.
- **`calendar(tab)`:**
  - de-duplicates the index;
  - reindexes from the first complete month to the last;
  - raises if there is no complete month.
- **`_complete(tab, idx, horizon)`** masks out an origin when any of its LAGS = 6 lag months, or its target, holds a NaN.
- `_qbo_sd` skips NaNs.
- **`fit`:**
  - uses the calendar;
  - raises on an incomplete own window, or when pos < LAGS-1;
  - drops only incomplete origins;
  - returns `org`.
- **`draw` and `draw_lag`:**
  - use the calendar;
  - `draw_lag` pairs residuals by origin with `np.intersect1d`;
  - it raises on a NaN observed ONI.

### Tests and checks
- **New test:** `tests/test_index_forecast.py::test_a_missing_month_keeps_lags_and_targets_on_their_dates`.
- **Test run:** 10 passed, together with `test_au16_oni_lag` and `test_au8_index_parity`.
- **Byte-identical draw and draw_lag:** 30 origin×horizon cases matched against the old module (scratchpad `idx_ident.py`).

### Open
- `tempest_weather/sources/indices.py` (the tool's numpy copy) was **not** changed. Its parity test covers only the gap-free snapshot.
  - Small follow-up: either port `calendar` and `_complete` into it, or add a gap test there.
  - The parity test must stay green.
- Log it.

---

## AUD-105: tropopause next-level rule. CODE DONE, RETRAIN OPEN

### User's instructions
1. Measure first.
2. Make both versions take the next level up when no level lies within 2 km.
3. Write the refit to a new file such as `tropo_clim_v2.npz`. Never overwrite the bundle file.
4. Compare v1 vs v2 by latitude band and month: share of points that move, median shift, largest shift.
5. If almost nothing moves, close it as a known limit and keep v1.
6. If the subtropics move a lot, rebuild the training tables with v2, retrain on the opt-in route, and bench against the current best on DEV 2022-23 with the usual seed rule.
7. Settle this before the 28.5 freeze.

### Why
The store has 13 levels. The gaps are wide:
- 150→100 hPa is about 2.5 km;
- 100→50 hPa is about 4.2 km.

The 2-km WMO window therefore never reaches the next level, and v1 can never pick 150 or 100 hPa.

### Done
- **Code:** opt-in `next_level=True` in `tempest/geo/tropo_clim.py` and `tempest/calibrate/tropo.py`. The default is v1, unchanged.
- **Test:** `tests/test_tropo_next_level.py` (2 passed). On the subtropical column, v2 gives 13.6 km and v1 does not; the two implementations agree on 300 noisy columns.
- **Comparison:** `data/kit/rebuild/aud105_compare.py`, output in `data/kit/rebuild/aud105/compare.log`.
  - The v1 refit equals the bundle exactly (max diff 0).
  - Share of point-months moving > 250 m:

    | Band | Share moving | Median shift | Largest shift |
    |---|---|---|---|
    | Tropics | 0 % | — | 100 m |
    | Subtropics 15-35° | 5-13 % by month (10 % overall) | −2400 m | 5700 m |
    | Mid-latitudes 35-60° | 0-10 % (summer 9-10 %) | −2400 m | — |
    | Polar | Aug 10 %, Sep 7 % | −6000 m | — |
    | All | 4.8 % | −2400 m | — |

  - Band medians are unchanged.
- **Decision under the user's rule:** the subtropics move a lot, so **step 6 applies**.

### Next steps (in order)
1. **Write v2:** run the climatology build with `next_level=True` into a **new** file, `data/kit/rebuild/aud105/tropo_clim_v2.npz`. Check where `aud105_compare.py` builds v2 and reuse that path. Never touch the bundle's `tropo_clim.npz`.
2. **Find the consumers:**
   - `tempest/generator/build_global.py` (`--ztrop`, lookup around line 168);
   - `scripts/global/build_balloon_ft.py` (`--ztrop`, default `data/pack_home/x/results_G4_v3_.../tropo_clim.npz`, lines 88/129);
   - `tempest/output/global_atmosphere.py:150/179` (runtime load from the bundle);
   - `tempest/geo/koppen.py:66`;
   - `scripts/global/g2-g5.sh` and `pack_results.sh`.
   - The feature path is the input "height above tropopause / ztrop". Find which rebuild tables carry it: grep `ztrop` in `scripts/global/rebuild_*.py` and `tempest/generator/features.py`.
3. **Rebuild tables:** rebuild the training and DEV tables of the **current best** recipe with `--ztrop .../tropo_clim_v2.npz`, under new filenames (suffix `_tp2`). Fit years must stay ≤ 2021.
4. **Retrain on the opt-in route:**
   - the GX22k recipe (`gx22k_tfade3`) with the v2 tables;
   - seeds 100 and 200 first, then 0 if those two disagree;
   - names `gx22k_tp2_s100` / `_s200`.
   - Heavy GPU: start only with RAM ≥ 4 GB free and GPU < 80 C.
5. **Bench:**
   - `rebuild_bench.py model gx22k_tp2_s100` against `gx22k_tfade3_s100` on DEV 2022-23;
   - then the stack (`StackAtmosphere` / `SC.with_cm1c(..., v3=True)`).
6. **Pass rule (write it before the run):**
   - seed mean: no cell > 0.3 pt worse with CI > 0;
   - subtropical-station T 12-18 km and tw T tails 12-18 km no worse;
   - adopt only if at least one 12-18 km cell is ≥ 0.5 pt better with CI < 0.
   - Otherwise close it: v1 stays, and v2 is documented as a known limit.
7. **Optional truth check:** compare WMO tropopause heights from GRUAN or IGRA sondes ≤ 2021 at subtropical stations against the v1 and v2 lookups.
   - The raw BUFR T extract (`data/kit/rebuild/gx21_raw_t/*.npz`) has no lon, so use the IGRA station table: `sid` → lat/lon.
   - Rule: v2 MAE < v1 MAE in the subtropics.
8. **Runtime:** if v2 wins, wire it in as opt-in (a new bundle file `tropo_clim_v2.npz` in a NEW bundle directory). Queue the default flip in `Questionstoasklater.md`.
9. **Deadline:** settled before the 28.5 freeze.
