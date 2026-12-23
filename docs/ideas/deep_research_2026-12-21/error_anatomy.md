# error_anatomy: where the remaining error of gxs_lr4nf4k lives

Wrapped up early. Only one diagnostic ran (`scripts_error_anatomy/d1_calib.py`, output `d1_calib.log`): seeds 100/200/300 raw benches,
b5 (2019-21, n 1538) and DEV (2022-23, n 1056; 2024 rows dropped on load). The taper test and the oracle bounds did NOT run.
CIs are 200 station-block draws. Nothing was fitted.

## 1. Bottom line
- Band-level spread is close to right below 12 km. By a Gaussian estimate, wrong mean spread costs <= 0.05 % of CRPS there. (measured)
- The clear, repeated spread error is above 12 km: winds at 13-14 km and T at 14-18 km are 10-27 % under-spread. (measured)
- The wind dip sits in the middle of the 11-15.5 km anchor taper. The splice formula predicts such a dip. (code read; cause not tested)
- What the model lacks is signal: it explains only 0-12 % of case-to-case anomaly variance, except T 12-18 km (24-30 %). (measured)
- No misfit has a measured gain attached: the oracle bounds were not run.

## 2. Findings

### 2.1 Spread by height (measured, d1 parts 2 and 4). r = RMSE of ensemble mean / spread, 1 = right
| cell | r b5 [CI] | r DEV [CI] | Gaussian CRPS cost b5 / DEV |
|---|---|---|---|
| u 12-18 | 1.094 [1.059, 1.130] | 1.064 [1.027, 1.100] | 0.19 / 0.09 % |
| v 12-18 | 1.069 [1.028, 1.116] | 1.070 [1.034, 1.112] | 0.11 / 0.11 % |
| T 12-18 | 1.131 [1.090, 1.169] | 1.123 [1.082, 1.162] | 0.35 / 0.32 % |
| u 5-12 | 1.033 [0.995, 1.064] | 1.032 [0.988, 1.072] | 0.03 / 0.02 % |
| other 8 cells | 0.98-1.04 | 0.98-1.02 | <= 0.05 % |

The band average hides a height pattern that appears in all five years (range over 2019-2023):
| km | u | v | T |
|---|---|---|---|
| 11.5 | 0.96-1.08 | 0.97-1.02 | 0.91-1.05 |
| 13 | 1.09-1.20 | 1.09-1.15 | 1.02-1.12 |
| 14 | 1.11-1.21 | 1.17-1.25 | 1.05-1.20 |
| 15 | 1.08-1.16 | 1.02-1.07 | 1.15-1.26 |
| 16 | 0.94-1.09 | 0.91-0.99 | 1.11-1.24 |
| 17 | 0.95-1.12 | 0.94-1.06 | 1.16-1.27 |
| 18 | 0.85-1.03 | 0.92-1.03 | 1.08-1.19 |

Consequence: s1.107 used one factor per band (u 1.12, v 1.08, T 1.15). For wind that widens 16-18 km, where spread is already right or too
wide. This may be part of why its tails got worse; it does not explain T, which is short at every level from 14 km up. (inference)

### 2.2 Likely cause of the wind dip: the anchor splice does not preserve variance (code read; cause NOT tested)
`tempest/generator/train.py`, `anchor_splice` (from line 385): above the seam `lev(z) = la(z) + w(z) (ld_s - la_s)`; la = base-model draw,
ld = data, s = level below the seam, w linear from 1 to 0 over `ft_anchor_taper` = 4500 m. ld and la are independent given the inputs. With
equal variance at both levels and vertical correlation rho(z):

    Var(lev) / Var(la) = 1 + 2 w^2 - 2 w rho

This is below 1 whenever 0 < w < rho, e.g. w 0.5, rho 0.7 gives 0.80 (sd 0.89, r about 1.12). It is 1 at w = rho. So a linear taper shrinks
target spread mid-taper wherever rho stays above w. Consistent: the wind dip is at 13-14 km, taper middle is 13.25 km. Not explained: T,
whose shortfall peaks at 15-17 km where w is about 0. That may come from the base model itself. (guess)
Rival explanation not excluded: the base model may have the same wind dip.

### 2.3 Resolution (measured, d1 parts 1 and 2). Anomaly = departure from own-station 1991-2020 month/hour climatology
| cell | noise-free slope b5 [CI] | DEV [CI] | variance explained b5 / DEV | CRPS skill vs station climatology b5 / DEV |
|---|---|---|---|---|
| u 0-1 | 0.46 [.19, .71] | 0.56 [.07, .90] | 1 / 1 % | -2.0 / -0.8 % |
| u 1-5 | 0.77 [.55, .97] | 0.64 [.23, 1.09] | 4 / 2 % | +0.8 / +0.3 % |
| u 5-12 | 0.83 [.63, 1.04] | 0.78 [.47, 1.15] | 5 / 4 % | +2.1 / +2.2 % |
| u 12-18 | 0.93 [.79, 1.10] | 0.93 [.78, 1.07] | 11 / 11 % | +4.7 / +5.1 % |
| v 0-1 | -0.12 [-.49, .22] | 0.97 [.67, 1.23] | 0 / 3 % | -2.6 / +0.5 % |
| v 1-5 | 0.49 [.13, .89] | 0.49 [.11, .84] | 1 / 1 % | -0.2 / 0.0 % |
| v 5-12 | 1.23 [.58, 1.85] | 0.29 [-.14, .80] | 3 / 0 % | +1.1 / -0.2 % |
| v 12-18 | 0.55 [.10, .97] | 0.41 [.07, .72] | 1 / 1 % | -0.4 / -0.2 % |
| T 0-1 | 0.57 [.39, .76] | 0.64 [.47, .78] | 6 / 8 % | -1.4 / +1.4 % |
| T 1-5 | 0.88 [.74, 1.04] | 0.78 [.61, .97] | 8 / 8 % | +3.6 / +4.3 % |
| T 5-12 | 0.91 [.82, .99] | 0.95 [.78, 1.12] | 12 / 12 % | +6.3 / +6.7 % |
| T 12-18 | 1.00 [.87, 1.08] | 1.01 [.83, 1.13] | 30 / 24 % | +10.4 / +9.1 % |

- Slope is below 1 on both sets with CI excluding 1 in four cells: u 0-1, v 1-5, v 12-18, T 0-1. There the model over-states anomalies.
  Slopes include station offsets (the model is not told lat/lon), so this is not purely over-confidence in time.
- v 0-1 and v 5-12 slopes disagree between b5 and DEV, so a slope fitted on b5 should not be trusted there.
- Consistent with the earlier RV1 rows (shrink toward station climatology); this is not a new lever.
- The climatology baseline knows the station; the model does not. Near-zero skill is not proof that no signal exists.

### 2.4 Conditional calibration (measured, d1 part 3)
- Spread-error slope is 0.79-1.22 in all 12 cells on both sets: predicted spread is informative almost one for one.
- Exception T 0-1 km: slope 1.18 / 1.22; lowest-spread third is over-spread (r 0.89 / 0.83; 6.4 / 5.0 % of truths outside the central 90 %).
- Mean z falls from the low to the high anomaly third in every cell, e.g. T 0-1 +0.25 to -0.27 (b5), +0.21 to -0.23 (DEV). Part of
  this is ensemble-mean sampling noise.

### 2.5 Smaller terms (measured)
- 100-member sampling costs 0.87-1.03 % of standard CRPS in every cell, equal for equal-size arms.
- Year-to-year bias: u at 13-17 km is +1.1 to +1.5 m/s in 2023 against -0.1 to +0.2 in 2019. Level-mean bias cost is largest for u 12-18 DEV,
  0.45 %. Sign and size move by year, so a constant b5 bias correction is unlikely to transfer (inference).
- Member noise is correlated 0.4-0.75 between seeds (shared noise draws), so averaging seeds does not average member noise away.

## 3. Ideas, ranked

**A. Variance-preserving anchor taper (before Grace; one retrain per seed).** Replace linear w(z) by the regression weight, per variable:

    beta(z) = Cov(la_z, la_s | inputs) / Var(la_s | inputs)      # from base-model members, computed once
    lev(z)  = la(z) + beta(z) (ld_s - la_s)

- If ld_s has the base's variance this keeps Var(lev) = Var(la) and carries the base's cross-seam correlation; beta may go negative for T.
- Files: `train.py` (compute beta where `anc_w` is built; let `anchor_splice` take w per variable), opt-in key, one test. About 25 lines (guess).
- Literature: this is Matheron's update rule with one conditioning point (Wilson et al., arXiv 2011.04026, **search summary only**).
- Targets: crps u/v 12-18, vario u/v. Size: the Gaussian band cost caps the pure-spread CRPS part near 0.1-0.2 %, so inside seed noise;
  vario effect unknown. Confidence: formula high, that it causes the dip medium, that it passes a gate low.
- Cheapest kill: `d2_taper.py` (CPU, written, not run). Drop the idea if the base has the same dip, or if the dip does not move up in the
  existing 12.5 km-seam arms (`gxs_lr4nfz125_s*`).
- Most likely to get worse: tw spd>q90 12-18, crps T 12-18.
- Closest closed idea: s1.95c (seam height) and SB11h/k (taper length). Those moved the linear taper; none changed its shape to beta.

**B. Per-level instead of per-band spread factor above 12 km (post-hoc, no training).** Fit r(z) on b5. Targets crps T/u/v 12-18. s1.107
failed with band factors, on tails, so expect T to fail the same way; wind is the open part. Kill: `d3_oracle.py`, `spread_level` vs `spread_band`.

**C. T 0-1 km low-spread cases.** Narrow the ensemble only where predicted spread is low. Replicated on both sets; gain not estimated.

## 4. Not supported by these numbers
- Global spread rescaling below 12 km: almost nothing to win.
- One inflation factor per band for 12-18 km wind: wrong shape in height.
- Constant bias correction from b5: bias changes by year.

## 5. Unfinished
- `d2_taper.py`: taper identity against the base and 12.5 km-seam arms, and EOF spectra. Never started (waited for the RAM lock).
- `d3_oracle.py`: b5-fitted bias / slope / spread / shape maps scored on DEV. Written, never run or debugged.
- Not written: splits by latitude, season, hour, regime, QBO/ENSO; tail dependence; multimodality; tropopause sharpness.
- The requested "percent per misfit per cell" ranking therefore exists only as Gaussian cost estimates, not as measured CRPS/tw/vario gains.
- To run: `bash docs/ideas/deep_research_2026-12-21/scripts_error_anatomy/run.sh d2_taper.py` from the repo root (takes and releases the lock).
