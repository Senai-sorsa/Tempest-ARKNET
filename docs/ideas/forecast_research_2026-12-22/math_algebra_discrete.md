# Forecast mode: algebra, matrices, symmetry, graphs, games

Sample: 60 valid times a year, 400 points, 10 lead days. Fitted on 2021, scored on 2022, against the served net and a dull baseline. CPU only, nothing trained. Brackets are 95 % intervals over whole valid times. A minus sign means lower (better) CRPS. Scripts and logs: `scripts_math_algebra/`.

## 1. Bottom line
1. **No 5 % breakthrough on a main score.** Of five ideas tested, one passes its rule, on joint events only.
2. **Fault: the served members have no wind-temperature tie.** The tie has opposite signs in the two hemispheres and the copula pools them to zero. At days 7-10, "poleward wind and warm together" near the ground happens 1.6 (N) to 1.75 (S) times as often as the members say. A mirrored table per zone brings this to .95-1.08 at days 4-10. No training; single-height scores do not change.
3. **Task change: update the column from a partial observation.** It works at long lead (0-3 km measured: 1-5 km wind -47 to -50 % at day 10), but almost only near the measured heights at days 1-2, so it failed its rule.
4. Mixing in the three older runs gives a steady 1-2 %. It failed the 2 % rule and matches the size already seen in training.
5. Not worth more time: mirrored second look, cleaning the correlation matrix, designed members at the served n = 200.

## 2. Findings
**F1. Hemisphere signs cancel in the copula (measured).** `residual_corr` (`tempest/forecast/modeF_global_eval.py:96`) pools all latitudes; `sample` (`tempest/output/global_forecast.py:239`) draws from it everywhere. Correlations at days 7-10 (`t1_mirror_copula.log`):

| Pair | North, 2021 | South, 2021 | Served |
|---|---|---|---|
| v 0-2 km with T 0-2 km | +.24 | -.29 | +.01 |
| v 5-9 km with RH 2-5 km | +.23 | -.30 | +.03 |
| v 0-0.5 km with T 0-0.5 km | +.25 | -.29 | 0 |

- 2022 repeats the first pair (+.24 / -.26). Layer pairs with correlation of at least .10 and opposite signs: 2 / 14 / 27 of 108 at days 1-3 / 4-6 / 7-10.
- `gap_and_faults.md` 3.4 found the same fault independently.

**F2. The fault shows in joint events (measured, `t1bs_joint_events.log`).** "Together" = poleward wind error and warm (or moist) error both beyond their 80 % points. Seen / told rate in 2022:

| Event | Days | N served | S served | N mirrored | S mirrored |
|---|---|---|---|---|---|
| v with T, 0-2 km | 4-6 | 1.42 [1.34, 1.50] | 1.38 [1.26, 1.52] | .97 [.92, 1.02] | .95 [.87, 1.04] |
| v with T, 0-2 km | 7-10 | 1.58 [1.48, 1.67] | 1.75 [1.61, 1.90] | 1.02 [.95, 1.08] | 1.08 [.99, 1.17] |
| v 5-9 with RH 2-5 km | 4-6 | 1.29 [1.22, 1.36] | 1.52 [1.42, 1.64] | .95 | 1.02 |
| v 5-9 with RH 2-5 km | 7-10 | 1.50 [1.41, 1.59] | 2.05 [1.91, 2.20] | 1.02 | **1.24 [1.16, 1.34]** |

- Opposite pairs (poleward and cold) are drawn too often: served v-T ratio .59-.67 at days 4-10, mirrored 1.01-1.07.
- Control u with T: served .91-1.08, mirrored .90-1.04 for the together events, so nothing breaks there.
- v-RH in the south is still 1.24 at days 7-10. At days 1-3 the mirrored table overshoots for v-RH (.90 N, .86 S, against 1.05 and 1.04 served).

**F3. Layer means gain little from it (measured).** Joint log score of 24 layer means: mirrored zone table +.30 / +.60 / +.88 nats per profile; a dull pooled refit +.12 / +.14 / +.14. Wind drift CRPS changes by at most .44 % in any cell.

**F4. The copula is low-rank but already well estimated (measured, `t0_modes.log`).** Effective rank 27.7 / 19.0 / 14.8 at days 1-3 / 4-6 / 7-10; 90 % of the variance needs 31 / 25 / 22 patterns. By zone at days 7-10: 20.8 (tropics), 12.6, 9.2 (poles).

**F5. What a partial observation tells (`t3s_live_update.log`).** CRPS change at heights not measured, truth plus balloon-size noise as the reading:

| Measured | Target | Day 1 | Day 5 | Day 10 |
|---|---|---|---|---|
| 0-3 km | u, 5-12 km | 0 | -6.3 | -17.8 [-18.8, -16.9] |
| 0-3 km | u, 1-5 km (above 3 km) | -10.0 | -33.4 | -50.3 |
| Aircraft 9-11 km (u, v, T) | u, 5-12 km | -6.8 | -36.2 | -54.8 |
| Aircraft 9-11 km (u, v, T) | T, 5-12 km | -2.8 | -14.1 | -26.6 |

- The dull way (regress each height on the nearest measured height of the same variable) gets most of this. The full matrix adds 0-4 % for wind, and up to 8.5 % for T from aircraft at day 10.
- 90 % coverage after the update is .86-.92.
- **Limit:** the reading was taken at the valid time itself. By then a user has a fresh short-lead forecast, so the day 1 column is the realistic one. A reading taken hours or days before the valid time could not be tested on this sample.

**F6. Where to measure wind first (inferred from the fitted covariance, day 2, not scored on outcomes).** Share of the 0-12 km drift variance removed: one level at 7.5 km .32, everything up to 3 km .19, greedy 7.5 + 10 km .47 (best pair .50), five greedy levels .70, everything up to 5 km .39.

### Theorems and what they give
| # | Result in plain words | Object here | Assumptions hold? | What it gives |
|---|---|---|---|---|
| 1 | **Schur's lemma**: a covariance that respects a symmetry has no cross terms between parts that transform differently | v (flips under north-south reflection) with T | exact only if both hemispheres are pooled, which is what was done | explains F1: pooling forces v-T to 0 |
| 2 | **Reynolds operator**: averaging over a symmetry group cannot raise a convex score | net plus its mirrored look | no: land, orography and the net are not mirror-symmetric | tested in T5, worse |
| 3 | **Marchenko-Pastur**: pure noise gives eigenvalues up to a known edge | 176 x 176 correlation | roughly; independent rows unknown (300-6000 tried) | 14-32 real patterns; at 1500 rows the top one is inflated by only .5-1.1 % |
| 4 | **Optimal eigenvalue shrinkage** (Donoho, Gavish, Johnstone, arXiv 1311.0851, **partly read**) | same | spiked model is only approximate | little to win (row 3) |
| 5 | **Davis-Kahan**: eigenvectors are stable only across a gap | leading patterns, served against 2021 refit | yes | worst cosine .98 at a gap, down to .09 without: never attach a quantity to a single pattern |
| 6 | **Eckart-Young / Kronecker split** | variable x height structure | yes | one product term catches .94 / .86 / .81 of the squared entries, two .98 / .96 / .95 |
| 7 | **Schur complement / Woodbury**: a Gaussian update is one small solve | live update | Gaussian copula, so yes by design | T3 |
| 8 | **Gauss-Markov**: the best unbiased mix is set by the error covariance | runs of different age | weights stable enough from 2021 | T2, 1-2 % |
| 9 | **Submodular greedy**: at least 1 - 1/e of the best (Krause, Singh, Guestrin 2008, **abstract only**) | which heights to measure | proved for mutual information, not for variance | greedy pair reaches 95 % of the best pair (F6) |
| 10 | **Latin hypercube with dependence** (arXiv 1311.4698, **partly read**) | members | gain over plain draws needs conditions on copula and outcome | good for sums, spoils shear (T4) |
| 11 | **Support points** (Mak, Joseph, arXiv 1609.01811, **abstract only**): points chosen by energy distance represent a law better than random ones | choose whole profiles | yes | T4b |
| 12 | **Birkhoff-von Neumann / optimal assignment**: a soft pairing is a mix of one-to-one pairings | pairing members across lead days | needs the real cross-lead tie | cannot be fitted: the sample has no neighbouring leads of one run |
| 13 | **Orbit averaging in training** (Chen, Dobriban, Lee, JMLR 2020, **key parts read**): lower variance, bias if the symmetry is inexact | mirrored training rows | inexact here | sideline S2 |
| 14 | **SO(2) representations / complex numbers**: isotropic wind error is u + iv with a real covariance | u-v block | no: jets and the equator fix a direction | not tested; no expected gain |
| 15 | **Graph Laplacian**: smooth fields on a graph are low-frequency modes | errors over places | places are far apart here | for several places at once (sl.05), not for one column |
| 16 | **Shapley value**: the only fair split of a joint gain | worth of each observation type | yes, but expensive | bookkeeping, no score gain |
| 17 | **Arrow / Condorcet**: rank votes can cycle | combining experts | our experts give numbers, not ranks | no use; combinations are closed |
| 18 | **Compressed sensing**: few readings recover a sparse signal | few heights to full column | readings are neighbouring heights, not random mixes | row 7 is the right tool |

Rows without a source are standard results stated from general knowledge; no paper was checked for them.

## 3. Ranked ideas
### 1. Mirrored copula per zone. PASS on joint v-T events
- **Change:** flip the sign of v south of the equator, fit one table for |lat| 0-20, 20-45 and 45-90, flip back after the draw.
- **Mechanism:** poleward wind carries warm, moist air; "poleward" is +v in the north and -v in the south.
- **Rule:** at days 7-10, seen / told at least 1.3 in both hemispheres and .85-1.15 after the change. **v-T passes. v-RH passes in the north and fails in the south (1.24).**
- **Size:** joint event rates move from 1.4-1.75 to about 1. Layer-mean scores move by under 1 %.
- **Cost:** three tables, one sign, a latitude lookup, a refit on the usual fit years, then the normal gate. No training.
- **May get worse:** v-RH at days 1-3 (F2); a jump at zone edges unless tables are blended.
- **Closest closed idea:** rank reorder from balloons (0lq, 13 variants) changed member order without splitting the hemispheres. In climatology mode dr.37 needs the same sign rule.

### 2. Live update from a partial profile. NEW TASK, rule FAILED
- **Change:** a call that takes readings at any heights and returns the updated column.
- **Rule:** with 0-3 km measured, 5-12 km at least 5 % better at every lead and at least 2 % better than the dull way. **Failed:** 0 % at day 1, and only 0-1.5 % over the dull way for wind and T.
- **Still useful:** the tool cannot do this today, and next to the measured heights it gives 5-10 % at day 1. The dull regression is enough for wind; use the matrix when T or RH must follow from other variables.
- **Cost:** small, no training. **May get worse:** nothing if no reading is given; at day 1 some cells are .1-.3 % worse.
- **Closest:** dr.31 / dr.32, the same idea in climatology mode.

### 3. Mix the three older runs after the net. Rule FAILED, gain small and steady
- **Rule:** at least 2 % over a shift-and-scale baseline in 8 of 16 cells at days 4-6. **Result:** 1 cell (mix), 2 cells (mix plus a spread that grows with the jump between runs).
- **Size:** all 16 cells better, -.5 to -2.5 %, every interval below 0. The 16-cell mean is about -1 % at days 2-4 and -2.2 % at day 9. Weight on the newest run .49-.91.
- **Cost:** three more runs fetched per call. Whether the live source offers them was not checked.
- **Closest closed idea:** one older run as a net input (BR13b, -.7 to -1.6 %): same size. Worth it only if older runs are fetched anyway.

### 4. Pick whole profiles for expensive users. Rule FAILED
- **Change:** draw 400, keep the 10-20 that best represent them. n = 10 does about as well as 40 plain members for drift and mean T, but not for shear (2 of 4 outcomes, 3 needed). Takes 89-184 ms.
- Useful only if each member feeds a slow simulation. The served default of 200 plain draws is better otherwise. Sobol and antithetic draws were closed for training noise, not for members.

### Sideline specs
- **S1. Members that stay coherent over lead days (new product).** *Why:* a user planning several days needs one member to be one story. *How:* covariance = lead x (variable x height) as one or two product terms (a guess: row 6 shows this only for variable x height). *Needs:* neighbouring leads of the same run, which means a download. *Pass:* spread of the day-to-day change within 10 % of the real one, single-day scores unchanged. *First cheap check:* one month of runs, correlation of errors 24 h apart in the same run; stop if below .3.
- **S2. Mirrored rows in training (model design).** *Why:* doubles the rows and builds in the v-T sign. *How:* add the reflected copy of each row with a low weight, or share weights only in the free-atmosphere layers. *Pass:* at least 1 % in 8 of 16 cells, no cell more than .5 % worse. *Cost:* one training run. *Warning:* T5 shows today's net is worse on mirrored input, most near the ground. **Low priority.**

## 4. Killed
| Idea | Result | Why |
|---|---|---|
| T5 mirrored second look | 0 cells better by .5 %; 7 / 9 / 11 of 16 worse at days 1 / 5 / 10, up to +2.5 % near the ground | hemispheres differ in land and orography. The true mirror still beat the placebo without the v flip in all 48 cells |
| Cleaning the correlation matrix | not run as a score test | F4: too little noise to remove; a pooled refit gives nothing either |
| Antithetic, lattice and Latin hypercube members | antithetic and lattice win 0 of 4 outcomes; Latin hypercube passes the written rule but its shear error is 1.19 against .46 for plain draws | it cuts smooth profiles into steps |
| Mirrored copula as a drift improvement | at most .44 %, rule 1 % | drift depends on u and v, not on the v-T tie |

Variants run: 4 copulas, 5 member designs, 2 mixes, 3 update arms with 5 observation sets, 1 mirror plus a placebo.

## 5. Open questions
1. Does any user of forecast members use wind and temperature together? If not, idea 1 is a realism repair and not a priority.
2. Does v-RH in the south need its own table at days 7-10?
3. How much is a reading worth when taken 6-24 h before the valid time? This decides idea 2 and needs data the sample lacks.
4. The latitude-dependent copula test of the atmosphere part (`scripts_atmosphere/t5_latcopula.py`) had no result yet; compare before building idea 1.
5. The zone tables here come from 60 valid times of 2021. A served version needs a refit on more years.
