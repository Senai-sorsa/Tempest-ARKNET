# Balloon-trained extension above the model top (strat_v1)

**Status: release gate FAILED.** The extension ships as an opt-in only: `tempest_arknet.profile(..., extension="balloon")`.
The default (standard-atmosphere extension) is unchanged.

## What it is

- **Model:** a small MLP that outputs a conditional Gaussian (SiLU, 3×256 units), trained on masked Gaussian CRPS.
- **Inputs (21):**
  - position: latitude, longitude, elevation;
  - time: day of year, solar hour;
  - u, v and T at 16, 17 and 18 km above ground;
  - the QBO at 30 and 50 hPa.
- **Outputs:** the change from the 18 km value for u, v and T at 19–30 km (every 1 km), 32 km and 34 km above ground.
- **Joint draws:** sampled with a Gaussian copula fitted to the validation error correlation.
- **Above 34 km:** T follows the shape of the 1976 standard atmosphere, and u and v are held.
- **Data:** IGRA soundings.
  - Train: 1991–2022, at most 8000 per station; 2.93 M rows from 813 stations.
  - Validation: 2023.
  - Test: 2024–25.
  - The 44 comparison stations, and any station within 1° of them, are never used in training.
  - No 2026 data is used, and the QBO table stops at 2025-12.
- **Validation:** cov90 is 0.87–0.91. Removing the QBO raises CRPS from 0.281 to 0.294.
- **Files:**
  - bundle: `models/global/strat_v1/`
  - script: `scripts/global/strat_ext.py`
  - results: `results/STRAT_strat_v1/`

## Test results (2024–25, held-out stations)

**E1 (the true 16–18 km values given as inputs):**

| Compared with | Change in CRPS |
|---|---|
| Current extension | 49–87 % lower |
| Climatology | 3–38 % lower |

**E2 (end to end, using the model's own 16–18 km values):** 561 of 704 cases.

CRPS by height band as a ratio to GRAM (lower is better):

| var | band (km) | strat | current | GRAM | clim | strat bias | strat cov90 |
|---|---|---|---|---|---|---|---|
| u | 19–22 | **0.92** | 1.63 | 1 | 1.00 | +0.45 | 0.86 |
| u | 23–26 | **0.89** | 2.01 | 1 | 1.02 | +0.47 | 0.83 |
| u | 27–30 | **0.87** | 1.85 | 1 | 0.97 | +0.70 | 0.82 |
| u | 32–34 | **0.84** | 1.61 | 1 | 0.89 | +0.91 | 0.86 |
| v | 19–22 | **0.98** | 1.04 | 1 | 1.01 | −0.07 | 0.84 |
| v | 23–26 | **0.96** | 1.09 | 1 | 1.00 | −0.00 | 0.85 |
| v | 27–30 | 0.97 | 1.11 | 1 | **0.97** | +0.25 | 0.83 |
| v | 32–34 | **0.96** | 1.15 | 1 | 0.99 | +0.55 | 0.85 |
| T | 19–22 | 1.05 | 1.46 | **1** | 1.02 | +1.31 | **0.79** |
| T | 23–26 | **0.94** | 2.81 | 1 | 1.00 | +0.95 | 0.82 |
| T | 27–30 | **0.83** | 3.71 | 1 | 0.89 | +0.57 | 0.86 |
| T | 32–34 | **0.58** | 3.27 | 1 | 0.64 | +0.12 | 0.88 |

Against the alternatives:

- **Current extension:** beaten in every variable and band, by 5–82 %. The 95 % CIs exclude 0.
- **GRAM:**
  - u is 8–16 % lower (significant);
  - T is 17 % lower at 27–30 km and 42 % lower at 32–34 km (significant);
  - T at 19–22 km is 5 % worse, which is not significant.

## Gate (fixed before the test was run)

| Check | QBO as observed | QBO forecast 12 months ahead |
|---|---|---|
| Beats current in every var/band | pass | pass |
| Not significantly worse than GRAM | pass | **fail** (T at 19–22 km, interval clear of 0) |
| cov90 in 0.80–0.97 | **fail** (T at 19–22 km: 0.793) | pass |

**Cause:**

- The extension is calibrated when it is given true inputs (E1).
- The base model's 18 km values are the problem:
  - T is +1.86 K warm, with cov90 0.64 and spread 3.09 K;
  - u is +0.64 m/s, with cov90 0.857.
- The extension adds changes to that top value, so it inherits the bias. The effect fades with height as the learned changes take over.

## Next steps (not done)

1. Fix the base model's warm, overconfident T near its top. This also helps 15–18 km directly.
2. Or train with errors in the inputs: add noise to the 16–18 km inputs that matches the base model's error statistics.
   - To avoid snooping, tune this on a kit that is not the test set (for example, 2023 cases).
