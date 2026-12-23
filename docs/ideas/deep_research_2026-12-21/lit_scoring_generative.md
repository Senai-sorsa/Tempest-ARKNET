# lit_scoring_generative: training generators with proper scores, and what the scores miss

Stopped early on request; unfinished checks are in section 5. Scripts: `scripts_lit_scoring_generative/`. All diagnostics use B5 (2019-21) and DEV 2022-23; 2024 rows were dropped while streaming.

## 1. Bottom line

- **Measured:** the recipe misses the tropopause temperature dipole (warm troposphere with cold 12-17 km). Residual correlation T 5-10 x 12.5-17 km: truth -0.49, model +0.02. The variance of the model's column-mean T is about 1.75x too large. No per-level gate cell can see this.
- **Measured:** a post-hoc recolouring fitted on 2019-21 improves column-mean T CRPS by 2.3-3.9 % on 2022-23 and leaves every per-level CRPS cell within 0.1 %.
- **Causes:** the 11 km anchor splice removes the dipole from the T targets (measured on a reconstruction). The objective is a second cause (inferred): models trained without the splice miss most of it too.
- **Before Grace:** decide on ideas 1 and 2, and report a column-mean T cell beside the gate.
- **Measured:** no year gap in spread calibration was found, so cross-fitted spread training is demoted.

## 2. Findings

**F1. Missing dipole, every lineage tested** (`diag_tcoupling.py`; B5, 877 complete profiles; standardised residuals; brackets = station-bootstrap CI of truth minus model for T 5-10 x 12.5-17).

| model | T 1-5 x 12.5-17 (truth about -0.41) | T 5-10 x 12.5-17 (truth about -0.50) | column-mean T variance, truth / model |
|---|---|---|---|
| t59p_b5f (no anchor in its config) | -0.16 | -0.10 [-.47,-.30] | 0.65 |
| gx22c_ccd10 (cross_corr 1.0 incl. T) | -0.27 | -0.16 [-.44,-.24] | 0.62 |
| gx22k_tfade3 (3 km T fade) | -0.19 | -0.12 [-.47,-.32] | 0.59 |
| gx23_s300 | -0.22 | -0.17 [-.40,-.28] | 0.63 |
| gxs_lr4nf4k_s100 (recipe) | -0.07 | +0.02 [-.59,-.41] | 0.57 |
| recipe on DEV, s100 / s300 (n 691) | -0.07 / -0.08 (truth -.44) | +0.02 / -0.01 (truth -.53) | 0.51 / 0.54 |

Removing each station's mean leaves the truth at -0.40 / -0.50, so station bias is not the reason. The recipe's 90 % interval for column-mean T covers 96.4 % on B5. Caveat: truth residuals include the error of the predicted mean, so part of the gap may be missing conditional mean.

**F2. The splice breaks the T target** (`diag_target_dipole.py`; 22,994 balloon/ERA5 pairs <= 2021; anomalies from point x month means). This is my reconstruction of the target, with another day of the same point and month standing in for the init-model draw; it is not the training tensor.

| target | T 1-5 x hi | T 5-10 x hi | column-mean variance |
|---|---|---|---|
| sonde | -0.61 | -0.68 | 2.03 |
| ERA5 + random departure, x1.7 below 10 km | -0.57 | -0.59 | 2.51 |
| + 11 km splice with 4.5 km taper (recipe) | +0.02 | +0.12 | 5.69 |
| independent draw, no taper | +0.09 | +0.11 | 5.49 |
| splice + 3 km fade to data (GX22k) | -0.56 | -0.56 | 2.78 |
| data levels mapped to the base mean and sd | -0.57 | -0.59 | 2.52 |

The independent draw does the damage, not the taper. Code: `anchor_splice` in `tempest/generator/train.py` l.387, called at l.1403. `cross_on_data` (l.1399) bypasses the splice only for the cross_corr term, and the recipe limits that term to u and v (`cross_vars`).

**F3. The target is not the whole story** (inferred). GX22k's reconstructed target is nearly right, yet its model shows -0.12. `spec_weight` 0.1 includes the column-mean DCT coefficient, but as one of 176 coefficients and scored on the spliced target (read in code, l.903-914, l.1063).

**F4. The fix pays out of time** (`diag_recolour.py`; correlation map fitted on B5, applied to DEV, seeds 100 / 300, lam = weight on the truth correlation).

| score | lam 0.5 | lam 0.9 |
|---|---|---|
| CRPS column-mean T | -2.61 / -2.34 % (CI < 0) | -3.87 / -3.39 % (CI < 0) |
| CRPS T(12-17) minus T(5-10) | -0.40 / -0.47 % | -0.53 / -0.66 % |
| variogram v | -0.37 / -0.37 % | -0.35 / -0.34 % |
| variogram T | +0.10 / +0.10 % (tie) | +0.34 / +0.32 % (worse, CI > 0) |
| CRPS u (12-17) minus (5-10) | +0.19 / +0.20 % (worse) | +0.42 / +0.42 % (worse) |

Column-mean T sets layer thickness, so pressure and density aloft should gain (inferred; not measured).

**F5. No year gap** (`diag_year_gap2.py`). Error variance over predicted variance, B5 to DEV: u 5-12 1.067 to 1.064; v 5-12 0.990 to 1.025; T 5-12 1.048 to 1.018. Eight of nine CIs of the difference include 0; T 1-5 falls (1.092 to 0.980). CIs are about +-0.1 and the case mix differs. About 94 % of B5 cases are not actual training rows, so row-level optimism is unmeasured.

**F6. Spread recalibration has a low ceiling** (`diag_ceiling.py`). Per-level factors fitted on B5 change DEV CRPS by at most 0.1 % below 12 km, -0.27 % for u and v 12-18, and -0.54 % for T 12-18 (oracle -0.56 %; median factor 1.25).

**F7. Per-case scores hardly see cross-block coupling** (`toy_power.py`; synthetic, 6000 cases, one seed). Correlation 0.6 changed to 0.2: CRPS, energy score, whitened scores and variogram all |z| < 2; step CRPS z 1.2. My pooled block-product statistic was also weak (z 1.8), so the toy does not show that pooling solves it.

## 3. Ideas, ranked

**Idea 1. CRPS on a few layer means, scored on pre-splice data (before Grace).**
- Change: `L += w * mean_k fairCRPS(a_k.x, a_k.y_data) / sd_k`, with x the physical T levels and a_k = means over 1-5, 5-10, 12.5-17 km, the full column, and T(12.5-17) minus T(5-10). `y_data` is the target before `anchor_splice`. Start at w = 0.3 (guess). Copy the `bwind_loss` pattern (l.875); about 20 lines plus a test.
- Mechanism: proper for each functional, and aimed at a variance that is 1.75x wrong. It differs from `spec_weight` in weight, in using physical T, and in avoiding the spliced target.
- Evidence: F1, F3, F4. Literature: multi-scale CRPS improves spectra at near-equal CRPS (2506.10868).
- Expected: column-mean T CRPS -2 to -4 % (from F4; confidence medium), per-level cells flat.
- Likely to get worse: tw T<q10 12-18 (GX22c with T pairs: +1.0 %), vario T.
- Kill test: one 1-seed screen. Pass if column-mean T CRPS is >= 1.5 % better (CI < 0) and no gate cell is > 0.5 % worse.
- Closest tried: GX22c-h `cross_corr`, which is a pooled correlation match and now covers u and v only.

**Idea 2. Coupled anchor: keep the data's profile, borrow only the base's marginals (before Grace).**
- Change: above 11 km replace the independent draw by `T' = mu_base + (sd_base / sd_data) * (T_data - mu_data)`, per level and zone x month cell, moments precomputed on <= 2021. About 30 lines in `train.py`.
- Evidence: F2, last row: coupling kept, base mean and sd kept. Tails beyond the first two moments are not preserved.
- Risk: the anchor exists to stop drift in polar cold tails and QBO-E winds; whether moment mapping still does that is unknown. Cells at risk: tw T<q10 and spd>q90 12-18.
- Alone it is probably not enough (F3); test with idea 1.
- Kill test: compare mapped-target tails with base draws per zone on CPU first; then a 1-seed screen with the idea 1 rule.

**Idea 3. T 12-18 km spread (cheap, separate).** T departures get no extra scaling above 10 km and the anchor supplies the targets above 11 km. A per-level T factor fitted on B5 gave -0.54 % CRPS on DEV (F6). Effect on tw cells not measured. Check against the closed `quantile-map` and `seed-pool-recal` rows first.

**Fallback:** the F4 recolouring as a post step (lam 0.5), T block only. It needs no training, but the T-only version is untested.

## 4. Killed or demoted

- Cross-fitted spread training: no year gap (F5). CF-NPE itself reports no gain where the plain model does not overfit.
- Nearest-of-K anchor draw: K = 4 or 16 leaves column variance at 4.8-5.8 and shrinks the 12.5-17 km sd from 3.52 to 2.6-3.0 (measured).
- T fade alone (GX22k): repairs the target, not the model (F1).
- Larger m, antithetic or QMC sampling: closed here, and 2607.27723 finds finite m does not change the rate.
- Drifting one-step generators: need many positives per condition (FID 8.46 with 64, 20.43 with 1); we have one.
- Whitened CRPS: about the same power as the step CRPS already used (F7).

## 5. Unfinished or open

- `toy_train.py` (recipe vs layer-mean CRPS, with and without splice) was stopped before any result. It is the direct test of F3 and idea 1.
- Not measured: pressure and density scores, twCRPS after recolouring, the dipole in `i5e_base` itself, F2 on the real training tensor.
- u-T couplings are also weak (u 5-12 x T 1-5: truth -.13 / -.15, model -.02); no fix tested.
- Not read: GenCast, NeuralGCM, patched scores, moment matching / consistency models, SKCE, learned kernels.

## 6. Literature

"Read" means main text through page extraction or PDF text, often partial.

- Read: CF-NPE https://arxiv.org/pdf/2610.26733 (out-of-fold residuals fix overconfident posteriors; simulators and lensing).
- Read, theorems: engression error analysis https://arxiv.org/abs/2607.27723; engression rates https://arxiv.org/abs/2606.01002.
- Read: joint kernel calibration https://arxiv.org/abs/2310.20211 (5 UCI sets; calibration error falls in all 5).
- Read: multi-scale CRPS https://arxiv.org/abs/2506.10868; FGN https://arxiv.org/abs/2506.10772 (joint structure from marginal training is speculated, not shown); AIFS-CRPS https://arxiv.org/abs/2412.15832; ATLAS https://arxiv.org/abs/2601.18111 (weather fields).
- Read: reliability of multivariate scores https://arxiv.org/abs/2304.09836 (energy score weak on correlation, CRPS blind; synthetic); ScoringBench https://arxiv.org/abs/2612.28489.
- Read: tail calibration https://arxiv.org/abs/2506.13687 (tail calibration improves, overall calibration suffers); drifting https://arxiv.org/abs/2602.04770 (images); distributional diffusion https://arxiv.org/abs/2502.02483; EnScale https://arxiv.org/abs/2509.26258.
- Partial: copula energy score https://arxiv.org/abs/1910.07325.
- Abstract only: ArchesWeatherGen https://arxiv.org/abs/2412.12971; signature kernel https://arxiv.org/abs/2510.19110; HRRRCast https://arxiv.org/abs/2610.36186; CRPS-LAM https://arxiv.org/abs/2510.09484.
