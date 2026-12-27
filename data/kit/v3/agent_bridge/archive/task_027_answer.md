# Answer to task_027

answered 2026-12-25 14:52; check it before use

# task_027: calm stable nights at 10 m

**Queue first:** `mr44_w10_train` crashed at 14:48 with CUDA out of memory in `spec_loss` (22 min in). Its bench and score rows are blocked. `mr44_swap_w10` was training when I looked (14:50) on the same card.

## 1. Answer

1. **The calm share is lost in the target, not in the net.** Balloon departures are drawn without looking at the row's wind direction, so they nearly always add speed. The net then copies the share it is given.
2. **The link is lost in the loss.** Giving the members a link five times the target's changes the loss by less than .005 %. None of the three arms will repair it.
3. **One new cure for the share:** draw departures by wind direction and day or night (blueprint below). It closes about 40 % of the balloon gap in the target. The link needs its own loss term.

## 2. Evidence

Calm = 10 m speed below 1.5 m/s. Link = correlation of 10 m speed with T(1 km) - T(10 m). Fit through 2018; judged on 2019-21 where stated. Everything was printed only; nothing was trained except a 10-second classifier for part C.

### A. Why the link is lost, one number per cause

Training rows, land, below 65 degrees, night, `mr33_siteT10_lw3`. Links are taken about the net's row mean.

| step | link | calm share |
| --- | --- | --- |
| ERA5 | -.142 | .344 |
| target, departures on 70 % of rows | -.089 | .296 |
| net, members within a row | -.012 | .283 |

| suspected cause | number | verdict |
| --- | --- | --- |
| too little loss weight on the 10 m columns | at most +.013 calm share (.283 to .296) | small, and no effect on the link |
| the loss cannot see how T and wind levels pair | member link of -.001 / -.126 / -.246 / -.486 changes the loss by 0 / +.0007 / -.0010 / -.0045 % | **main cause of the link loss**: 54 % of ERA5's link goes here |
| the departure step breaks pairs | link -.142 to -.089 | second cause: 37 % |
| too few steps | links of the four nets -.041, +.005, -.043, -.021 | no sign of it: all four lack the link. I did not test longer training here |
| inputs cannot tell a clear night from a cloudy one | Brier skill for a calm night .011 from the inputs, .076 with the day's stability and 1 km speed added | true, but it limits skill per night. Members could still carry the link |

"Noise shared wrongly" is the second row: the net can link levels, but nothing asks it to.

### Why the share is lost: departures ignore direction

Donors are flights through 2018 from half the places. Judged on 23,310 flights in 2019-21 at the other 299 places. Departures are halved at the ground, as in training.

| target | night calm | calm, most stable third | link | 10 m speed | day calm |
| --- | --- | --- | --- | --- | --- |
| balloon | **.387** | .486 | -.268 | 2.48 | .179 |
| ERA5 | .237 | .228 | -.214 | 2.70 | .133 |
| today, 70 % of rows | **.218** | .219 | -.179 | 2.85 | .131 |
| direction + day/night + speed class, 70 % of rows | **.291** | .301 | -.165 | 2.61 | .171 |
| today, all rows | .210 | .220 | -.115 | 2.94 | .128 |
| day/night only, all rows | .211 | | -.155 | | |
| day/night + speed class, all rows | .224 | | -.125 | | |
| day/night + direction, all rows | .301 | .318 | -.162 | 2.63 | .171 |
| linear shift as in dr.14, all rows | .256 | | -.138 | | |

- Direction does the work. Day/night and speed class add little without it.
- The 100 m night speed also improves: balloon 4.25, today 4.93, new 4.54 m/s.
- The upper wind spread hardly moves: sd of u at 1 / 3 / 10 km is 6.33 / 8.21 / 18.12, against 6.51 / 8.30 / 18.19 today (all rows).
- The link does not improve (-.165 against -.179).

### B. Predictions, written before any arm is scored

Night calm share on land at the judge airports. Now .228; reports .393. The ranges are my judgement, not a fitted interval.

| arm | night calm share | link | reason |
| --- | --- | --- | --- |
| `mr44_w10` | .23 [.21, .25] | -.05 to +.02 | the net already copies its target |
| `mr44_swap` | .31 [.27, .35] | same | airport rows: target .403, net now .208; they hold about .47 of the land night weight at 10 m |
| `mr44_swap_w10` | .36 [.32, .40] | same | same target, learned harder |

If `mr44_w10` alone goes above .27, my "it is the target" answer is wrong.

### C. Best reachable with the present inputs

- **Mean share: about .39 to .40 at airports, so the inputs do not cap it.** A calibrated sampler gives the target's mean share whatever its inputs are.
- Check at airports left out of the fit (190 stations, night, small classifier on the inputs): given .359, real .335, ratio 1.07 [.98, 1.18].
- **What the inputs do cap is where and when.** Correlation between stations is .52. Skill on single nights is almost nil (.011).
- With ERA5 rows as the target, the cap is the target itself: about .22 at balloons today and .29 with the new draw.

### D. Ranking by expected gain per GPU hour

| rank | candidate | expected gain | cost |
| --- | --- | --- | --- |
| 1 | airport rows with the 10 m weight (`mr44_swap_w10`, queued) | +.09 to +.17 calm share at airports | already paid |
| 2 | **`depart-by-flow-direction`** (new) | +.03 to +.06 at airports, and it reaches 10-500 m on every ERA5 land row | CPU screen under 1 h, then one base seed, about 30 min |
| 3 | a second pair, 10 m speed with T(1 km) - T(10 m), in the `ss_link_weight` loss | the only one that can repair the link; no calm share gain | one seed. Wait for the `ss_link_weight` .15 verdict |

Ranks 1 and 2 act on different rows, so they can be combined.

### What the mr.45 / B5-01 brief must respect

- The calm share is a target problem. A night module trained on today's target will learn today's share.
- No spike at zero is needed.
- The current loss gives a night module no reason to link T and wind. The link must be built into its structure or asked for by a loss term.
- The present inputs barely tell calm nights apart, so the regime must be drawn per member, not decided from the inputs.
- Departures by direction are for land rows only: the donors are land balloons.
- Seven stations hold 84-95 % of the missing 10 m calm (proactive_005). Report with and without them.

### Blueprint (`check-blueprint`: COMPLETE)

#### 1. id_and_title
id: depart-by-flow-direction
title: Draw each land row's balloon departure from donors with the same 10 m wind direction and the same half of the day

#### 2. target_bottleneck
target: iss.47 and iss.21, calm share (10 m speed below 1.5 m/s) on land at night
gap: balloons .387, ERA5 .237, today's training target .218 (23,310 flights 2019-21, 299 places that gave no donors). The net copies its target (.283 against .296 on training rows).

#### 3. thinking_move
move: ASSUMPTION_DELETER (deletes: the departure is independent of the row's own wind)

#### 4. exact_math_and_mechanism
equation: today y = V + f d with d drawn from p(d | zone, month), so E|y|^2 = |V|^2 + 2 f V.E[d] + f^2 E|d|^2; the cross term is nearly zero and speed can only grow. Real departures at night oppose the row's wind, so V.d is negative. New draw: d from p(d | zone, month, day or night, octant of V at 10 m), which puts the cross term back.
shapes: key 72 -> 72 x 2 x 8 = 1152 cells; bank (200000, 179) and row index (B,) unchanged; a cell with fewer than 30 donors uses its zone x month cell
fixes: FIXES the training target itself, so the raw net learns more calm nights. Nothing is done to samples: no inflation, blend, calm spike or site correction.

#### 5. code_insertion_point_and_shipping
insertion: tempest/generator/train.py:699 (key in depart_tables) and tempest/generator/train.py:1821 (call); same pattern as depart_by_shear at tempest/generator/train.py:159. The bank needs two new fields per donor, ERA5 10 m u, v and local hour, from tempest/calibrate/balloon_cov.py:99 (bank) and the script that made the siteT10 bank.
flag: depart_by_flow = false (off = bit for bit the same draw). Land rows only (lsm > .5); sea rows keep today's cell, because the donors are land balloons. The cell mean used by depart_scale_anom stays on zone x month.
onnx: no change to the network or its inputs
bundle_mb: 0 added (training only)
latency_ms: 0 added (training only)
parity: network unchanged, so member 0 stays the same for M=1 and M=100

#### 6. graveyard_clearance
nearest: T6b depart_by_shear (rejected), T47 depart_flow_scale, dr.14 depart-cond, killed hide-night-after-sampling
difference: T6b keys on 1-5 km shear size and T47 rescales by speed; neither knows the direction, so the cross term V.d stays near zero. dr.14 shifts the mean linearly and reaches only .256 in the same test. The killed idea changed samples after the net; this changes the target before it.

#### 7. falsifiable_prediction
metric: night calm share of the training target at unseen balloon places .218 -> about .28; net night calm share at the judge airports +.03 to +.06; 10 m to stability link NOT repaired (stays within .05 of zero)
flight: lighter pad and tower winds on calm nights, about 0.3 m/s lower mean 10 m night speed; winds above 1 km unchanged
why: the direction puts back the opposing part of the real departure, and the net has been shown to copy the share it is given

#### 8. discriminating_screen_2019_21
data: data/train/balloon_pairs.npz, donors through 2018 from half the places, judged 2019-21 at the other half, run through the real depart_tables with the training fade and 70 % row share; no locked stations
hours: 0.3
pass: night calm share of the target rises by at least .04 with a 95 % range by station clear of 0, and the sd of u, v at 1, 3 and 10 km moves less than 2 %, and the 10-100 m vector step moves no further from the balloon value than today's
fail: any of the three is missed; then close it without a GPU run

**Toy numbers:** the table above is the toy. The blueprint uses the simpler key without speed class. I measured it on all rows (.301). At a 70 % row share I expect about .28 by interpolation; the same interpolation gives .292 for the key with speed class, where I measured .291.

## 3. What could make it wrong

- **The test did not use the real bank.** I drew whole balloon departures myself. The siteT10 bank, its x1.3 wind scale and the station mean step were not in it. The blueprint's screen covers this.
- **Balloon 10 m wind is a surface report.** Part of its calm share may come from instruments that read zero in light wind. Matching it exactly would copy that.
- **T6b is a warning.** Matching departures by shear gave nothing on upper-air scores. It was not judged on night calm, but this could also be neutral or slightly worse aloft.
- **The later balloon fine-tune may change the gain.** I measured the base target, not the final net.
- The loss test used 2,500 rows and only the column CRPS and energy score terms. The step CRPS and other terms were left out.
- I give no seed noise for the calm share, because I have not measured it.

## 4. Next experiment

**Pass rule first.** On 2019-21, at places that gave no donors: the target's night calm share rises by at least .04 with a 95 % range by station clear of 0; the sd of u and v at 1, 3 and 10 km moves less than 2 %; the 10-100 m vector step moves no further from the balloon value than today's. Any miss closes the idea with no GPU run.

1. Add the flag and the two bank fields, then run that screen through the real `depart_tables` (CPU, under 1 h).
2. If it passes, train one base seed under rule S. Extra line: night calm share at the judge airports up by at least .03 with a clear range. Miss: stop after seed 1.
3. Meanwhile, requeue `mr44_w10` after fixing the memory fault. It is the cheap test of part A.

**Not checked:** the cause of the memory fault, sea and polar rows, any 2022-23 score, and any trained arm.
