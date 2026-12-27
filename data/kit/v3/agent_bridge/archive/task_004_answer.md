# Answer to task_004

answered 2026-12-24 19:48; check it before use

# Answer to task_004

All numbers come from read-only inline checks; no script was saved, so each section says what was computed and from which file. Ranges are 95 %, stations (or rocket flights' stations, or mast months) redrawn 1,000 times. 2019-21 for A, 2016-18 for B, rockets 1969-88 for D, masts 2019-21 for C.

# A. Splice cause and repair

## 1. Answer
The splice alone breaks the link; scaling, bank and loss are not needed. `q7_pair` should regain less than half for T, because the fine-tuned low part no longer follows its own base member. Best next arm: the regression splice dr.20 (`ft_anchor_gain`), whose target keeps the link and whose trained net already shows it.

## 2. Evidence
**A1. Control: base members used as the data.** One base member below 11 km, another base member above, joined by `anchor_splice`. No balloons, bank, scaling or loss. 1,538 cases, `i5e_base`; poleward of 60: 504 cases, 14 stations. T link:

| km | balloons | base | target today | control | fine-tune s100 |
|---|---|---|---|---|---|
| 11-14 | .73 [.68, .79] | .72 [.69, .74] | .53 [.50, .56] | .52 [.50, .54] | .51 [.50, .53] |
| 12-15 | .74 [.69, .79] | .73 [.70, .76] | .41 [.38, .43] | .41 [.39, .44] | .45 [.44, .47] |
| 13-16 | .79 [.74, .83] | .78 [.75, .80] | .49 [.45, .51] | .50 [.47, .53] | .54 [.52, .57] |
| 14-17 | .81 [.76, .86] | .83 [.82, .84] | .73 [.71, .75] | .74 [.72, .75] | .73 [.71, .74] |
| 12-18 | .49 [.40, .57] | .54 [.52, .57] | .22 [.20, .24] | .22 [.20, .25] | .22 [.19, .25] |

- T scaling (1.525 on the control's offset): .64 / .41 / .40 / .66 / .17. It moves the pattern, it does not cause the loss.
- Bank, scaling and loss on, but T anchor fading to the data (`gx22k_tfade3_s100`): .65 / .67 / .79 / .82 / .48. The link stays. That arm also had another learning rate. `mr16_base` was trained with bank and scaling over the whole column and keeps the link too (`splice_link_toy_1.json`: base .69 / .73 / .77, fine-tune .54 / .46 / .52).
- The break moves with the seam: seam at 12.5 km gives .65 / .63 / .54 / .49 / .12, at 9.5 km .56 / .61 / .74 / .81 / .44.

**A2. How `q7_pair` can fail.**
- *Link, the main risk.* Its fixed point is upper = base upper + taper x (own low - base low at 10.5 km). That holds the link only if the low part still follows the base member drawn from the same noise. Same-noise correlation today: T .58 at 12 km and .54 at 10 km, u .63 to .68, v .76 to .80. The low offset is detached in `pair_anchor_loss`, so nothing pulls it back. Fixed point with today's low part: T .51 / .51 / .63 / .77 / .29, about 5 / 20 / 35 / 45 / 22 % of the loss regained. u gains nothing at 12-18 km, v about 10 %.
- *Spread.* T sd at 14 km: base 3.85, fine-tune 3.16, pair fixed point 3.44. The dip stays by about half.
- *Taper.* It scales the offset by one number for all heights; the balloons' regression changes sign with height. This matters most in the tropics.
- *Weight 1.0.* A guess. It pulls each member to one point while the CRPS pulls the low part to the data, so read the same-noise correlation at 8-10 km after training.
- *NaN and masks.* No NaN found: masked columns give 0 in `ssr_loss` (eps 1e-6). Two soft faults: masked columns dilute that mean, and in `derived_loss` the cold-point term gives no signal above the seam. T has no cross term on data (`cross_vars` is u, v), so nothing else teaches the T link over the seam.

**A3. dr.20.** Not judged on this link: 0x6 read CRPS, tail and variogram cells. Its target, from `splice_gain_i5e_base.npz`: T .75 [.72, .78] / .78 / .82 / .85 / .56. Trained `dr25dr20` against `dr25` (120 cases, 100 members, CPU):

| km | T with | T without | u with | u without | v with | v without |
|---|---|---|---|---|---|---|
| 11-14 | .69 | .52 | .71 | .73 | .78 | .75 |
| 12-15 | .69 | .42 | .70 | .64 | .75 | .71 |
| 13-16 | .73 | .53 | .70 | .54 | .75 | .62 |
| 14-17 | .78 | .72 | .74 | .68 | .85 | .81 |
| 12-18 | .43 | .19 | .40 | .32 | .58 | .51 |

That is 70 to 85 % of the T loss, except 14-17 km (about half).

**A4. u and v.** Yes, higher up. 13-16 km: u balloons .82 [.76, .87], base .76, fine-tune .54 [.53, .57]; v .86, .80, .61 [.59, .64]. No loss at 11-14 km.

## 3. What could make it wrong
`i5e_base` was fitted through 2021, so its links on 2019-21 are seen data (the `mr16_base` toy agrees). The dr.20 reading has 120 cases and no range. The pair fixed point uses a fine-tune trained without the pair loss; if that loss raises the same-noise correlation of T at 10 km to about .8 or more, I am wrong.

## 4. Next experiment
Let `q7_pair` finish. Then one arm: `mr16_s100` + `ft_anchor_gain`, table refitted on `mr16_base` with years to 2018 (`docs/ideas/deep_research_2026-12-21/scripts_pregrace_spec/fit_splice_gain.py`; the present table goes to 2021 and may not be used).
**PASS:** T links poleward of 60 at 12-15, 13-16 and 12-18 km each regain at least half of the gap base minus `mr16_s100`, range above 0; u and v at 13-16 km rise, range above 0; no CRPS or tail cell more than 1 % worse with its range above 0. **FAIL:** any of these. Watch the faults seen at 0x6: T 5-12 km +.7 %, wind above q90 at 0-1 km +1.1 % (s100), T 12-18 km +.8 % (s200).

# B. mr.48 memory

## 1. Answer
One scale for wind and T is a cause, not the only one: the best single pair of scales reaches about 11 of 16, own scales for wind and T about 13. The larger fault is one scale pair per whole-column pattern with an exp(-d/L) law. Blueprint below: checked COMPLETE; honest forecast 11 to 13 of 16, so it may miss the present rule.

## 2. Evidence
**B1. Ceiling** (one multiplier on the latent judge's ratios; all cells fit only if max/min is at most 1.22):

| | both | wind alone | T alone |
|---|---|---|---|
| 24 h apart | 1.43, 5 of 8 | 1.24, 3 of 4 | 1.20, 4 of 4 |
| 100-300 km | 1.55, 6 of 8 | 1.55, 2 of 4 | 1.07, 4 of 4 |

This assumes that a scale change moves all cells by the same factor.

**Why the laws fail** (674 stations, 2016-18, 20-50 deg, u / v / T):

| pairs | balloons | table |
|---|---|---|
| 12-18 km, 24 h | .66 / .54 / .61 | .45 / .32 / .52 |
| 5-12 km, 48 h | .32 / .14 / .33 | .26 / .14 / .27 |
| 12-18 km, 100-300 km apart | .83 / .84 / .84 | .67 / .64 / .74 |
| 5-12 km, 600-1200 km apart | .31 / .34 / .48 | .41 / .39 / .48 |

exp(-d/L) falls too fast near and too slowly far away.

**B2. Fit of the new law** (fit 2016-17, tested on 2018; rms log error of the likeness):

| | 12 h | 24 h | 48 h | 100-300 | 300-600 | 600-1200 km |
|---|---|---|---|---|---|---|
| today's table | .203 | .125 | .120 | .236 | .170 | .085 |
| four fields | .141 | .053 | .028 | .138 | .057 | .049 |
| floor (fit years themselves) | .024 | .020 | .020 | .052 | .031 | .028 |

Dealing toy on real generator columns (60 pairs per kind, a five-field version), corridor -> new: 24 h wind 1-5 km .76 -> .81, 5-12 km .77 -> .84; T 1-5 km .81 -> .93; 100-300 km wind 5-12 km 1.24 -> 1.20.

**A limit of the rule itself.** On the 24 h pairs the raw member sd is only .81-.88 of the balloons' miss for wind and .82-.94 for T. Even perfect memory then gives differences that are too small. Print the likeness with own spread divided out next to the size, decided before the run. Do not relax the verdict.

**B3. Landing at 18 km, 100-300 km apart.** Above 5 km the law makes neighbours too different: wind difference 1.10 at 5-12 km and 1.06 at 12-18 km in the latent judge, 1.38 and 1.30 in corridor. The drift integral adds those heights up. Landing from 5 km, where wind is too alike (.71, .84), does not get worse (-.8 %). This is a reading of the cells; I did not run a landing test with single layers swapped.

**"Bit for bit".** The set of values at each height stays identical. Couplings between heights do not: speed changes up to .28 %, landing 5 km up to .07 % in the toy. Strict identity of whole columns would allow only a permutation of whole members. I argue, but did not test, that this cannot give wind and T their own memory.

### Blueprint (`check-blueprint`: COMPLETE)

## 1. id_and_title
id: keyed-coregional-memory
title: Memory with its own time and length scale for wind and T at every height, from four shared random fields (mr.48, third form)

## 2. target_bottleneck
target: iss.31 (day-to-day and place-to-place differences); plan row mr.48, shadow fault SH-5
gap: 2019-21 judge, size of differences against balloons, rule .90-1.10. Latent form 10 of 16 cells inside (T 24 h 0-1 km 1.26, wind 100-300 km 0-1 km .71), corridor form 7 of 16 (mr48_judge_latent.json, mr48_judge.json).
  Likeness of balloons 24 h apart, 20-50 deg, 12-18 km, u / v / T: .66 / .54 / .61; the fitted table gives .45 / .32 / .52 (674 stations, 2016-18). 600-1200 km apart, 5-12 km: balloons .31 / .34 / .48, table .41 / .39 / .48.

## 3. thinking_move
move: ASSUMPTION_DELETER

The deleted assumption: one height pattern of the whole column has one time scale and one length scale. The balloons do not obey it.

## 4. exact_math_and_mechanism
equation: o(t,p) = sum_j A_j z_j(t,p), j = 1..4; corr of z_j between two draws = m(|dt|/s_j) m(d/L_j), m(x) = (1 + x) exp(-x); A_j A_j^T = B_j, sum_j B_j = C0 (lag-0 correlation of u, v, T at 44 heights).
  Covariance of o at lag dt and distance d is sum_j B_j m(dt/s_j) m(d/L_j): every height and variable gets its own mix of scales, and every B_j positive semi-definite makes the whole law valid.
  (s_j, L_j) = (5 h, 60 km), (5 h, 900 km), (20 h, 450 km), (60 h, 900 km). B_j by the Goulard-Voltz loop: B_j <- PSD part of sum_l w_l phi_jl (C_l - sum_{i != j} B_i phi_il) / sum_l w_l phi_jl^2, lags l = 0, 12, 24, 48 h and 100-300, 300-600, 600-1200 km with weights 4, 1, 3, 1, 4, 2, 1; 300 rounds, per belt.
  z_j comes from the keyed random numbers of keyed_memory.noise, with waves drawn for m instead of exp(-x): radial law cdf (2/pi)[arctan r + r(r^2-1)/(1+r^2)^2]. The column's own values are then dealt by the rank of o, as deal() does today.
shapes: B_j (3 belts, 132, 132) in the fit; shipped A_j (3 belts, 132, r_j) with sum r_j <= 48; z_j (100, r_j); o (members, 3, 44)
fixes: FIXES because the joint law of two draws is replaced by one that can hold the balloons' law; no value is widened, blended or moved, and the raw values at each height stay the same numbers

## 5. code_insertion_point_and_shipping
insertion: tempest/output/keyed_memory.py:73-95 (patterns, deal: a second branch when the table holds A); scripts/global/v3_mr48_memory.py (fit: new form "coreg", judge unchanged)
flag: table key "form" = "coreg"; without a table the call is as today, bit for bit
onnx: none, numpy only, no torch
bundle_mb: 72.5 (72.4 today + 3 x 132 x 48 float32 values, about 0.1 MB)
latency_ms: 195 (131 measured today + about 60 for 48 random columns on this machine; 93 columns cost 112 and would reach 243, too close to 250)
parity: random numbers are made in blocks of 100 with their own key and then cut, and dealing is done on the full 100; M=1 gives member 0 of M=100

## 6. graveyard_clearance
nearest: oscspde-lmc-warp (reopen_if "without warp and quantile map"); s1.198 (time memory); mr.48 corridor 0x4d and latent 0x49
difference: no warp, no quantile map. The dead forms carry one scale pair per pattern or one for all; this one carries a sum of covariances, so the law differs by height and variable. That is a different covariance, not another value of the same scales

## 7. falsifiable_prediction
metric: rms log error of the likeness, fit 2016-17, tested on 2018 stations: 24 h .125 -> about .055, 48 h .120 -> about .03, 300-600 km .170 -> about .06, 100-300 km .236 -> about .14. Judge 2019-21: 24 h sizes 7-15 % larger than corridor, 100-300 km wind 3-10 % smaller; 11 to 13 of 16 cells inside, not 16
flight: landing difference between two launches 24 h apart grows towards the balloons' (corridor too small at 1-12 km); between two sites 100-300 km apart it shrinks; one flight alone (apogee, drift, Max-Q) unchanged within .3 %
why: the stratosphere remembers longer than the troposphere, and wind less long than T near the ground

## 8. discriminating_screen_2019_21
data: 2019-21 pairs of the mr.48 judge, raw model, table fit through 2018
hours: 0.7
pass: (a) likeness error, 2019-21, own spread divided out: at least 40 % lower than corridor at 24 h and 300-600 km, station range below 0; (b) at least 12 of 16 sizes within .90-1.10 and none further out than in the latent form; (c) landing change at 5 and 18 km not worse, range not wholly above 0; (d) values at each height the same set, bit for bit; speed changes and landing 5 km within .3 %; (e) same members in any call order; call <= 250 ms
fail: (a) missed closes the covariance sum for good; (a) met and (b) missed says the leftover is the raw spread, not the memory: then mr.48 waits for a spread repair in training and gets no further memory form

## 3. What could make it wrong
- The 2018 table numbers used about 93 or more columns. The cut to 48 for speed is **not tested**; it is the first thing to check.
- The four scales were picked among six sets by looking at 2018, so the 2018 errors are slightly flattering. 2019-21 is the first clean test.
- 100-300 km stays 1.1-1.28 too large in the two outer belts: the 60 km field is forced by the lag-0 noise.
- Clause (b) asks 12 of 16, less than today's 16. If you keep 16, I expect a FAIL.

## 4. Next experiment
Field 8 above; first the 48-column fit on 2016-17 against 2018. **PASS:** each of the six errors within .02 of the table row "four fields". **FAIL:** stop, or find a cheaper field.

# D. 76 km refit

## 1. Answer
The chain of regressions is right, but use the **2** levels below, not 3. It is always positive and gives the right bends; 1 level fails, 5 is worse on unseen stations. Missing is not fully at random, and the top kilometres of each flight and the sensor type matter more than the order.

## 2. Evidence
`data/kit/v3/upper/laneE/rocket.npz`, sensor 051 out, 21,904 flights 1969-88, u and v, 5-sigma clip per belt and season, small ridge.

| levels below | held-out log score against 3 (lower is better) | u bend, model / flights, 66-76 km | v bend | negative eigenvalues |
|---|---|---|---|---|
| pairwise (today's idea) | - | 1.25-1.73 | 1.20-1.66 | 7 of 11 fits, down to -.035 |
| 1 | -.02 [-.27, +.22] | 1.08-1.48 | 1.13-1.48 | 0 of 11 |
| **2** | **-.06 [-.12, +.01]** | .78-1.04 | .95-1.07 | 0 of 11 |
| 3 | 0 | .78-1.02 | .93-1.03 | 0 of 11 |
| 5 | +.10 [+.01, +.17] | .79-1.01 | .93-1.02 | 0 of 11 |

11 stations left out one at a time. 4 km and 8 km changes: 1.03-1.16 for order 2. The pairwise line here leaves out your shrink to the belt, so its size is not that of `w13_top.py`.

**Missing not at random.** Flights that end at h against flights of the same station and season that go on at least 3 km:
- wind departure at h: 1.02-1.14 (68 km: 1.14 [1.09, 1.23]);
- last 1 km step: 66 km 1.31 [1.12, 1.61], 68 km 1.13 [1.07, 1.26], 70 km 1.31 [1.01, 1.71];
- step 3 km lower: .94-1.07; its range includes 1 at every height but 64 km (1.06 [1.03, 1.10]);
- regression miss near the end: 68 km 1.10 [1.02, 1.27]; 70-74 km 1.23-1.37 with ranges over 1.

So the excess sits in the flight's own last kilometres. Bend at a fixed 66 km: 18.9 m/s when the flight tops out 1 km higher, 10.6 when 8 km higher. That looks like the sensor settling after release, not weather. The chain uses these levels as if they were wind.

**Sensor.** Regression miss of u at 67 / 70 / 73 km: sensor codes 40x 5.6 / 4.8 / 3.2 m/s, all others 8.2 / 8.8 / 10.3. Type 40x makes most of its flights to 76 km, the others seldom do (codes 031 and 600: 3 % and 1 % of flights above 60 km). So the mix of sensors changes with height. I do not know which is closer to the truth: 40x may smooth, the others may be noisy.

**Recipe.**
1. Years 1969-88, sensor 051 out, clip and centre as in `w13_top.py`.
2. Blank the highest 3 km of every flight that ends at 58-76 km. This lowers the u miss at 67-71 km from 7.6-8.4 to 6.6-7.1 m/s. Flights with a value at 70 km fall from 3,811 to 2,118, at 76 km from 851 to 680.
3. 36-66 km: covariance from flights complete over 50-66 km (that is what I tested; 36-49 km as today).
4. For h = 67 to 77: regress (u, v) at h on (u, v) at h-1 and h-2, ridge .5 on the covariance, all flights that have the three levels. Pool by belt; if a belt has under 100 flights at 76 km, pool all belts.
5. Build up: C[h, lower] = A C[parents, lower]; C[h, h] = A C[parents, parents] A' + S. No eigenvalue clip.
6. Then H and Q from C as now.

**Pass rule.** The rule in the header of `w13_top.py`, unchanged, and also: smallest eigenvalue above 0 without a clip in every cell; bend at 66-76 km within .80-1.25 of flights with their top 3 km blanked; held-out log score, stations left out, not worse than pairwise; the same sign of result when judged on 40x and on the other sensors alone. If the two sensor groups disagree, do not ship: the target is then not known.

## 3. What could make it wrong
Eleven stations, and three of them (91366, 72391, 74794) hold most flights above 74 km. My folds pool by belt, not by season. I tested the blanking on the pooled fit, not on left-out stations. It also throws away real wind if flights end early in strong shear.

## 4. Next experiment
`w13_top.py` with the recipe, orders 2 and 3, top blanked by 0 and 3 km, judged with the rule above. Order 3 is chosen only if its held-out score is better with range below 0.

# C. Form S near the ground

## 1. Answer
No T levels between 2 m and the lowest pressure level are in the repo, but hourly ERA5 surface heat flux is, and flux plus wind gives the 10-50 m T step. At Lindenberg it beats the straight line by 31 %, at Karlsruhe by 45 %. **It still fails the row's rule:** worse in calm wind at Lindenberg, worse than form L at Karlsruhe. Ship L or nothing for now.

## 2. Evidence
**Data in the repo**
- `data/raw/era5_d22_ts/p<index>.npz`: `sshf` (hourly, 100 J/m2, downward positive) at the store points; `times.npz`, 1991-2023. Use hours before 2019-01-01.
- `data/raw/era5_global/<yyyy>-<mm>.npz`: `u10, v10, u100, v100, t2m`, 7,483 points, one hour per day that moves through the clock. 1999-2018 gives 22-28 samples per month and hour; use 1991-2018.
- `data/raw/era5_static/era5_invariants.npz`: `lsm` for coast.
- Not usable: `data/raw/era5_ml` holds model levels 1-62 only (above about 15.5 km); `models/global/stab_clim_le2020.npz` goes to 2020.

**Table.** For each sample solve Monin-Obukhov for u* and L from the flux and the 10-100 m speed change, take the potential temperature step 10-50 m, average by month and hour. Form S then uses it with the member's own wind change.

**Test.** Mast's own wind at the two ends goes in, the level between is the truth. Speed error change against the straight line, %:

| Lindenberg 2019-20, 10-50 m, truth 20 and 40 m | all | night | below 3 m/s | against L |
|---|---|---|---|---|
| L | -3 [-14, +10] | +40 [22, 58] | +65 [46, 84] | 0 |
| S, mast T of the hour | -40 [-43, -36] | -25 | -15 [-19, -10] | -38 |
| S, T table from the mast, 2016-18 (ceiling of any table) | -34 [-38, -30] | -20 | -10 [-16, -2] | -32 |
| **S, ERA5 table** | **-31 [-38, -23]** | -9 [-19, +2] | **+13 [2, 24]** | -29 [-32, -26] |

| Karlsruhe 2019-08 to 2021, 30-100 m, truth 60 m | all | night | below 3 m/s | against L |
|---|---|---|---|---|
| L | -48 [-50, -45] | -40 | -42 | 0 |
| S, mast T of the hour | -43 [-46, -40] | -28 | -34 | +9 [5, 14] |
| **S, ERA5 table** | -45 [-48, -43] | -35 | -38 | **+4 [2, 7]** |

**Why it fails.** The ERA5 table is too weak at night: July 00 UTC, Lindenberg, +.3 K against +1.4 K on the mast. Month-hour correlation with the mast is .83 and .85. At Karlsruhe even the mast's own T makes S worse than L, so there the stability formula is the limit, not the table. The nearest store point is 71 km from Karlsruhe, 12 km from Lindenberg.

**Coast, snow, desert** (design only, not tested). Coast: store points with `lsm` .1-.9 use form L, since the cell mixes land and sea flux. Snow: the winter months carry it on average; no snow field is used. Desert: nothing special, day steps are clipped at -3 K.

**Would ERA5 model levels solve it?** The lowest ones are near 10, 31 and 54 m (from memory of the level table), fine enough in height. But the too-weak night step comes from the ERA5 surface scheme, so I expect the same fault. Source if wanted: `reanalysis-era5-complete`, levels 135-137, T, u, v, 1991-2018, Copernicus licence; 1 degree, every 5th day, 8 times a day for 10 years is about 7 GB (my arithmetic). Better for the night: tower T, for example the ARM Southern Great Plains 60 m tower. I did not check its size or licence.

## 3. What could make it wrong
Mast winds at both ends are real; a member's own 10-50 m change is smaller or smoother, so gains in the tool will differ. The 50 m wind at Lindenberg is a log line between 40 and 60 m, which favours log forms. Two masts, both inland, both in Germany.

## 4. Next experiment
Do not build the T table yet. First judge L in the tool against the straight line, by night and calm groups. **PASS for L:** the row's own rule. I expect L to fail clause 2 at Lindenberg (night +40 %). Then S needs a night step from towers, fitted on towers that are not judged. **PASS for S:** at both masts no group worse with its range above 0, at least 2 % better than L at Lindenberg and not worse than L at Karlsruhe.

# Not checked
- A: `s25_cross` call site; any net trained with `q7_pair` (none finished).
- B: rank 48; three seeds; the whole call time with the field inside it.
- C: other masts, coast, snow, desert.
- D: seasons one by one; T; the effect on the 1-2 km steps and scores of `w13_top.py`.
