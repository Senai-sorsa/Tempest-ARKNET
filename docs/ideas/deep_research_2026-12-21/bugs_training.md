# bugs_training: training core, as run by configs/rebuild/gxs_lr4nf4k_s100.toml

Labels: **measured** (script in `scripts_bugs_training/`), **read in code** (derivation from the code), **guess**.
No papers were read; Matheron's rule below is standard conditional simulation, stated from its algebra, not from a citation.

## Bottom line
1. The splice above 11 km uses a hand-set linear taper where the maths calls for a regression gain. Targets at 11-15.5 km therefore get the wrong variance and the wrong correlation with the levels below. Read in code; its size on real rows is NOT yet measured (check unfinished).
2. The recipe removes the balloon T mean offset below 1 km, then the departure bank adds it back on 70 % of rows. Above 1 km the offset is also applied to only 70 % of rows.
3. The wind departure "fade-out" below 1 km only fades to one half.
4. The four losses tested (CRPS, energy, spread-skill, cross-correlation) have their minimum at the truth with m = 4 (measured). No sign, NaN-handling or Student-t bug found.

## Findings

### 1. Splice taper does not conserve variance (read in code; size unmeasured). Severity: likely high
`train.py:387-408` (`anchor_splice`), weights at `:1271-1273`, use at `:1400-1406`.
Above the seam (s = 11 km, data level below it = 10.5 km) the target is `lev(z) = a(z) + w(z) (d_s - a_s)`: a = init-model draw, d = data, w = 1 at 11 km falling linearly to 0 at 15.5 km. a and d are independent given the inputs. With equal variance sigma^2 at both levels and rho(z) = corr(a_z, a_s):

    Var(z) / sigma^2 = 1 + 2 w (w - rho)        Cov(lev_z, d_s) = w sigma^2   (should be rho sigma^2)
    general: Var(z) = Var(a_z) - 2 w Cov(a_z, a_s) + w^2 (Var d_s + Var a_s)

Correct only when w = rho or w = 0. Examples: rho -0.4, w 0.5 gives 1.9x variance; rho 0.8, w 0.5 gives 0.7x. T changes sign of correlation across the tropopause, so T is the likely worst case (guess until measured).
Cells: crps T 12-18, tw T 12-18, minT 5-18, vario u/v.
**Fix (idea A below):** use w(z) = K(z) = Cov(a_z, a_s) / Var(a_s) per variable.

### 2. T mean offset removed, then put back (read in code + measured bank means). Severity: medium
`scripts/global/debias_departure.py` removes each station-month's mean T departure from the T target (data `...uvrhT1kdb`, balloon T to 1 km). The bank (`depart_scale_anom`, mean kept x1, no demean) then adds its own cell mean with `depart_prob` 0.7. Measured (`bank_stats.out`, equal weight over 72 cells), T mean by height:

| km | 0.01 | 0.1 | 0.2 | 0.5 | 1 | 2 | 5 | 10 | 17 |
|---|---|---|---|---|---|---|---|---|---|
| mean K | +0.11 | +0.40 | +0.49 | +0.42 | +0.40 | +0.49 | +0.42 | +0.10 | -0.67 |

- Below 1 km: about +0.3 K (0.7 x 0.4-0.5) goes back in, as a two-part mixture (30 % of rows without it).
- Above 1 km (ERA5 T target): only 70 % of the mean is applied, so about 0.13-0.15 K is missing on average.
- At 17 km the T bank does nothing: the splice overwrites it, so the -0.67 K mean balloon offset is absent from the target.
- Caution: removing the mean outright already failed (T6c: T 0-1 km worse). The logged 200 m bias was -0.05 K on the earlier base recipe (MASTER_PLAN row 0ch), so the restored mean may be helping. The clean form is mean on every row, probability on the anomaly only.

### 3. `depart_var_zmin` fades only to half (read in code + measured). Severity: low-medium
`train.py:466-467`: `clip((h - zmin + 2000) / 2000, 0, 1)` with zmin = 1000 is 0.505 at 10 m, 1 at 1 km. Bank u sd at 10 m: raw 2.50, recipe 1.26 m/s. The u/v targets are already balloon, so this is extra variance on 70 % of rows. The spread at 10 m scores about right in independent years, so a full fade may expose underdispersion. Smallest fix: ramp `clip(h / zmin, 0, 1)`; test, do not assume a gain.

### 4. Extra day-to-day variance on targets that are already balloon (read in code + measured). Deliberate for wind; T not documented as such
T below 1 km is balloon too, yet gets the full bank anomaly: sd 2.18 K at 10 m, 1.94 K at 200 m, 1.32 K at 1 km, on 70 % of rows. It acts as hidden inflation and blurs day-specific structure such as inversions.

### 5. Above 15.5 km the target is a pure init draw (read in code). Severity: medium, by design
- Target correlation, given the inputs, between data below 11 km and levels above 15.5 km is zero. The joint terms teach that, while `cross_corr_weight` 0.3 (u, v only, scored on pre-splice data, `:1399`) pulls the other way. T has no counter-term.
- `ssr_loss` (`s25_losses.py:144`) sees the spliced target, so up there it calibrates spread to the init model, not to reality. It cannot repair the independent-year T spread deficit at 17 km. All its evidence is in-sample.

### 6. Inert or misleading keys for this recipe (read in code)
- `patience`: never stops with `keep_last = true` (`:1497`). `val_years`: ignored with `val_block_frac`.
- `val_block_frac = 0.1`: selects nothing under `keep_last`, yet removes 65,054 validation rows (9.7 %, from the log) plus 3-day gaps from training.
- `weight_decay` 1e-4: total shrink about 8e-5, effectively zero.
- `depart_scale_zmax` u/v = 16 km: above 11 km the splice overwrites it; only the cross-correlation target and seam offset see it.
- Validation scores unspliced targets without departures, so val loss is not the training objective.
- The log counts 60 anchored columns; only 45 (u, v, T) are anchored.

### 7. Loss fairness (measured, `loss_minimum.out`; toy Gaussian, m = 4, B = 4096)
| model spread | 0.8 | 0.9 | 1.0 | 1.1 | 1.2 |
|---|---|---|---|---|---|
| CRPS | .5702 | .5651 | **.5623** | .5648 | .5694 |
| energy score | .6570 | .6511 | **.6482** | .6508 | .6559 |
| spread-skill | .1386 | .0302 | **.0007** | .0234 | .0788 |

- `cross_corr_loss`: minimum at the true correlation (0.0002 at 0.9; 0.015 at 0.85; 0.038 at 0.95). With a height-shared conditional-mean error of 0.5 sd it prefers too much correlation (0.0116 at the true 0.9, 0.0095 at 0.95): a bias, small here.
- The energy score barely sees correlation (about 0.1 % from rho 0.9 to 0.8, near this toy's noise) and has weight 0.1.
- Step, spectral, derived and shear-tail terms are fair CRPS on fixed transforms, so proper (read in code, not run).

### 8. Smaller points (read in code)
- bf16 autocast covers the output head (`:1423`): rounding up to about 0.1-0.2 K on the 10 m T column in training only. Fix: run the output heads in fp32. Low.
- Seeds 100/200/300 share the same 4 base members and anchor, so seed spread understates true run-to-run noise.
- EMA 0.999: 78 % init at step 250, 1.8 % at step 4000. Early evals mostly show the init; the final model is fine.
- No loss term masks NaN; a NaN target would make the loss NaN. The logged loss is finite.
- Student-t (8 dims, clip 8; the first 4 also scale the output tail head after the norm), `init_widen_lr`, LR schedule, fresh optimizer state: nothing wrong found.

## Ideas (all before Grace)
**A. Regression-gain splice (Matheron).** Replace the linear `anc_w` by K_v(z) from init-model member deviations on <= 2021 rows, one curve each for u, v, T, optionally per latitude zone. About 15 lines at `:1271` plus per-variable w in `anchor_splice`. Gives the right variance and cross-seam covariance in the Gaussian case if Var d_s = Var a_s; departures on d_s break that equality, so check it. Target cells: crps/tw T 12-18, vario u/v. Expected size: guess, 0.3-1 %. Likely to get worse: QBO-E wind tail, if K stays large high up. Closest closed work: the SB11 taper ladder (depth and row share only); searches for "matheron" and "conditional simulation" in plans, results and the idea list had no hits.
**B. Mean on every row, probability on the anomaly only** (finding 2). Few lines at the `t = t + depart_scale * d * on` step. Target: crps T 1-12. Size: guess, <= 0.3 %. Closest closed: T6c (removed the mean; this keeps it).
**C. Train on the validation rows** in the final recipe (`keep_last` makes them unused). Size: guess, small. Loses the val diagnostic.

## Unfinished checks and tests to run later
1. **Unfinished:** `scripts_bugs_training/splice_check.py` (CPU). It waited for the shared RAM lock and never produced output; its first version failed on a missing `lat` key and the corrected version is untested. Rule: idea A goes ahead if the linear taper's target sd differs from the init's by > 5 % for T or wind at any level 11.5-15 km AND the gain version is closer.
2. Fine-tune with A, seeds 100 and 200, paired with the same-seed base. PASS: crps T 12-18 or vario u/v better with CI < 0, and no crps/tw cell > 0.5 % worse with CI > 0.
3. B, then the finding 3 ramp, one at a time, same gate; also report 10 m and 200 m T bias and spread.
4. Not checked: exact share of rows lost to the 3-day gaps; whether `balance_groups` weights match the scoring weights.

## Killed ideas
- "The m = 4 losses are unfair and cause underdispersion": no, minimum at the truth for the terms tested (finding 7).
- "Year 0 in the log means bad rows": the data file holds 1991-2021 with no zero years (measured); the log's "0" is not explained.
