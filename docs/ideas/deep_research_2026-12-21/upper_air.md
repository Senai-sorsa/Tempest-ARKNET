# Above 18 km: joins, blend and re-ordering aloft, spread, and what is left (s1.113, s1.116, s1.120, s1.122, s1.123)

CPU only, no training, no gate, nothing shipped was changed. Scripts and logs: `scripts_upper_air/`. All numbers are **measured** in those logs unless marked *guessed*.
Setup: recipe members (msw3 a/b/c, 100 each) -> `strat_v2_fit2021` (trained 1991-2020, checked on 2021) -> F1a above 34 km. DEV 2022-23: 696 cases with a full 16-18 km balloon, 44 stations. b5 (2019-21): 963 cases. Brackets are 95 % paired station bootstrap; minus = better. "Balloon top" = strat_ext started from the real balloon.

## Bottom line
1. **The 18 km join is fine.** s1.122 passes pooled; s1.113 and s1.116 need no fix.
2. **One real fault, at 24-34 km:** members are too jagged there (2 km step sd 1.2-1.4x the balloons' at 30-34 km). Cause: one noise correlation matrix for all weather. Three matrices, chosen by the model's own spread, repair it: step CRPS -1.5 to -4.6 % at 24-34 km, per-height CRPS unchanged.
3. dr.01 does nothing above 18 km. dr.02 does nothing for u, v, T there, but improves pressure at 22 km by about 6 %.
4. No spread fix is needed (s1.123). The 16-18 km member structure costs about nothing.
5. For per-height u, v, T CRPS at 19-34 km I found **nothing left to gain** by post steps.

## Findings

### Q1a. The 18 km join (`joins_*.out`; seeds a, b, c agree)
| DEV, chain / balloon | u | v | T | limit |
|---|---|---|---|---|
| step 18->19 km, sd | 1.06 | 1.01 | 1.00 | |
| step 18->19, share beyond the balloon q01/q99 | x1.45-1.49 | x1.20-1.32 | x1.21 | x2 |
| kink at 18 km, sd | 0.98 | 1.00 | 1.00-1.04 | |
| kink at 18 km, share beyond q01/q99 | x1.2 | x1.4-1.55 | x1.4-1.7 | x2 |

- KS distance of the 18->19 step 0.025-0.037; 90 % range 0.99-1.08x. Mean step off by at most 0.6 m/s and 0.12 K. There is no spread jump worth fixing.
- Weak spots, not at the seam as a whole: T kink at 18 km in the tropics x2.5-2.9 (n 296; x1.76 even from the balloon top), and T kink at 17 km, inside the 0-18 km model, x1.9-2.0 (b5 x2.8).

### Q1b. 24-34 km is too jagged (`top34_balloon_a.out`, `copula34.out`, `rough_why.out`, `copula_state_0/1.out`)
| chain step sd / balloon, DEV | u | v | T |
|---|---|---|---|
| 19-24 km | 1.03 | 1.04 | 1.02 |
| 24-30 km | 1.14 | 1.24 | 1.19 |
| 30-34 km | 1.29 | 1.38 | 1.20 |

- The same shows on b5 (1.30 / 1.20 / 1.22 at 30-34 km), from the balloon's own top, and at 235 other stations in 2021 (1.32 / 1.22 / 1.16). So it is a fault of strat_ext, not of the 18 km top or of the 44 stations. Per-height CRPS cannot see it.
- **Cause.** `strat_ext.sample` uses one 42x42 correlation matrix (`chol`). In 2021 the real error correlation of u between 28 and 30 km is 0.30 / 0.77 / 0.89 in the low / middle / high third of the model's own sd; the shipped matrix has 0.67 for all. High-spread cases (large wave activity, *my reading*) should be smooth and are drawn jagged: real step errors there are only 0.59-0.73x of what the model draws at 24-34 km. Calm cases get steps that are too small.
- Not the cause: outliers (rank or clipped correlations change nothing). Three latitude bands help v and T a little, u hardly.

### Q1c. The 34 km join (`join34_a/b.out`)
- Kinks at 34 km beyond the MERRA-2 q01/q99 (2 % by design): T 12, u 11, v 21 %. F1a fed with MERRA-2 columns gives 1.9 / 1.8 / 3.5 %, so **F1a is clean**; the roughness enters with the strat_ext input. By 38 km it is gone (0.3-2.3 %).
- MERRA-2 is smoother than real air, so these shares are upper limits.
- With fix 1 (`join34_fix_a.out`, seed a): T 9.7, u 6.5, v 16.7 %.

### Q2. dr.01 and dr.02 above 18 km (`fixes_e2e_*.out`, DEV)
| CRPS change | dr.01 blend | dr.02 T re-ordering |
|---|---|---|
| u, v, T at 19-34 km | within +-0.15 %, except T 27-30: +0.34 [+0.09, +0.62] (a), +0.23 [-0.04, +0.55] (c) | within +-0.02 % |
| u / v / T at 18 km | -0.19 / -0.36 / -0.73 [-1.30, -0.14] % (a) | |
| pressure ratio p22/p1 | | -6.18 [-9.04, -3.93] (a), -6.25 (c) |
| p30/p1 | | -1.88 [-3.72, -0.67] (a), -2.02 (c) |
| p34/p1 | | -0.84 [-2.24, -0.13] (a), -0.85 (c) |

The gain of dr.02 comes from below 18 km: pressure relative to 18 km moves by less than 0.1 %. Seed b agrees: p22/p1 -6.58 [-9.62, -4.19] %, p34/p1 -0.68 [-2.13, +0.02] %.

### Q3. Structure of the 16-18 km top inside a member (`structure_*.out`)
- Most u-v-T correlations match the balloons. Off: u17-u18 +0.81 vs +0.70-0.74; T16-T17 +0.61 vs +0.70-0.72.
- Giving members the balloon structure changes 19-34 km CRPS by -0.11 to +0.03 % on b5 and -0.17 to +0.27 % on DEV. Even full shuffling costs only -1.1 to +2.6 %. **Closed.**

### Q4. PIT by band (`pit_*.out`)
- Expected share per tail for 100 members is 4.95 %. **No cell is short in both tails**, on b5 or DEV, in any seed. The best spread factor is 0.90-1.10 and gains at most 0.35 %.
- One-sided tails are bias: DEV u -1.3 to -1.8 m/s at 23-34 km, DEV T +0.6 to +0.9 K at 23-30 km. The u bias changes sign between years (already settled), so it is not correctable.
- At all other stations in 2021, from the balloon top, wind errors are 1.07-1.15x the model sd (`rough_why.out`). The chain at the 44 stations does not show this. It belongs in the strat_v3 check (s1.117).

### Q5. Which 36-80 km evidence depends on the old top (s1.120)
- **Depends** (goes through `api.monte_carlo`): 0qs, 0qt, 0qu, 0qv, 0qx, 0qy, 0r0, 0r1, 0r2, `f1a_gram_wind_scorecard`; probably 0r3 and 0r4 (*not verified*).
- **Does not:** 0qq, 0qw, `f1a_mls_judge`, `f1a_lidar_judge`, 0vz, E12a/0q1, `v3_17_upper_truth`.
- Command: `PYTHONPATH=. python scripts/global/f1a_api_judge.py --out <new json>`, about 12 CPU minutes (732 s logged for 0qs). **Not run:** it would only repeat the old top, because the recipe is not wired into the api and recipe members exist only at the 44 stations, not at the 1026 lidar and MLS spots. The real cost is new recipe members there plus an api hook. Check first whether the lidar file holds locked years.
- Proxy (`join34_a/b.out`): even a perfect 18 km top changes T sd at 36-76 km by only -1.1 to -3.5 % and the mean by 0.5-0.8 K. *Guess:* the 0qs verdict would not flip.

## Ideas, ranked

### 1. State-dependent noise correlation in strat_ext (`copula_state.py`)
- **Change:** a = mean of log(model sd) over u, v, T at 24-32 km. Three classes with edges 1.208 and 1.538 (terciles of 2021). Each class gets its own correlation matrix, made like `copula()` in `scripts/global/strat_ext.py`. In `sample`, use `L[class]` in place of `L`. Means, sds and net weights stay. Candidate matrices: `scripts_upper_air/copula_sd3.npz`.
- **Rule, written before this run (but after the diagnosis on 2021 rows), part A only** (fit on half of the 2021 stations, judge on the other half): step CRPS better with the whole CI below 0 for u, v, T at 24-30 and 30-34 km; those step sd ratios in 0.90-1.10; every per-height change within +-0.3 %; take the fewest classes that pass. **3 classes pass in both noise seeds.** 5 and 8 add little.

| 3 classes vs shipped, seed 0 | u | v | T |
|---|---|---|---|
| A (2021): step CRPS 24-30 km | -2.78 [-3.30, -2.26] | -2.15 [-2.62, -1.70] | -1.80 [-2.26, -1.39] |
| A: step CRPS 30-34 km | -4.55 [-5.52, -3.61] | -2.60 [-3.62, -1.65] | -2.17 [-2.94, -1.50] |
| A: step sd ratio 30-34 km | 1.32 -> 1.02 | 1.22 -> 0.92 | 1.16 -> 1.00 |
| A: per-height CRPS | -0.09 | -0.02 | -0.08 |
| DEV look, chain: step CRPS 24-30 km | -2.15 [-3.27, -1.19] | -1.97 [-3.27, -0.87] | -1.71 [-2.95, -0.56] |
| DEV look, chain: step CRPS 30-34 km | -3.18 [-5.25, -1.06] | -2.26 [-5.16, +0.11] | -1.88 [-3.77, -0.38] |
| DEV look, chain: step sd ratio 30-34 km | 1.29 -> 0.97 | 1.38 -> 1.06 | 1.20 -> 1.01 |

- **Value:** realistic shear and lapse rate at 24-34 km and a cleaner F1a input. It does **not** improve the headline per-height CRPS.
- **Cheapest kill test:** done above. Next: repeat with classes and matrices from the final strat bundle (s1.117), same rule. **Cost:** CPU minutes, a small change in `sample`, a new bundle key. **Riskiest cell:** v 24-34 km gets slightly too smooth at the 2021 stations (0.92-0.95).
- **Timing:** independent of Grace. Closest earlier item: 0vz (the F1a copula), another layer.

### 2. Count pressure aloft in favour of dr.02
- No change to dr.02 itself. Add p22/p1 and p30/p1 to its score. **Rule:** p22/p1 CI below 0 in all seeds, u, v, T at 19-34 km within +-0.1 %. Expected -6 % and -2 % (DEV look, so not a selection). Cost: none beyond dr.02.

### 3. Guard for dr.01
- Taper is not needed for the layer above. **Rule:** T 27-30 km no worse than +0.5 %; if it fails, start strat_ext from the unblended top. Expected effect above 18 km: zero.

## Killed ideas
- Smoothing or re-centring at the 18 km join: no seam jump to repair.
- Spread factor by band: at most 0.35 %, no two-sided shortfall.
- Restoring 16-18 km u-v-T structure: about 0.
- Rank or clipped correlation: 0. Latitude-band correlation: a tenth or less of the u effect at 24-34 km, a third to three quarters for v and T; ratios at 30-34 km stay at 1.13-1.32 in 2021.

## Open questions and what I did not check
- The class idea came from 2021 rows, and part A uses the same year (other stations). DEV was looked at too. No untouched year has judged it.
- strat_ext itself was trained on 1991-2020, and the 0-18 km nets saw the b5 years, so b5 is only supporting evidence. dr.01 cannot be selected on <= 2021 data: the base has no b5 members.
- Few balloons reach 34 km (DEV 341-401 steps at 30-34 km), and those that do may come from calmer weather.
- `join34.py` uses two shortcuts (simple surface pressure, recipe members in place of the api's set). Wind above 34 km is F1a's raw draw, not the served mix.
- Not tested: the class fix through the real api, in the tropics alone, or against Earth-GRAM.
- `strat_rows.npz` was streamed one height at a time. The bytes of later years pass through the decompressor but were dropped unread and never scored. The `.ramlock` folder was already held, so I did not take it; I never held a full array.
