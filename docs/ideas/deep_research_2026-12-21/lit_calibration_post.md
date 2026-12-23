# lit_calibration_post: post-processing and conditional calibration

Scripts and outputs: `scripts_lit_calibration_post/`. "Ratio" = rmse / spread (above 1 = too narrow). DEV is 2022-23, looked at only. Nothing was trained.

## 1. Bottom line

1. **The u, v under-spread at 12-15 km is made by our own fine-tune target**: `anchor_splice` with `ft_anchor_taper` mixes two independent draws with a hand-set weight and loses variance (measured).
2. **Fix before Grace:** use the frozen model's regression gain instead of the taper (Matheron's rule). Offline, the target spread returns to 0.99-1.00 of the correct value at every level (measured).
3. The lead (slope below 1 at 12-18 km) is **not supported**: T at or above 1, u about 1, v too uncertain (measured).
4. T at 14-18 km is also too narrow (1.11-1.21), and the splice explains little of it. Cause unknown.
5. Expected size of the fix: 0.2-0.4 % CRPS for u, v 12-18 km (guess from a Gaussian estimate). A bug fix, not a new Student-t.

## 2. Findings

### F1. The splice loses variance

Read in code: `tempest/generator/train.py:387-408` (splice), about 1271-1273 (weight), about 1400-1403 (independent draw per row). Above seam level s:

    lev(z) = la(z) + w(z) * (ld(s-) - la(s-)),   w from 1 to 0 over 4.5 km
    Var    = σz² + 2 w² σs² - 2 w r σz σs        (derived; ld = data, la = frozen-model draw)

This is below σz² for 0 < w < r σz/σs, with minimum σz² (1 - r²/2).

Measured (`splice_check.py`): data and anchor both drawn from `i5e_base`, so a loss-free splice gives 1.00. Seam 11 km:

| km | 12 | 12.5 | 13 | 13.5 | 14 | 14.5 | 15 | 15.5 |
|---|---|---|---|---|---|---|---|---|
| u predicted from splice alone | 1.02 | 1.07 | 1.08 | 1.10 | 1.12 | 1.12 | 1.08 | 1.00 |
| u observed gxs_lr4nf4k_s100 | 1.06 | 1.09 | 1.15 | 1.12 | 1.13 | 1.21 | 1.12 | 0.98 |
| u observed i5e_base | 1.03 | 1.02 | 1.04 | 1.00 | 0.98 | 1.04 | 1.01 | 0.95 |
| v predicted | 1.04 | 1.08 | 1.10 | 1.14 | 1.17 | 1.15 | 1.09 | 1.00 |
| v observed gxs_lr4nf4k_s100 | 1.08 | 1.13 | 1.12 | 1.16 | 1.21 | 1.15 | 1.04 | 1.00 |
| v observed i5e_base | 1.01 | 1.00 | 0.99 | 0.99 | 1.01 | 0.97 | 0.94 | 0.97 |

More evidence (measured, `ladder.out`, `ladder_sb11.out`):
- Anchor without taper (`sb11d`): no u, v hole. Adding a 3 km taper (`sb11f`): u 1.11-1.14 at 13-14 km.
- The hole moves with the seam: 11-13 km for seam 9.5, 14.5-16.5 km for seam 12.5.
- It appears for seeds s100-s300 of the current recipe on DEV. The ERA5 bases and `t59p` lack it.
- In the target, member correlation between about 2.5 km below the seam and 14 km falls from 0.53 to 0.40 (u) and 0.68 to 0.47 (v). u, v height steps are 4-12 % too large in the taper zone.
- `ft_anchor_fade` (`train.py:411-424`) has the same flaw: predicted ratio up to 1.17-1.21; `gx22le` T shows 1.22-1.29 at 12.5-13.5 km. It is off in the current recipe; leave it off.

### F2. T is a different problem (measured; cause open)

- The splice predicts T targets slightly too wide at 11-13.5 km and only 1.02-1.03 at 14-15 km; observed 1.14-1.20 there and 1.11-1.21 at 15.5-18 km.
- Untapered `sb11d` already has T 1.04-1.13 at 12-18 km (base 0.99-1.07), so it comes with the anchored fine-tune, not the taper.
- Larger in the lr 4e-4 recipes than in gx22h (1.07-1.13). Other settings differ too, so lr is only a suspect.

### F3. The slope lead (measured, `slope.py`; member noise removed, station bootstrap)

- DEV 12-18 km, gxs_lr4nf4k_s100: u 1.01 [0.85, 1.14], v 0.84 [0.55, 1.14], T 1.07 [0.93, 1.19].
- T is below 1 in the tropics, middle latitudes and JJA (about 0.6-0.9). Found by looking: a hypothesis only.
- Clearly below 1 near the ground: T 0-1 km 0.68 [0.50, 0.86]. Mostly station information.
- b5 flatters models trained to 2021: v 12-18 km slope 0.99, against 0.65 for the <= 2018 refit.

### F4. Mean shrink with compensating spread (measured, `shrink.py`)

Fitted on out-of-year b5, looked at on DEV. Centre = station climatology, so this is an upper bound.
- One slope per band, 12-18 km CRPS: u -0.16 %, v -0.41 %, T **+0.37 %**. T 0-1 km: -1.77 %.
- Best T 12-18 km variant (slope by latitude, fitted spread): CRPS -0.65 %, but cold tail score +1.6 % [0.4, 2.9].
- Spread-only correction by latitude x season does not carry over: v CRPS is worse in every band.
- Station bias (at most 2.7 % of spread variance) and errors shared in a month and latitude band (at most about 4 %) are too small to explain the deficit.

### F5. Why earlier tries failed

- **s1.93a** (pool + inflation): the pool was not over-dispersed; inflation hit its grid edge; tails +1.4 to +2.0 %.
- **s1.107a**: one factor for all of 12-18 km, while u, v need it only at 12-15 km; tails +1.6 to +2.6 %.
- **s1.90e** (marginal quantile map): T CRPS +3.0 %, cold tail +3.8 %. A marginal map cannot fix a conditional fault (inferred).
- **E2/E3/E4**: same limit, few independent years (inferred).
- **s1.95c** (seam 9.5 / 12.5 km): moved the hole instead of closing it. That this explains the mixed verdicts is a guess.
- RV1 / CM1c worked, but only at stations with balloon climatology.

## 3. Ideas, ranked

### I1. Regression-gain anchor splice (`ft_anchor_gain`), before Grace

    # once, about 20k training rows (<= 2021), two independent anchor draws a1, a2
    d = levels(a1) - levels(a2)
    beta[v, z] = mean(d[v,z] * d[v,s-]) / mean(d[v,s-]**2)
    lev[v, z] = la[v, z] + beta[v, z] * (ld[v, s-] - la[v, s-])      # z >= seam

- **Files:** `train.py` (`anchor_splice` takes a weight per variable, one default-off option, setup block) and a test beside `tests/test_obs_op.py:130`. About 20 lines.
- **Evidence:** offline ratio 0.99-1.00 for u, v, T at seams 9.5, 11 and 12.5 km; coupling back to 0.58 (u), 0.66 (v). Theory: Wilson et al., Theorem 1, https://ar5iv.labs.arxiv.org/html/2011.04026 (read in part); exact for Gaussian variables, approximate in the tails otherwise.
- **Confidence:** high that the u, v hole closes, medium that the gate passes. **At risk:** T cold tail 12-18 km.
- **Caveat:** one seam level is wrong for T coupling (base 0.01; taper and gain both give about 0.18). Next step would be several seam levels.
- **Test (not run):** `gxs_lr4nf4k` + gain, s100 and s200 against own seeds. Mechanism: u, v ratio 0.95-1.05 over 12.5-15 km, else stop. Gate: no cell > 0.5 % worse (CI > 0), and crps u/v 12-18 km or vario u/v better (CI < 0) on both seeds.
- **Cheaper check first (not run):** the real `anchor_splice` on real training rows, target residual sd against the base's.
- **Closest closed idea:** s1.95c and SB11f/h/k tuned seam and taper length; all kept one hand-set weight for u, v and T.

### I2. Find the T 14-18 km cause before fixing the Grace learning rate

Test (not run): current recipe with lr 1e-4 only. Pass: T ratio at 15.5-18 km <= 1.08, no cell > 0.5 % worse (CI > 0). If lr is not it, switch off the step and derived T terms above the seam. Possible size -0.3 to -0.5 % T CRPS (guess).

### I3. Print the ratio per level for every fine-tune, before Grace

`ladder.py` does it. Band averages hid this hole. Diagnostic, not a gate.

### I4. Year-honest post-correction, later, backup

Fit only on models trained to <= 2018, leave one year out, after I1. Pass: same sign in all held-out years, DEV CRPS better (CI < 0), no tail cell > 0.5 % worse. Expect 0.2 % or less. Member-by-member scaling keeps dependence and gave under 0.5 % CRPS on ECMWF reforecasts: https://arxiv.org/html/2410.06162v2 (read).

## 4. Killed ideas

- Mean shrink aloft: gain 0.2-0.4 % at best, T worse.
- Uniform inflation of 12-18 km: wrong shape. Level-wise inflation repairs spread but not coupling.
- Beta or spread-adjusted pools: they cure over-dispersed pools (https://ar5iv.labs.arxiv.org/html/1106.1638, read in part); ours is not.
- Isotonic maps / EasyUQ: no extrapolation past training extremes (https://ar5iv.labs.arxiv.org/html/2212.08376, read in part), and we score tails.
- Pareto tail grafting: fix the spread first (guess; not tested).
- More seeds for the hole: every seed shares the faulty target. Aggregation gains are mostly in by 8 networks (https://arxiv.org/html/2204.02291v2, read in part).

## 5. Unfinished

- No fine-tune with the gain was run, so the gain is shown on targets only, not on a trained model.
- Cause of the T deficit; gain by latitude band; seam setting of `i5e_ft` (milder hole at 14.5-15 km).
- Conformal prediction, Bayesian stacking, EMOS networks, copula coupling and conditional PIT recalibration: not studied from full papers.
- Full cross-validated fits over years were not run.
