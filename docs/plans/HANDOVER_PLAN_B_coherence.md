# Plan B: time coherence improvements 1-4 (2026-12-11)

**Source.** The user pasted a list and approved it: "Move forward with the various imrpovmetns you have listed here - work in parralel".

**Background.**
- R8-S1 (0m2) and R9-S1 (0m3) were fitted and passed, but nothing used them.
- The AR(1) idea (INNOVATIVE_IDEAS #6) was not started.
- `tempest_weather/api.py:atmosphere_sequence` carries this shortcut note (around line 642): "forecast-mode hours are tied with the ERA5 climate lag table, not forecast-error lags".

Rules: `HANDOVER_RULES_AND_LOCKS.md`. Each step gets up to 10 variants, and each pass rule is set before its run.

---

## Step 1: R8-S1 fine-scale law in coherence.py. CODE DONE, SCORE OPEN

### User's text
> R8-S1 law in coherence.py as an opt-in replacement for the nugget's time behaviour (fine-scale only). Score against the SGP Doppler lidar (15 min) and the 915 MHz profiler (hourly). Rule: within 0.10 of observed lag correlation. A MAF/HDX 2022-23 hourly NVW download is allowed if C: stays at or above 30 GB.

### Done
- **Pre-patch backups** (scratchpad): `coherence_before.py`, `api_before.py`.
- **`tempest_weather/coherence.py`:**
  - added `FINE_LAW` (the 0m2 law per band):
    - 0-1 km: `ou_floor` with tau 95 min, a 0.48, b 0.40;
    - 1-2 km: `ou2` with 5 / 79 min, fast share 0.30;
    - 2-3 km: `ou2` with 5 / 69 min, fast share 0.40;
  - added `fine_rho(heights, t_min)`. Shortcut: above 3 km it reuses the 2-3 km law.
  - `_chol_by_column(..., fine=None)`: the nugget mix `R = k R + (1-k) F` uses `F = I` by default, so the default is unchanged. With `fine` set, F is the fine-law lag matrix per column.
  - `sequence(..., fine=None)` passes it through.
- **`tempest_weather/api.py`:**
  - new option `OPTIONS["coherence_fine_law"] = False`;
  - in `atmosphere_sequence`, when the option is on and `kap_full` is set, `reg_kw["fine"] = _fine`;
  - `_fine` fills only the u and v columns (`[:nh]`, `[nh:2nh]`) with `fine_rho(_core.HEIGHTS, 60*lag_h)`;
  - T, RH and the surface columns keep the instant re-draw.
- **Test:** `tests/test_coherence_fine.py` (1 passed). It checks:
  - the law values;
  - the default is bit-for-bit (same L and the same sequence);
  - the fine law raises cross-hour correlation;
  - marginal drift is ≤ the default's + 0.01.
- **Regression:** 47 related tests passed.

### Score (next action)
New script `data/kit/rebuild/fr13_coh_wire.py`. Read-only, with a self-check.

**Truth:**
- SGP C1 Doppler lidar `sgpdlprofwind4news`, DEV 2022-23 only.
- Reuse the `fr13_decor.py` helpers: loader, thin-15, QC 1 m/s.
- Interpolate the lidar to the model `HEIGHTS` ≤ 3.25 km (10, 50, 100, 150, 200, 300, 500, 750, 1000, 1250, 1500, 2000, 2500, 3000 m). **The coarsening must come first:** the 44-level grid is coarse, so the truth has to be seen on the same grid.
- Then take the fine residual (value minus a 500 m running mean, HALF_M 250) and the lag correlation at 15, 30, 60 and 120 min, per band 0-1, 1-2 and 2-3 km. Use the 0m2 accumulation method (`Acc`).

**Model:**
- `api.atmosphere_sequence(36.605, -97.485, when, offsets=(0, .25, .5, 1, 2), n=512)` on about 24 DEV days at about 17 UTC. Check how `when` must be passed.
- Run it with `coherence_fine_law` off and on.
- Apply the same coarse-grid residual and lag correlation, pooled over cases and members.

**Profiler cross-check:** the 915 MHz hourly profiler on disk, lags 60 and 120 min. Report only.

**PASS (set before the run):** with the option on, |model − truth| ≤ 0.10 at every lag × band on DEV.
- Also report the option-off numbers. It should fail, or the change has no point.

**If it fails, variants (≤ 10):**
1. refit the law on the coarse grid (VAL 2018-21, fit 2010-17);
2. apply it to T as well;
3. use fine-law weight k instead of 1-k;
4. add the per-band tau scaled for the coarse residual;
5. and so on.

**Optional download:** MAF/HDX 2022-23 hourly NVW (NEXRAD VAD) as a second truth site. Allowed only if C: stays ≥ 30 GB, and never for 2024 (`nexrad_nvw_t3` is locked).

**Log:** §7 row, REBUILD section, To-do line, and a FINISHING FR-13 note.
- If it passes, queue the default flip of `coherence_fine_law` in `Questionstoasklater.md`.

---

## Step 2: Mode F lag table from forecast errors. NOT STARTED

### User's text
> Mode F lag table from forecast errors, replacing the shortcut note at tempest_weather/api.py atmosphere_sequence. First check whether Mode F stores errors hourly or only at 6-24 h steps.

### Steps
1. **Read-only check.** Look in `tempest/forecast/modeF_global.py` and `modeF_global_eval.py`, and in the Mode F eval outputs under `data/kit/` and `results/`:
   - Are forecast errors (forecast minus truth) stored per lead hour, or only at 6 / 12 / 24 h?
   - Which leads exist? The GEFS store is 6-hourly; check the HRES too.
   - Write the answer into the §7 row first.
2. **If only 6-24 h steps exist:**
   - Build the lag table from error autocorrelation across successive leads of the same run: corr(e(t), e(t+Δ)) for Δ = 6, 12 and 24 h, per var × band.
   - Use fit years ≤ 2021 (GEFS 2018-19 reforecast or HRES 2016-20).
   - Interpolate to hourly with an OU law fitted through the 6 h points. Write this as a shortcut note.
3. **Wire it opt-in:** `OPTIONS["coherence_modef_lag"] = False`. When the mode is forecast and the option is on, `atmosphere_sequence` uses this table instead of the ERA5 climate lag.
   - Default bit-for-bit, plus a test.
4. **Score:** DEV 2022 HRES, Mode F error pairs at lags 6 and 12 h.
   - PASS: |model lag corr − observed error lag corr| ≤ 0.10 in every var × band.
   - Only **one Mode F eval at a time**.

---

## Step 3: latent AR(1) on the generator noise (INNOVATIVE_IDEAS #6). CONDITIONAL

### User's text
> Latent AR(1) on the generator noise (INNOVATIVE_IDEAS #6), only if 1 and 2 leave a gap. Single-time accuracy must stay unchanged, and the 1 h and 6 h lag scores must improve.

### Gate
Start this step only if step 1 or step 2 leaves a cell outside 0.10 after its variants.

### Method
- z_t = ρ z_{t-1} + sqrt(1-ρ²) ε. The marginal stays N(0, I), so single-time draws are distributed exactly as before. Check bit-for-bit at ρ = 0.
- Fit ρ per hour step on ≤ 2021 data.

### PASS
- Single-time CRPS on DEV is unchanged (within ±0.1 pt, CI covering 0).
- The 1 h and 6 h lag scores improve: |err| goes down in every band, and none gets worse.

---

## Step 4: cheap vertical check. DONE 0ml: FAIL (no tie) -> calibration item (F3 / I12b)

### User's text
> A cheap vertical check: does the network's own vertical structure without the shuffle tie the shipped stack? Otherwise treat the shear tail as calibration. "F3" in MODEF_IDEAS is the Student-t head.

### Method
- Bench the generator's raw members with **no Schaake or balloon-rank shuffle** (shuffle or reorder off) against the shipped stack on DEV 2022-23.
- Cells: shear CRPS, variogram, and tw speed and shear tails.
- Two seeds.

### PASS (tie)
Every cell within ±0.3 pt, or CI covering 0.
- If it ties, the network's own vertical structure is enough.
- If it doesn't, write the shear tail up as a calibration item (link MODEF_IDEAS F3 = Student-t head; I12 / I12b).
