# Tempest roadmap (external-review copy)

This is the plan in outline, for reviewers of the code on this branch. The full experiment logs are in `docs/` (see `README.md`), and the current order of work is in `docs/MASTER_PLAN.md`, section 7. `TRIED.md` lists ideas already tried; `RESEARCH_BRIEF.md` gives the measured scoreboard and weaknesses. Review the **code** against this plan: correctness, leakage between training and test data, numerical problems, and anything that would make the stages below fail or mislead.

## Versions

- **Tempest 1.001 "Initial Tempest"**: the current system (`tempest_arknet.MODEL_VERSION`, kept separate from the pip version):
  - regional climate and forecast models;
  - a global 0–18 km column generator;
  - calibration and post-processing.
- **1.00x**: post-processing improvements to 1.001. Each ships only after a local test shows it is not worse.
- **Tempest 2**: a rebuilt global generator from the ground to 80 km. It must:
  - be better than or equal to Tempest 1.001 in every check 1.001 can be scored on;
  - remove every advantage of the reference engineering atmosphere model (NASA Earth-GRAM 2016).

## What Tempest 2 adds

- One generator for the whole column from 0 to 80 km: a finer grid through the tropopause and a coarser grid above.
- Stratospheric drivers as inputs (QBO, polar vortex, solar activity), using data only up to the end of the training period.
- Better vertical structure of the members (profile shape, cold point, jet maximum).
- Winds and shear at the real site elevation.
- Calibration per height and latitude band.
- Tools the reference model has: trajectory mode, composition (species), and a dispersion scaling option.

## How the work is done

1. Every idea is tried first on a small local bench, with a reduced training set and a short training run. Its settings are fixed there before any cluster time is spent.
2. A short, capped cluster trial confirms each fixed recipe. Only then does a full run follow.
3. Pass/fail gates are written before scoring. Results are never overwritten. Failures are reported, not dropped.
4. Locked data:
   - a final test window that nothing is tuned on;
   - held-out places;
   - training years that end before the test years.

   The code enforces these locks (`tempest/geo/holdout.py`, the year guards in the builders and fitters).

## Stages

| Stage | Content |
|---|---|
| R0 | locks, baselines, data checks |
| R1 | the 0–80 km training store |
| R2 | 0–18 km fixes, each as a separate trial |
| R3 | the 0–80 km generator |
| R4 | calibration and balloon correction |
| R5 | unseen places; tool features (trajectory, species, dispersion scaling) |
| R6 | comparison with the reference model and with 1.001; validation report |

## What we want from a review

- Bugs: a concrete input that gives a wrong output or a crash.
- Leakage: any path by which test years, held-out places or future data reach training, fitting or selection.
- Statistical errors in scoring: CRPS, variogram score, coverage, bootstrap.
- Physical inconsistencies in the outputs (units, height references, hydrostatic and gas-law consistency).

Read `GEMINI.md` first: it lists choices that have already been checked and are deliberate.
