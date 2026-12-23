# To make a research paper

What still has to be done before Tempest-ARKNET V2 (0-18 km) and its experiments and comparisons are publishable. Written 2026-12-04 at the end of the T59 series (adopted candidate T59p).

## Verdict

- **Worth publishing:** yes, as an applied atmospheric-science / aerospace paper.
- **Not:** an AI-methods breakthrough, and it should not be pitched as one.
- **Main result to report:** T59p vs Earth-GRAM 2026 (GRAM Suite 2.2.0, MERRA-2), scored the same way on the same profiles: 21 better / 14 tie / 0 worse on DEV 2022-23.
- **Biggest single risk:** publishing before the locked holdout test (G6) has been run.

## Weaknesses to fix (in order of importance)

### 1. DEV has been used many times

- Dozens of T- and H-series variants were chosen by scoring on DEV 2022-23, so the DEV numbers are optimistic (selection bias).
- **Fix:** freeze the final model and config first, then run the locked holdout **once**:
  - G6;
  - holdout stations and sites in `configs/global_holdout.toml`;
  - `TEMPEST_FINAL_GLOBAL=1` set only at that point.
- Report that number as the headline. Report DEV only as development results.
- Do not tune anything after seeing the holdout.

### 2. Climatology is a weak baseline, and station climatology still beats the model in places

- Beating Earth-GRAM is necessary but not impressive on its own.
- The station's own climatology still beats the model:
  - on RH by 3-12 %;
  - on u at 0-1 km by about 2.3 %.
- A reviewer will ask: "why not just use station climatology?"
- **Fix:** make the case directly. The case needs to show:
  - skill at places with no station (the holdout sites);
  - calibrated ensembles (spread vs error, CRPS, PIT);
  - physically consistent full profiles (shear, lapse rate, correlated winds), not level-by-level means;
  - forecast skill (Mode F) that climatology cannot have.
- Add station climatology as an explicit baseline in every results table.

### 3. No weather-forecast baseline for Mode F

- For forecasts, the obvious baselines are GFS / GEFS (and ECMWF HRES/ENS where available).
- **Fix:** add at least one, scored at the same times, leads and heights:
  - GEFS v12 reforecast;
  - or the GFS 0.25° archive at the bench case times.
- These are already on the download list (`docs/plans/DATA_TO_GET.md`).

### 4. Single runs, no error bars

- Win/tie/loss counts and % gaps are given without uncertainty.
- **Fix:** add confidence intervals:
  - bootstrap over launch days or soundings (block bootstrap for autocorrelation);
  - say what "tie" means statistically;
  - where affordable, report seed-to-seed spread for the adopted model (several training seeds).

### 5. Results rest on one DEV window

- 2022-23 is one two-year period, with its own ENSO / QBO phases.
- **Fix:** state this limitation. If the locks allow it, show the result is stable across seasons and regions (split the DEV and holdout results by season and WMO region).

### 6. Possible sonde biases in the truth

- T59a showed that sonde temperature departures above 1 km hurt T at 5-12 km, probably because of sonde temperature bias.
- IGRA RH above ~10 km is unreliable.
- **Fix:** say which truth is used where. If possible, check against GRUAN bias-corrected reference sondes (D11 in `DATA_TO_GET.md`), especially for RH.

### 7. Earth-GRAM version parity

- The measured comparison is GRAM Suite 2.2.0 with MERRA-2. 2024b was used as a proxy below 40 km earlier, and 2026-only features are credited at their published values.
- **Fix:** state exactly which GRAM version, inputs and options were run. State which numbers are measured and which are taken from publications.
- Keep the Earth-GRAM files themselves out of the repo and the paper supplement; they are a licensed / gift install.

### 8. Novelty must be framed honestly

- The methods are established in weather AI: an ML generator trained on reanalysis, fine-tuned on balloons, then calibrated.
- What is new is the application and the evaluation:
  - learned atmosphere models measured head-to-head against the engineering standard (GRAM);
  - on the measures launch providers use;
  - with a strict, locked holdout.
- **General lesson worth one paragraph:** near the ground, a large learned model struggles to beat a well-made local climatology. The bottleneck is data, not model size (high-res sondes, lidar and profiler winds are the next step).

## Strengths to keep and show

- Strict evaluation rules, fixed early:
  - locked holdout stations and sites;
  - train ≤ 2021, DEV 2022-23, later years blind;
  - results never overwritten.
- A full experiment log including the NULL and FAIL results (H1a / H1b, T59s, the fade-seam finding). Use it as the methods appendix: it shows where learned models do and do not help.
- A working package (`tempest_arknet`, ONNX export, flight-sim hooks) that slots into the trajectory and dispersion workflows that use Earth-GRAM today.

## Suggested order of work

1. Freeze T59p (or its successor) and the scoring code.
2. Add the station-climatology and forecast (GEFS / GFS) baselines.
3. Add bootstrap confidence intervals to every comparison.
4. Run G6 (the locked holdout) once.
5. Write the paper:
   - DEV results as development;
   - G6 as the headline;
   - the experiment log as an appendix.

## Possible venues

- AIAA Journal of Spacecraft and Rockets: the launch / dispersion angle.
- AMS Journal of Applied Meteorology and Climatology, or AMS Artificial Intelligence for the Earth Systems.
- Faster: a NeurIPS / ICLR climate-and-AI workshop paper as an early marker.
