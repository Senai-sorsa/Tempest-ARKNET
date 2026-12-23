# Is the model at the ceiling? Attainable CRPS and a critique of H3a

Scripts and logs: `scripts_ceiling_analysis/`. DEV 2022-23, 1056 cases, 44 stations, used as a diagnostic only.
Tags: **[M]** measured, **[C]** read in code or records, **[D]** derived, **[G]** guess. Wrapped up early: see "Unfinished".

## 1. Bottom line

1. **H3a does not prove a ceiling.** Every estimator gives a lower bound on skill. The k=100 analog ties the model only within about +-1 to 1.6 % [M], so it cannot exclude 1 % of head room.
2. **At balloon sites the v 1-18 km ceiling claim fails.** Swapping half the members for the station's own past balloons improves v by 0.8 to 1.2 %, intervals below 0 [M]. The carrier is local climatology, not dynamics. This is not shown for new places.
3. **The mean-swap gain is mostly a sampling effect.** Without the credit for less member noise, no cell shows a consistent gain over the three seeds [M]. Recheck before paying for 3 Grace fine-tunes for it.
4. A better overall spread is worth at most 0.2 % (u) and 0.4 % (T) [M]. Remaining wind head room is in the mean and the case-wise shape.
5. Best targets: T 0-1, u 0-1, v 1-18 at sites. Drop global spread tuning.

## 2. Findings

### 2.1 Theory of the attainable CRPS [D] (Gaussian, true spread s)
- Ideal CRPS = s/sqrt(pi). If inputs explain a share R2 of the anomaly variance, the skill is 1 - sqrt(1-R2), about R2/2. So 2 % more variance explained gives 1 % CRPS.
- Raw CRPS with M independent members = ideal x (1+1/M). Half of that 1 % at M=100 is noise in the ensemble mean, half is the pair term.
- Spread wrong by a factor 1+e: cost about e^2/4 (20 % wrong costs 1 %). Mean wrong by b spreads: cost about b^2/2 (1 % is b = 0.14).
- Members recentred on a less noisy mean gain up to 1/(2M) = 0.5 % at M=100 with no new knowledge. Fair CRPS does not remove this, because the members are no longer independent. The need for independent members is stated in https://arxiv.org/html/2602.15830v1 (**read** through a page summary, not line by line).

### 2.2 Why the k=100 analog is a weak ceiling test
- [D] Neighbour radius grows as (k/N)^(1/D). With N = 1e6 and k = 100 it is about 0.4 of the range at D=10 and 0.63 at D=20, so weak daily inputs are hardly resolved. That dimension drives the catalogue size needed is also the claim of https://arxiv.org/abs/2101.10640 (**abstract only**).
- [D] Smoothing over an unresolved mean variation d costs about d^2/(2 s^2), and the analog stays calibrated. Good calibration therefore does not reveal the loss.
- [C] H3a used ERA5 rows against balloon truth, a distance over all 72 inputs of that time, and an older model without the NAO/PNA/MJO inputs.
- [C] Counter-evidence already in the ledger: added indices improved u 1-5 by 0.3 to 0.4 % on two seeds (MASTER_PLAN 0h4, 0hf); the analog itself gained 0.55 to 0.86 % on u with six indices (0gp). H3a did allow for "new inputs"; it is the wording "at the ceiling" that is too strong.

### 2.3 Per cell [M] (`bench_decomp.log`, `slope_split.log`)
Change in fair CRPS against one final arm (`lr4nf4k_msw3a_lqm70s50_sshigh_uv`); negative = better than the model.
Slope = truth departure from station climatology per unit of model departure, corrected for sampling noise; 1 is right, 0 is noise.

| Cell | Analog k100 [95 %] | Station clim | 50/50 pool with station clim [95 %] | Slope 2019-21 | Slope DEV | Best global spread fix | Head room at sites [G] | Verdict |
|---|---|---|---|---|---|---|---|---|
| u 0-1 | +5.7 [2.7, 9.1] | -0.7 | -1.56 [-2.52, -0.58] | 0.40 | 0.68 | 0 | 1-3 % | effort |
| u 1-5 | +1.3 [-0.2, 2.9] | +0.2 | -0.83 [-1.88, +0.07] | 0.75 | 0.67 | 0 | 0.5-2 % | some effort |
| u 5-12 | +1.2 [-0.5, 2.9] | +2.1 | -0.06 [-1.02, +0.88] | 0.79 | 0.78 | -0.05 | 0-1.5 % | new inputs only |
| u 12-18 | +4.1 [2.4, 6.0] | +5.1 | +0.02 [-0.96, +0.82] | 0.93 | 0.90 | -0.2 | 0-1 % | low priority |
| v 0-1 | +3.6 [1.7, 5.5] | +0.7 | -0.69 [-1.47, +0.05] | -0.13 | 1.04 | 0 | 0-1.5 % | unstable slope, pool only |
| v 1-5 | +0.5 [-0.8, 1.8] | -0.1 | -0.84 [-1.53, -0.30] | 0.45 | 0.53 | -0.1 | 0.5-1.5 % | effort at sites |
| v 5-12 | +0.1 [-1.1, 1.3] | -0.2 | -1.03 [-1.71, -0.16] | 1.17 | 0.40 | 0 | 0.5-1.5 % | effort at sites |
| v 12-18 | +0.2 [-0.7, 1.0] | -0.5 | -1.18 [-1.60, -0.75] | 0.64 | 0.46 | -0.2 | 0.5-1.5 % | effort at sites |
| T 0-1 | +7.9 [3.9, 12.5] | +1.7 | -2.64 [-4.35, -1.14] | 0.55 | 0.66 | 0 | 2-4 % | first target |
| T 1-5 | +7.8 [4.5, 11.5] | +4.6 | +0.42 [-0.89, +1.64] | 0.91 | 0.84 | 0 | 0-1 % | 15-30 % pool at most |
| T 5-12 | +8.7 [5.0, 12.2] | +7.5 | +1.43 [+0.21, +2.58] | 0.94 | 0.97 | 0 | below 1 % | drop |
| T 12-18 | +12.2 [7.1, 17.8] | +9.6 | +0.10 [-1.24, +1.46] | 1.03 | 1.00 | -0.4 | 0-1 % | spread only |

- The head-room column is my judgement: measured pool gain plus an allowance. It is not a bound.
- The 50/50 weight was fixed, not fitted, but several weights were looked at on DEV. Confirm it on other years.
- 2019-21 lies inside the fine-tune years and the climatology bank ends in 2020, so those slopes are not clean. v 0-1 and v 5-12 change a lot between periods: do not fit a v slope there.
- The part of the model's departure that is fixed per station and season is least trustworthy (DEV slope 0.3 to 0.4 for u, v and T at 0-1 and for u, v at 1-5). It holds only 1-3 % of the wind variance (4-9 % for T 0-5), so wind gains from fixing it are small.
- The case-by-case spread is useful: replacing it with a constant costs 1 to 5 %.

### 2.4 The mean-swap credit [M] (`fair_bias.log`, 4000-step family, swap alone)
- Seeds share much of their member noise for the same case (correlation 0.49 to 0.82), but not all of it.
- As scored, only 6 of 36 seed-cells have an interval below 0. With the credit removed, 1 of 36 does (v 12-18, seed 300, -0.20 [-0.45, -0.00]). A split-sample check mostly agrees within about 0.2.
- `earthgram_global.py:149` (`crps`, used by `rebuild_exp.py`) is raw CRPS (divides by M^2). The credit has the same absolute size there. It is a real benefit for a 100-member product, but not better knowledge, and one drawn profile gets none of it.
- Not covered: variogram cells, and the 3000-step family on which the swap was adopted.
- The same credit inflates any post-step that shrinks members toward another mean (e.g. RV1): up to about 0.4 % at a slope of 0.5. Pooling separate sets of members does not have this problem.

## 3. Ideas, ranked

**A. Remove the sampling credit when judging mean-changing post-steps (before Grace).**
- Change: for X' = X - mean(X) + m*, add CRPS x (1 - Var(noise of m*)/Var(noise of mean X))/(2M) to the score, or score with M of about 1000. About 15 lines beside `rebuild_exp.py`; prototype `fair_bias.py`.
- Evidence: 2.4. Effect: no skill gain; it prevents false PASSes of 0.1 to 0.4 %. Confidence high.
- Killing test: redraw one seed with 400+ members and swap in its own large-sample mean. If that matches the 3-seed swap, the extra seeds add nothing. Cost: one inference run. May save two Grace fine-tunes; seeds are still needed for confirmation.
- Risk: none to cells. Closest closed row: s1.93e (5 seeds about equal 3), which this would explain.

**B. Put station-climatology members back on the current stack, at balloon sites only (post-step, after Grace is fine).**
- Change: draw a share 1-w of whole profiles from the station's own balloons, one w per variable. Reuse CM1c (`stack_cm1c.py`, `tempest/output/stack_atmosphere.py`).
- Evidence: 2.3, and CM1c passed on the older GX22k stack (0n2). It is absent from the arm name scored here; I did not find it in the V3 plan, but I did not check why.
- Target: T 0-1, u 0-1, v 1-18; 0.5 to 2.5 %. Confidence medium at sites, none for new places.
- Killing test: fit w on 2021 only, judge on DEV. PASS if T 0-1 and at least two v cells improve by 0.5 % with intervals below 0 and no cell is worse by more than 0.3 %.
- Most likely to get worse: T 5-12 (+1.4 % at 50 %), tropical v 5-12 (0o2), shear and variogram cells if u, v and T come from different balloons.
- Earlier results against it: CM1 with fitted weights gave v ties on the older model after RV1; the leave-one-station-out overlay I8b failed.

**C. Reword the target list (now, free).** Replace "at the ceiling" with "no gain above about 1 % seen from current inputs". Stop global spread tuning for u and v.

## 4. Killed ideas
- Global spread rescaling: at most 0.2 % for wind even when tuned on DEV [M]; s1.93a already failed.
- A training-time slope term: closed after 7 variants (0hi) [C].
- Fitting a v slope on 2019-21: it would make v 0-1 worse (+0.8 % measured with the fitted shrink) [M].
- Reading my "seedvar" column as model uncertainty: invalid, because the seeds share noise.

## 5. Unfinished and open
- **Variance explained by place, season, hour, slow modes and daily indices: no result.** `era5_estimators.py` is written but gave no numbers; the first run failed on a missing package and the corrected version has not been validated.
- Later test, cross-validated by year (fit <= 2018, judge 2019-21, then rotate): tuned analogs, a small network, ridge on index x harmonics, station climatology with the best window, neighbour-station shrinkage. **Pass rule:** the ceiling claim is rejected for a cell if any estimator beats the model by 0.5 % or more with a block interval below 0, on at least 2 of 3 folds, scored with the credit removed.
- Does any of the v gain reach stations left out of the climatology? This decides whether B matters away from sites.
- No literature figure was found for the share of daily wind variance explained by climate indices (one search).
