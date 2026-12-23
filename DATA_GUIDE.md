# Data guide (gemini-research branch)

**Slimmed on 2026-12-23 to about 40 MiB** so that a sandbox can sync it. Left out, although text below may still name them: `bundles/`, data files under `data/kit/`, `results/realism/`, `results/MF_global/`, `flight_sim_trial/`, the `.npz` files under `docs/ideas/`, `docs/results/evidence/ledger.jsonl`, and in `data/condensed/` the files `dev_ensemble_summary.npz`, `b5_ensemble_summary.npz`, `t40_ensemble_summary.npz`, `training_curves.csv`, `results_latest.csv.gz`. If you need one, say so and it can be attached to the chat. Code that loads them will not run here.

This branch is kept under 100 MB and 5,000 files. The large arrays (full 100-member ensembles, satellite tables, the full score log) are replaced by small summaries in `data/condensed/`. Truth files, case lists, code, logs and research notes are here in full (logs are packed in `bundles/`).

**Heights of the 0-18 km benches (44, m above ground):** 10, 50, 100, 150, 200, 300, 500, 750, 1000, 1250, 1500, then every 500 m from 2000 to 18000.
**Units:** u, v in m/s, T in K, RH in the unit the bench script stores.
**Packing in `data/condensed/*.npz`:** integers, value x 100, gap = -32768, unless the table below gives another scale.

## What the data says so far

Read from `data/condensed/*_scores_by_height.csv` (CRPS relative to the station climatology; below 1 is better). Dev bench, recipe seed a, mean over the heights in each band:

| | 0-1 km | 1-5 km | 5-12 km | 12-18 km |
|---|---|---|---|---|
| u | 1.01 | 1.00 | .98 | .95 |
| v | .99 | 1.00 | 1.00 | 1.01 |
| T | .98 | .95 | .93 | .92 |

- Most of the skill over climatology is in temperature. The wind gain is small and sits in u above 5 km; v has none.
- Largest gains: T at 5-12 km in the tropics (.85) and at 12-18 km near the poles (.79). Weakest: tropical T at 0-1 km (1.04) and mid-latitude u at 0-1 km (1.03).
- Spread is too small at 12-18 km: spread / error is .88 for T and .94 for u, and the 5-95 % range holds 84 % of T soundings instead of 90 %.
- Averaged like this, the recipe and the raw generator score almost the same. The recipe's gains are small and need the paired tests in the ledger to show.
- On t40, station CHM00056029 has wind errors above 70 m/s and T errors near 20 K on a few soundings. They dominate the squared-error columns; cause not checked.

## Core files (complete)

| File | What |
|---|---|
| `data/kit/rebuild/{dev,b5,t40,sel,cn,arm,armfit}_truth*.npz`, `*_cases.csv` | balloon truth (case, height) and station details. dev = 44 stations, 2022-23, 1056 cases; b5 = same stations, 2019-21, 1538; t40 = 40 more stations, 2022-23, 596 |
| `docs/results/evidence/ledger.jsonl` | one line per compared pair: config difference and per-cell relative change with its interval |
| `docs/results/evidence/plan_rows.jsonl` | plan rows with rule, result and verdict. Exported before the newest rows; for those, read `docs/plans/V3_SPRINT_PLAN.md` |
| `data/kit/runs.jsonl` | every run |
| `docs/ideas/ideas.jsonl`, `docs/ideas/issues.jsonl` | ideas and open issues (`iss.21` lowest 30 m and `iss.22` parts that do not act as one draw are the newest) |
| `docs/results/report-2026-12-23.md`, `docs/results/scripts_report_2026-12-23/` | the issue report, with the script and log behind each number |
| `docs/gemini/` | how this branch is built and used, prompts, and a one-page state file |
| `data/kit/rebuild/aud105/tropo_clim_v2.npz` | monthly tropopause height, 7483 points |
| `docs/ideas/*/scripts_*/*.npz`, `data/kit/v3/{s11*,s1200,e0}/` | inputs and fitted parameters of single studies; see the script beside them or the plan row of the same id |

## Condensed files (`data/condensed/`)

| File | Replaces | Content |
|---|---|---|
| `dev_ensemble_summary.npz`, `b5_…`, `t40_…` | nine ensemble files | per case and height: `{arm}_{u,v,T}_{mean,sd,crps}`, and `_q` (5, 25, 50, 75, 95 %) for some arms. Arms: `clim` (station climatology), `raw_s100` (generator before post-processing), `recipe_a/b/c` (recipe of record, three seed draws), `meanswap_a` (mean-swap step only, b5) |
| `dev_recipe_a_members20.npz` | recipe seed a | the first 20 of 100 members, for work on whole profiles |
| `dev_level_correlations.npz` | same ensembles | 132 x 132 correlations between levels and variables (x 10000), for members and for truth minus ensemble mean |
| `{dev,b5,t40}_scores_by_height.csv` | same ensembles | CRPS, ratio to climatology, bias, error, spread and coverage by height and zone |
| `dev_clim_rh_summary.npz` | `dev_clim_rh` | RH climatology: mean, sd, quantiles |
| `results_latest.csv.gz` | `results.jsonl` (182,378 rows) | the latest row of every table, variant and metric (70,056). `rel` is the change against `base`, negative is better |
| `results_digest.csv`, `results_tables.csv` | same | better / worse / tie counts and CRPS change per variant; table names by `table_id` |
| `igra_blh_quantiles.npz` | 3.95 M balloon boundary-layer depths, 2015-23 | 10-90 % quantiles in whole metres by station, month and 3 h bin |
| `blh_clim_3hourly.npz` | `d22_clim_v1` | boundary-layer depth climatology every 3 h; `blh_med` is metres / 5, `h_up_mean` whole metres |
| `metop_T_8_18.npz` | `ro_metop_T_8_18` | every third radio-occultation profile, dry T, 8-18 km |
| `era5_ml_columns_2023.npz` | `v3_17_truth_cache` | every eighth ERA5 model-level column of 2023, plus mean and sd by latitude band and month |
| `upper_T_34_90km.npz` | matched MLS, SABER and lidar columns | a sample of profiles (`_T_x50` is x 50, `_lnrho_x1000` is log density x 1000) and mean, sd by 10 degree latitude band and month |
| `instrument_differences.csv` | `a_referee` | T difference between instrument pairs by place, season and height |
| `mls_balance_wind_monthly.npz` | `balance_wind_{fit,dev}_v2` | monthly mean and sd of winds derived from MLS heights (`_sd` is x 50) |
| `upper_wind_clim_34_80km.npz` | `e12d_wind_v{1,2,3}_clim` | upper wind climatology, three versions |
| `copulas_uvTq_44.npz` | `work_copulas` | rank-correlation matrices over the 44 heights and u, v, T, q (x 10000) |
| `flight_atmospheres_by_height.csv`, `flight_turbulence_by_height.csv` | flight-validation input ensembles | mean and sd of each field by height; turbulence size, tails and autocorrelation |
| `pirep_icing_counts.csv` | three pilot-report match tables | icing report counts by severity, height, T and RH |
| `training_curves.csv` | about 450 training logs | per run and step, mean over the trained members: train and validation loss, learning rate, gradient, and CRPS, spread / skill and bias by variable. Settings of each run are in `configs/` |
| `baseline_telemetry_every20.csv` | baseline flight telemetry | every 20th time step |

Scripts that read the original files will not run on this branch; they show how each number was made.

## Bundles (`bundles/`)

To stay under a 5,000-file import limit, 5,296 run logs and queue scripts are packed into 41 plain text files. Nothing is shortened. A path such as `data/kit/v3/gxs/score_x.log` in the notes, ledger or plan may therefore be in a bundle: `bundles/INDEX.csv` gives its bundle and line. Each file starts with a line `##### FILE: <original path>`. Bundles are named after the folder the files came from, ending in `.logs` or `.scripts`.

To put them back as separate files:

```python
import re, glob, pathlib
for f in glob.glob("bundles/*.txt"):
    parts = re.split(rb"(?m)^##### FILE: (.+)\n", pathlib.Path(f).read_bytes())
    for name, body in zip(parts[1::2], parts[2::2]):
        p = pathlib.Path(name.decode())
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body[:-1])
```

## Loading and scoring

```python
import numpy as np
t = np.load("data/kit/rebuild/dev_truth.npz")
s = np.load("data/condensed/dev_recipe_a_members20.npz")
row = {c: i for i, c in enumerate(t["case"])}
truth = t["T"][[row[c] for c in s["case"]]]                        # (case, height), same order as the members
m = np.where(s["T"] == -32768, np.nan, s["T"] / 100.0)             # (case, member, height)
print(np.nanmean(m.mean(1) - truth, axis=0))                       # mean T error by height
```

## Left out on purpose

- The originals of the condensed files, training sets, raw downloads and checkpoints.
- Everything from 2024 on, and holdout places: locked for the final test. `dev_cases.csv` lists 1584 cases; the 528 from 2024 are not in the arrays.
- Earth-GRAM values. Rows that compare against it carry only better / worse / tie.
- MERRA-2 data.

**Rules for any analysis:** fit on 2021 and earlier, judge on 2022-23, use station-block uncertainty, and count a gain only if it holds on all three seeds.
