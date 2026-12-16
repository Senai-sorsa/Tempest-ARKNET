# Global mode F: a corrected 0–10 day forecast anywhere (HRES → ERA5)

Work of 2026-12-01 (handover `docs/agent/handovers/HANDOVER_2026-12-01_global_modeF.md`, log
`PROGRESS_2026-12-01_global_modeF.md`). The outputs are in `docs/results/global_modeF/`. The shipped bundle is `models/global/modeF_v1/`.
**Gate: PASS.** All choices were made on 2021 and written down before 2022 was scored once.

## Setup

| | |
|---|---|
| Input | The deterministic ECMWF HRES forecast, from the WB2 archive, on pressure levels. It is converted to 44 heights above the grid ground by the same code the live path uses (R7). Leads are 0–240 h, daily. |
| Truth | ERA5, from the global store, at the same grid points. |
| Rows | `data/train/mfg_rows_p300.npz` has 2,399,138 rows (300 points per record, 2016–2022); the training years are 2016–2020, validation 2021, test 2022. The locked holdout stations were never read. No 2026 data was used. |
| Model | An MLP (width 1024, depth 3, dropout 0.1, cosine lr, 15 epochs; `results/MF_global/v4p300_do01.pt`), Gaussian mean and sd per column (u, v, T, RH × 44 heights), trained on CRPS. It was chosen on 2021 validation CRPS (0.3966) among the variants in the progress log. |
| Samples | A Gaussian copula per lead bin (0, 1–3, 4–6, 7–10 d), fitted on 2021 standardised errors, so the profiles are vertically coherent. The surface t2m and rh2m follow the lowest level (R5). |
| Baselines | **B1**: raw HRES as a point. **B2**: HRES + Gaussian, sd per column × lead (train years). **B3**: B2 + mean shift per column × lead × zone. **B4**: the global climate generator (`GlobalAtmosphere.sample`, bundle_v3) at the same place and time. |
| Scores | Gaussian or ensemble CRPS, with a 15° cell-block bootstrap (2,000 draws, 95 % interval). Zones: tropics \|lat\| < 23.5, mid, polar \|lat\| ≥ 60. Bands: 0–1, 1–5, 5–12 and 12–18 km. |

## Q1. Skill on ERA5, 2022 (test year, scored once)

Skill = 1 − CRPS_F / CRPS_baseline, global, all heights. Every u, v and T cell at days 1–10 has a 95 % interval below 0 against B3.

| lead d | u vs B3 | v vs B3 | T vs B3 | RH vs B3 | u vs B2 | T vs B2 | u vs B4 | v vs B4 | T vs B4 | RH vs B4 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 7.3 % | 6.5 % | 8.2 % | 34.2 % | 8.0 % | 7.9 % | 83 % | 82 % | 82 % | 62 % |
| 1 | 7.6 | 6.9 | 8.8 | 30.0 | 8.5 | 8.6 | 81 | 80 | 81 | 56 |
| 3 | 7.7 | 7.6 | 8.9 | 22.6 | 8.9 | 9.6 | 66 | 66 | 69 | 42 |
| 5 | 9.5 | 10.3 | 9.6 | 20.4 | 11.1 | 11.4 | 51 | 45 | 55 | 21 |
| 7 | 11.3 | 13.7 | 11.9 | 19.7 | 13.5 | 15.1 | 37 | 27 | 41 | 12 |
| 10 | 15.5 | 18.8 | 14.8 | 20.1 | 17.6 | 19.0 | 17 | 12 | 20 | 4 |

The B4 columns are scored on 108–166 cases per lead (zone cells down to 11) (the climate generator is slow). Against raw HRES as a point (B1) the
skill is 31–40 % for winds and T and 46–63 % for RH; most of that is just adding spread, which is why B2 and B3 are the
real tests.

**Crossover with climatology: none inside 0–240 h.** In 0 of 176 lead × variable × zone cells is F significantly worse than B4.
Four small cells (polar RH day 8, mid RH day 9, polar u and RH day 9; n = 18–65) are worse on the point estimate, and each of their intervals spans 0.
So the served range is the whole archive, 0–240 h.

**By zone, land/sea and band** (skill vs B3, %, days 1 / 5 / 10):

| group | u | v | T | RH |
|---|---|---|---|---|
| tropics | 8.0 / 8.9 / 10.5 | 6.7 / 9.2 / 15.6 | 10.9 / 10.8 / 11.6 | 21.7 / 17.5 / 17.5 |
| mid | 7.6 / 9.7 / 17.0 | 7.4 / 10.5 / 19.7 | 8.1 / 9.3 / 15.2 | 33.7 / 21.5 / 20.8 |
| polar | 6.1 / 9.8 / 18.1 | 5.9 / 11.3 / 19.7 | 5.7 / 8.9 / 16.5 | 40.3 / 23.7 / 24.0 |
| land | 6.6 / 9.6 / 16.0 | 6.4 / 10.8 / 18.4 | 8.7 / 9.7 / 14.1 | 31.9 / 21.9 / 20.4 |
| sea | 8.4 / 9.4 / 15.1 | 7.4 / 9.9 / 19.0 | 8.9 / 9.5 / 15.4 | 28.3 / 19.1 / 19.7 |
| 0–1 km | 17.8 / 15.0 / 20.1 | 15.0 / 15.1 / 22.3 | 15.9 / 12.7 / 15.4 | 30.1 / 27.2 / 26.9 |
| 1–5 km | 4.7 / 8.0 / 15.0 | 4.7 / 10.3 / 18.2 | 4.7 / 9.4 / 15.2 | 15.2 / 16.3 / 21.1 |
| 5–12 km | 5.7 / 9.8 / 16.7 | 5.6 / 10.7 / 19.7 | 5.5 / 8.7 / 15.3 | 30.0 / 14.8 / 14.2 |
| 12–18 km | 4.8 / 6.7 / 11.4 | 4.5 / 6.4 / 15.7 | 5.9 / 7.9 / 13.2 | 48.7 / 34.8 / 24.8 |

**Calibration (2022):** 90 % interval coverage is 0.87–0.90 at every lead (`calibration_2022.csv`), slightly narrow; T is the narrowest (mean 0.88).

## Q2. Unseen places (2021, spatial hold-out)

A second model, with the same configuration, was trained without four 30° longitude sectors (1, 4, 7, 10: 1,608,057 of 2,399,138
rows kept), then scored on those sectors in 2021. Across u, v and T, leads 1–10, and every zone, land/sea group and band (300 cells, recomputed from the two CSVs), the held-out model keeps
69–110 % of the in-sample model's skill vs B3 (median 91 %; u 92, v 93, T 89 %). It still beats B3, with the interval below 0, in all 300
cells (gate (c) needs ≥ 50 %). The run log's summary (min 66 %, 480 cells) used a wider cell set. Files: `q2_holdout_2021_scores.csv` and `q2_insample_2021_scores.csv`.

## Q3. Real balloons, 2022 (44 IGRA comparison stations)

There are 23,300–23,660 cases per band × variable: every HRES record whose valid hour matches a sounding at the station's nearest store point. Heights for the
balloon are above the launch site, and for the model above the grid ground (the per-station gap is in `balloon_stations_2022.csv`).
F is compared with B3; all leads are pooled; the interval is a station-block bootstrap.

| band | u skill | v skill | T skill |
|---|---|---|---|
| 0–1 km | 9.7 % | 11.3 % | 7.2 % |
| 1–5 km | 8.3 | 10.7 | 5.8 |
| 5–12 km | 10.3 | 12.4 | 5.9 |
| 12–18 km | 4.2 | 6.4 | 4.6 |

All 12 cells have the interval below 0. **Known weakness:** 6 of the per-lead-bin cells are significantly *worse* than B3,
by 1–2 % (day 0 at 1–5 km for u, v and T; day 0 at 5–12 km for v; days 1–3 for T at 1–5 km and 5–12 km). The 2021 development
run showed the same pattern, so it is real: at short leads in the free troposphere, the ERA5-trained correction slightly
over-corrects against balloons.

## Q4. NM/TX (2022, for the record)

These are the same rows as G3's box check (`q4_nmtx_2022.csv`). Skill is measured against the raw point forecast (1 − CRPS/MAE) at days 1/3/5/7:
u 0.30 / 0.32 / 0.33 / 0.36, T 0.30 / 0.31 / 0.30 / 0.33, RH 0.57 / 0.50 / 0.44 / 0.42. That is as good as or better than both
G3 box-trained correctors at every lead. It is not like-for-like with the shipped regional F-V2 (17 h solar, a different
target), so the result makes no claim against F-V2, and **the regional path stays in charge in NM/TX**.

## Q5. Live input

The runtime feeds the **deterministic IFS** (Open-Meteo `ecmwf_ifs025`), which matches training (M = 1). The ENS is never
fed (it is off-distribution, and no ENS archive exists locally). The live smoke test (5 places, +2 days) only checked the plumbing.
It was not scored.

## Q6. Vertical coherence (2022, shear CRPS of the 0–1 km and 1–5 km wind and T differences)

F with the copula beats the correlated B2 in 24/24 cells, and F with independent columns in 23/24 (one tie: v at 1–5 km, days 1–3). Example, u at 0–1 km, days 7–10:
B2_corr 1.83, F_indep 1.76, **F_copula 1.52** (`shear_2022.csv`).

## Gate and what is served

| Gate | Result |
|---|---|
| (a) beats B3, u/v/T, days 1–10 | pass (30/30 global cells and 90/90 zone cells with the interval below 0) |
| (b) not worse than climate | pass (0/176 cells significant); served 0–240 h |
| (c) unseen places ≥ 50 % of skill | pass (min 69 %) |
| (d) balloons, band × variable | pass (12/12); short-lead weakness noted above |
| (e) coherence | pass (24/24 vs B2_corr; 23/24 vs independent, one tie) |

- **Default, outside the regional (NM/TX) area:** `tempest_arknet.profile`, `monte_carlo` and `launch_window` in auto mode
  use the corrected forecast for launches −0.5 to 10 days ahead. The fallback is the raw ensemble, flagged
  (`global_forecast=False` turns this off). Decided 2026-12-01.
- **Opt-in:** `tempest_arknet.global_atmosphere(..., mode="forecast" | "auto")` and the CLI `global --mode ...`. With no
  arguments, `global_atmosphere` is unchanged (checked bit-identical).
- **Unchanged:** everything inside NM/TX.

## Limitations

- Leads beyond 10 days are not corrected (the archive stops at 240 h). The climate generator or the ensemble answers there.
- The input is the deterministic IFS only. The skill is against ERA5 at 0.25° grid boxes: a single balloon sees more variability.
- At short leads between 1 and 12 km, F is slightly worse than plain bias correction against balloons (Q3).
- The heights are above the grid ground. Launch-site routing moves the samples to the site elevation (`_core.site_shift`, as the regional
  tool does). `global_atmosphere(mode=...)` does not.
- Live skill has not been verified: that needs 2026 data, which this work was not allowed to touch.
- **High ground has no corrected forecast.** The IFS levels stop at 50 hPa (about 19–21 km), and the profile reaches 18 km above
  ground. Training therefore has no rows above 3.2 km of ground (99.9 % are below 2.7 km). Tibet, the Antarctic plateau and the South Pole raise a
  clear ValueError. Launch routing then falls back to the raw ensemble, and `global_atmosphere(mode="auto")` to the climate generator, both flagged.
- The B4 scores use 108–166 cases per lead globally, and as few as 11 in a zone cell.
