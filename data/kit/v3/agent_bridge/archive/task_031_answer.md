# Answer to task_031

answered 2026-12-25 18:23; check it before use

# task_031 answer: links the members lack

## 1. Answer
1. **One common cause: the loss hardly sees weak links.** It is not the 4 members and not the noise size. One score covers nearly all of them: random directions in whitened layer-mean space (blueprint `layer-white-slices`, COMPLETE).
2. **Two figures in the packet are out of date or fragile:** `lw3` already repairs T 1-5 / 12-18 km below 18 km (-.43 to -.45, balloons -.47). Line 1 of the turning rule should use the half difference (S - N) / 2 before `lx10` is scored.
3. **18 km join:** give the upper part u, v, T at 16, 17, 18 km; in the tropics also the T 1-5 km mean.

## 2. Evidence
All numbers: 2019-21, raw, minus the ensemble mean, station mean out. No 2022+ row scored. "Toy" = one free covariance (132 u, v, T numbers), **no network**, Adam on sampled losses with m = 4 unless said otherwise.

### A. Common cause
Members of finished nets (seed 0 / second seed where there are two):

| | turning N | turning S | v-T 0-1 km (>25 deg) | T 1-5 / 12-18 | T 5-12 / 12-18 |
|---|---|---|---|---|---|
| balloons | -.127 | +.160 | +.336 | -.469 | -.244 |
| `mr16_base` / `base2` | +.009 / -.064 | +.076 / -.012 | .053 / .061 | -.221 / -.276 | +.164 / +.124 |
| same, 64 noise numbers | -.030 | +.021 | .040 | -.254 | +.142 |
| `siteT10_lw3` | -.051 / -.054 | +.034 / -.018 | .041 / .063 | -.436 / -.429 | -.111 / -.115 |
| `lx6_lw3` | -.021 / -.063 | +.042 / -.026 | .293 / .295 | -.454 / -.433 | -.117 / -.119 |

- **Noise size: no.** Doubling the noise numbers moves no link towards the balloons.
- **Members: no.** Toy with today's loss: T 1-5 / 12-18 goes -.260 to -.255 with m = 4 and to -.294 with m = 16 (balloons -.464). v-T stays at .077 with both (.339).
- **Network: not needed to explain it.** The free covariance has no network and no batch groups, and today's loss still leaves the links where they were (43 of 153 layer links off by more than .1 before, 46 after 900 steps). I did not test the batch-group size itself.
- **Reason:** the energy score's gain grows with the square of a weak correlation and is spread over 179 numbers. Same picture as task_007 (tie removed: energy score changes .00 %) and task_020 (weight 1 in place of .1 leaves 37/24/21 directions short, 38/24/21 before).
- **Correction:** the -.07 for the lower-upper link comes from the older fine-tuned nets. Fine-tunes with `lw3` (`ftE`, `ftJ`) hold -.44 to -.51. Still open below 18 km: T 5-12 / 12-18, half of the balloon link.

### B. One score for all
Toy, start = `siteT10_lw3` members, 2,000 steps, poleward of 25 deg, v mirrored in the south.

First run, all stations, W from the same covariance as the target (flattering):

| loss added | turning | v-T | T 5-10 / 12.5-17 | links off >.1 of 153 |
|---|---|---|---|---|
| balloons | -.145 | +.340 | -.489 | 0 |
| start | -.044 | +.041 | -.357 | 47 |
| `lw3` | -.068 | +.088 | -.508 | 39 |
| `lw3` + `lx10` | -.139 | +.349 | -.510 | 28 |
| whitened slices 1.0 alone | -.141 | +.305 | -.487 | 3 |
| same, W from the plain climate covariance | -.151 | +.138 | -.389 | 22 |

Second run, **W fitted on half the stations (341 cases), target = the other half (324 cases)**:

| loss added to `lw3` | turning | v-T | T 5-10 / 12.5-17 | links off | CPU s |
|---|---|---|---|---|---|
| balloons, target half | -.140 | +.279 | -.472 | 0 | |
| balloons, fit half | -.148 | +.393 | -.506 | 50 | |
| start | -.044 | +.041 | -.357 | 38 | |
| `joint_slice_weight` .5 (code in `ashl.JointLoss`) | -.077 | +.142 | -.493 | 18 | 158 |
| **whitened slices .5** | **-.118** | **+.250** | **-.474** | **2** | 63 |
| whitened slices 1.0 | -.125 | +.284 | -.478 | 1 | 64 |

- **What makes it work is the whitening by the residual** (balloon minus ensemble mean), not the slices. With the plain climate covariance 22 links stay off. This also qualifies the comment in `ashl.JointLoss` that random directions only repeat the energy score: true unwhitened, not true whitened.
- **Against the nearest ideas:** `joint-profile-loss`: its slices do hold 132 band pairs, but among 906 sums in one mean, so each link gets little weight. `split-energy-score` separates surface and profile and does not touch links inside the profile. `ashl-chart` acts on stability, not on links between layers. mr.41 `cn_es` whitens all levels and gave no signal (task_007).
- **Named pairs stay faster on their own link.** `lx10` is the better tool if turning and v-T are all you want. The new score is for the links nobody has named.

**Ceiling.** Diagnostic only, HIDES if shipped: `lx6_lw3` members mapped to the balloons' 18 layer correlations, cross-fitted over station halves. CRPS change, seed 0 / second seed:

| | change |
|---|---|
| 0-1 km shear | **-5.7 % [-7.7, -3.6] / -5.1 % [-7.1, -3.3]** |
| levels, steps | within .2 % |
| shear 1-6 km | +.03 / +.07 % |
| shear 8-14 km | +.5 / +.4 %, seed 0 range holds 0 (second not noted) |
| column mean T | **+1.0 % [.5, 1.4] / +.8 % [.3, 1.3], worse** |
| low Ri share 3-6 km | +1.3 / +1.4 per 1000, over the guard of 1 |

So the real prize is low-level shear, about 5 % at most. Everything else is a tie or slightly worse. The low Ri guard is the likeliest way to fail.

### C. The turning rule
I read the replaced line 1 (share closed, mean of two seeds >= .40 in both hemispheres, closed under .25). Seed noise is mostly a **common offset** of north and south: over 9 base nets N and S correlate at .94. An offset helps one hemisphere's share and hurts the other's, so a rule asking for both pays for it twice. Seven same-seed pairs of base nets give a change noise of .027 (offset) and .006 (half difference).

| true share closed | passes now | closed now | passes with half difference | closed with half difference |
|---|---|---|---|---|
| 0 | .00 | 1.00 | .00 | 1.00 |
| .25 | .00 | .90 | .00 | .50 |
| .5 | .45 | .16 | 1.00 | .00 |
| .7 | .90 | .02 | 1.00 | .00 |
| 1.0 | 1.00 | .00 | 1.00 | .00 |

- **Pass by accident: no**, under either line. **False fail: yes**, if the true share is near half.
- **Proposed line 1:** share closed of (S - N) / 2, mean of two seeds, same limits (.40 pass, .25 closed). Print the common offset (S + N) / 2 beside it. When I looked, `lx10` was trained but had no bench or score file, so this can still be changed fairly. Once a score exists it cannot.
- **Layers do not match:** the loss acts on 0-0.3 with 0.5-1.5 km, the reader measures 0-1 with 1-3 km. In the toy the loss still moves the reader's number (-.044 to -.139), so a miss would not be explained by this alone.

### D. The 18 km join
Balloons 2005-2021, 180 stations, station x month mean out, linear fit through 2018, tested on 30,416 columns of 2019-21. Link of T 1-5 km with T 18.5-21 km that survives if the upper part knows only:

| upper part is told | all | <30 deg | 30-60 | >60 (10 stations) |
|---|---|---|---|---|
| (balloons) | -.350 | -.262 | -.409 | -.185 |
| T at 18 km | -.306 | -.083 | -.401 | -.225 |
| T 18 km + coldest-point height | -.265 | -.074 | -.364 | -.205 |
| u, v, T at 16, 17, 18 km | -.350 | -.113 | -.424 | -.213 |
| T 18 km + T 1-5 mean | -.348 | -.241 | -.407 | -.190 |
| T 18 km + 12 layer means | -.346 | -.232 | -.407 | -.187 |

- **Outside the tropics** 16-18 km carries all of it. `strat_columns.STATE_M` (each km from 14 to 18) already covers that.
- **In the tropics** it carries under half; the T 1-5 km mean brings it to -.241 of -.262. Explained variance of T 18.5-21 there: .115 (T 18), .155 (with T 1-5), .221 (12 layer means).
- **Coldest-point height** (my stand-in for the tropopause) does not help.
- **The -.44 itself (T 1-5 with 12-18 km) lies below the join.** On these columns it is -.627, and no single quantity carries it: T 5-12 mean -.299, T 11 km -.107, coldest-point height -.030, u, v 5-12 km +.009. It has to be learnt in the lower net, and `lw3` does that. For the splice at 11 km: T at 11 km alone would keep about a sixth.
- **Higher up the link fades:** T 21-25 km -.189, T 25-28 km -.086.

## 3. What could make it wrong
- **The toy is Gaussian and has no network.** It shows what the loss asks for, not what a net will learn. Real gains are usually smaller.
- **The two station halves differ from each other** by 50 links over .1, more than the start differs from its target (38). So "2 links off" is against one half's sample, and 324 cases do not pin down the truth.
- **W must come from the residual.** Built from the climate covariance the effect is much weaker. In training it needs one forward pass of the control net on rows <= 2018, which I did not run.
- **`lx6` + `lw3` + slices was not run as a toy.** The nearest arm run is `lw3` + `lx10` + slices 1.0 (0 links off, W from the same data).
- **RH and the surface numbers are left out** of the 18 layer means.
- **Rule odds** rest on seven pairs that share some nets, so .006 may be too small. With twice that noise the half difference is still the safer measure.
- **D is linear**, and north of 60 deg it rests on 10 stations.

## 4. Next experiment
**Order:** (1) change line 1 of the turning rule now, before `lx10` is scored; (2) read `lx10`; (3) run this blueprint only if low Ri holds there. If `lx10` passes, it becomes the control in place of `lx6_lw3`.

#### 1. id_and_title
- id: layer-white-slices
- title: CRPS of random directions in whitened layer-mean space (u, v, T x 6 layers)

#### 2. target_bottleneck
- target: iss.17 turning, iss.20 v-T tie, iss.19 T 5-12 with 12-18 km, 0-1 km shear
- gap: turning N/S -.021/+.042 and -.063/-.026 against -.137/+.165; T 5-12 with T 12-18 km -.12 against -.24; 0-1 km shear CRPS could fall about 5 % (map, 2019-21)

#### 3. thinking_move
- move: EQUATION_IMPORTER

#### 4. exact_math_and_mechanism
- equation: L = L0 + w mean_k fairCRPS(d_k' W A s, d_k' W A y); A = layer means, W = C^(-1/2), C = covariance of A (y - ensemble mean) on rows <= 2018; d_k = 32 unit vectors drawn anew each step; w = .5
- shapes: s [B,m,132], y [B,132], A [18,132], W [18,18], d [18,32]; score on [B,m,32]
- fixes: FIXES because it is a proper score of the raw members in training; no blend, inflation or later step. Whitening gives a weak link the same say as a strong variance

#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1541-1543, after the layer_cross_weight term, same y_layer target; W from a small npz made once from the control net's rows <= 2018
- flag: layer_white_weight = .5, off = 0 (default 0, old nets bit for bit the same)
- onnx: same graph
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: raw against raw, same seed, control mr33_lx6_lw3

#### 6. graveyard_clearance
- nearest: joint-profile-loss (joint_slice_weight), rescaled-kernel-scores, mr.41 cn_es, mahalanobis-lodl
- difference: whitened by the residual and only 18 layer numbers; joint_slice_weight spreads 906 fixed sums, unwhitened, and leaves 18 of 153 links off in the toy against 2 here, at 2.5 times the CPU time

#### 7. falsifiable_prediction
- metric: turning half difference closes at least .40 of its gap; 0-1 km shear CRPS falls 2 to 4 %
- flight: 0-1 km shear better; levels tie within .3 %; column mean T up to 1 % worse
- why: no-network toy, W fitted on half the stations and scored on the other half: turning -.044 to -.118 (balloon -.140), v-T .041 to .250 (.279), T 5-10 with 12.5-17 km -.357 to -.474 (-.472)

#### 8. discriminating_screen_2019_21
- data: 2019-21 rows, raw, base from step 0, mr33_lx6_lw3 recipe with and without the term, seed 0 then the second base seed
- hours: 0.5 training per seed (control log: 1,542 s); bench and readers come on top, not timed
- pass: mean of two seeds closes at least .40 of the half-difference turning gap, 0-1 km shear CRPS at least 2 % better with its range clear of 0, v-T at least +.24, low Ri 3-6 km up by at most 1 per 1000, no cell >1 % worse with a clear range
- fail: seed 0 misses the v-T, low Ri or cell line, or 0-1 km shear moves less than .5 %; or the two-seed mean closes under .25 of the turning gap

**Not checked:** batch-group size, GPU time of the new term, effect on the balloon fine-tune, anything on 2022-23. **Compute note:** the toys took about 4 to 6 minutes per run (CPU, 4 threads), over the one-minute guide. Nothing was saved.
