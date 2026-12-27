# Answer to task_011

answered 2026-12-25 02:05; check it before use

# Answer to task_011: why the fine-tune loses upper T spread and polar skill

## 1. Answer
The fine-tune memorises training days. In polar winter it is 10-16 % better than `mr16_s100` on its training rows and 7-10 % worse on new years; its spread fits the training error.
The key it leans on is the four daily indices (NAO, PNA, RMM1, RMM2), which only the fine-tune has. Departure size, a target shift and plain forgetting do not explain it.
Next arm: the better of E and F with those four inputs ignored. No code, one config key.

## 2. Evidence
All numbers are my own CPU samples: net 0, 8 members, fair CRPS of T at 12-18 km against `mr16_s100`, 95 % station ranges, negative = better. "Block" = the held-out 14-day blocks inside 1991-2018.

**The main test: same stations, three sets of days**

| belt | net | training rows | held-out blocks | new years 2019-21 |
| --- | --- | --- | --- | --- |
| Arctic winter | D | -15.5 [-18.8, -11.6] | -0.4 [-4.5, +3.8] | +7.0 [+3.3, +10.9] |
| Arctic winter | C | -14.1 | -1.2 | +7.0 |
| Arctic winter | start net | +1.3 | +3.0 | -1.8 |
| Antarctic winter | D | -11.7 | -2.3 [-8.6, +4.5] | +10.1 [+1.0, +18.8] |
| Antarctic winter | C | -9.8 | -4.3 | +6.8 |
| Antarctic winter | start net | +0.4 | +0.7 | +0.6 |
| 30-60 deg | D | -6.0 | +1.3 | +2.2 |
| tropics | D | -7.1 | -4.8 | -1.0 |

A second sample of D agrees (Arctic -15.7 / -3.6 / +4.8, Antarctic -11.1 / -3.8 / +9.7).

**Causes, one by one**

- **(a) Departure size: not the main cause.** Err/spread of D is 1.10 on training rows, 1.30 on blocks and 1.41 on new years (Arctic); 1.21 / 1.24 / 1.63 (Antarctic). The start net has 1.11 / 1.16 / 1.15 in the Arctic. So the spread is about right for the days it has seen. Giving D the spread of `mr16_s100` leaves the cold-tail miss (+8.1 %); giving it the case mean of `mr16_s100` removes it (-0.4 %, polar winter). The miss sits in the case mean.
- **(b) Few polar points: this makes it worse, but is not enough alone.** `balance_groups` draws a group, then a row. My count: Arctic winter has 21,521 rows at 75 points = 6.57 % of draws (4.19 % of rows), each row drawn about 50 times. Antarctic winter has 3,389 rows at 13 points = 2.25 % of draws (.66 % of rows), each drawn about 109 times. Tropics 34 times, 30-60 deg 25 times. The base run draws each row about 39 times and shows no gap, but it has many more places, so this comparison is not clean.
- **(c) A real shift of the target: not supported.** C (ERA5 T) and D (balloon T) fail alike. The start net's bias on the fine-tune's training rows is only -.22 K (Arctic) and -.04 K (Antarctic).
- **(d) Forgetting: not in the plain sense.** A net that forgets gets worse on its training rows too; this one gets better there. Fewer steps or a lower rate could still reduce the memorising; I did not test that, it needs training.
- **(e) What was missed: the daily indices act as a date key.** I gave D the indices of another row:

| belt | training rows | blocks | new years |
| --- | --- | --- | --- |
| Arctic winter | -15.7 -> +5.4 | -3.6 -> +11.1 | +4.8 -> +15.5 |
| Antarctic winter | -11.1 -> -1.1 | -3.8 -> +5.6 | +9.7 -> +12.0 |
| 30-60 deg | -6.3 -> +1.5 | +2.4 -> +6.9 | +1.6 -> +6.7 |
| tropics | -9.1 -> -3.1 | -5.4 -> -0.5 | -1.6 -> +2.5 |

  The swap moves D's case mean by 3.1 K in the Arctic. Swapping the slow state instead changes little.
  The indices also carry some real signal: a ridge fit of the start net's layer-mean error on them removes 3.0 / 3.6 / 9.0 % of the error variance in the Arctic (training / blocks / new), and nothing reliable in the other belts.
- **Main's reading.** The spread loss and the cold-tail miss are two effects. More departure spread (arm F) treats the first and not the second. The pattern is not only above the seam: polar winter T at 5-12 km is -3.8 on training rows and +2.8 [+.7, +4.8] on new years; u at 5-12 km -4.2 and +3.3.

**The forms compared**

| form | finding |
| --- | --- |
| base rows mixed into the batches | Plausible for more places, but costs code and a second data source. Base rows would need their own ERA5 T, the `siteT10` departures at the start net's setting, all loss terms, and the four indices at their mean. With those clean departures I expect no return of the weak tropical link, but that is not tested. Second choice |
| pull toward the start weights | Not run. The mix below stands on the straight line it pulls along, and that line has no point that repairs the poles |
| mix of start and fine-tune weights | Not covered by `weight-soup` (0tk, 0u5, 0ub, 0vu: seeds, other recipes, checkpoints of one run). I ran it with D. Polar winter, new years: share 0 -0.8, .3 +1.9 [-.3, +3.9], .5 +4.1 [+1.5, +6.4], 1 +6.2. No barrier, but no cure; Antarctic err/spread is 1.54 at .3 and 1.68 at .5 |
| tie only the case mean above 11 km to the start net | My upper bound, all 4 nets: T below q10 at 12-18 km +7.5 -> +0.6 [-1.2, +2.4] for D, +4.6 -> +1.1 for C. Polar winter CRPS stays +3.4 and err/spread only goes 1.47 -> 1.39. It cannot meet p18 at most 1.10 |
| indices set to 0 at sampling only | No cure (polar winter, new years: +14.3 against +6.2; halved: +9.0). It has to happen in training |
| **indices ignored in training** | Goes at the key itself. **Chosen** |

**Forecasts, written before E and F are scored.** E: fails T below q10 at 12-18 km, about 3 in 4, at +4 to +10 %. F: spread and p18 improve, the cold-tail miss stays, so it probably fails too.

## 3. What could make it wrong
- **Strongest reason:** place plus calendar day may be enough to recall a profile without the indices, above all at the 13 Antarctic points. There the swap hardly changed the new-year score (+9.7 -> +12.0).
- The swap gives D combinations it never saw, so it overstates how much D depends on the indices.
- Blocks lie 3 days from training days and can leak. The step from blocks to new years (about 7 points in the Arctic) may be drift between years, which this arm does not cure.
- The start net differs from the fine-tune in more than the indices: many more places, 8,000 steps, no terrain inputs. Its missing gap is support, not proof.
- The indices were confirmed for wind (GX-I17c, 0h4 and 0hf, u .3 to .4 %). Expect to lose about that. The 1 % veto covers it, but it is a real price. If the arm passes and the wind loss matters, dr.29 (random index swap) is the refinement.
- Net 0 and 8 members only, except the mean-tie row. One Arctic station (RSM00023078) carries 31 % of the change in the cold tail.
- **Cheapest check:** the same three-set read on E and F when they finish, about 1 min CPU each. If either shows an Arctic gap below 11 points with the indices still in, my cause is wrong or incomplete, and this arm should wait. I will run it.

## 4. Next experiment
Base it on the better of E and F. The pass rule is in field 8 and is s1.145 unchanged. If the gap closes but the rule still fails, base rows mixed in is the next form; if the gap does not close, this idea is closed.

## 1. id_and_title
id: ft-no-date-key
title: Balloon fine-tune without the four daily indices, so that it cannot recognise training days

## 2. target_bottleneck
target: polar winter T at 12-18 km after the fine-tune (s1.145, arms C and D: T below q10 at 12-18 km, and polar p18 err/spread)
gap: arm C +4.84 % and D +8.10 % on T below q10, p18 1.21 and 1.29 (task_011). Arctic winter crps T 12-18 km of D against mr16_s100:
  training rows -15.5 % [-18.8, -11.6], new years 2019-21 +7.0 % [+3.3, +10.9]: a gap of 22 points. Start net: +1.3 % and -1.8 %.

## 3. thinking_move
move: CONFOUNDED_RESCUER

## 4. exact_math_and_mechanism
equation: today p(x | s, d, q) with s = place, d = calendar day, q = (NAO, PNA, RMM1, RMM2) of that day. (s, d, q) names one training profile,
  so the CRPS minimum on the training rows is a narrow p around that one profile: spread fits the training error, the mean moves to it.
  New arm: q_norm = (q - cm) / 1e30 = 0 in training and in the sampler, so the net can learn p(x | s, d, slow state) only.
shapes: cond (B, 168) unchanged; columns ixnao, ixpna, ixrmm1, ixrmm2 are 0 after normalisation; output (B, M, D) unchanged
fixes: FIXES because the raw net is trained without the key that lets it recall single days, so its own mean and spread come from the climate of the place.
  No spread factor, no blend with the start net, no weighting of members, nothing after sampling.

## 5. code_insertion_point_and_shipping
insertion: no code. New config with one changed key; it acts at tempest/generator/train.py:922-923 and is kept for appended columns at tempest/generator/train.py:934-940
flag: ignore_inputs = ["lat", "lon", "ixnao", "ixpna", "ixrmm1", "ixrmm2"] (off value: ["lat", "lon"], as in the base config)
onnx: no change to the graph; the scale of four inputs is 1e30 in the stored normalisation; no torch at run time
bundle_mb: 0 added (training only)
latency_ms: 0 added (training only)
parity: the draw of each member is untouched, so member 0 stays the same for M=1 and M=100

## 6. graveyard_clearance
nearest: dr.29 index-year-swap (open), hide-driver-tilt (graveyard), weight-soup (closed 0tk, 0u5, 0ub, 0vu), GX-I17c (0h4, 0hf CONFIRMED)
difference: dr.29 replaces the indices at random in part of the batches and aims at v wind; this takes the date key out and aims at T aloft.
  GX-I17c confirmed the indices for wind with a recipe that spliced T aloft to the start net, so this harm to T could stay hidden there.

## 7. falsifiable_prediction
metric: Arctic winter crps T 12-18 km, training rows minus new years: gap from about 22 points to below 11; T below q10 at 12-18 km from +4.84 / +8.10 % to at most +1 %;
  polar p18 err/spread falls below arm C's 1.21. Wind crps loses about .3 to .5 % (the size GX-I17c gained), inside the 1 % veto.
flight: spread of density and Max-Q in polar winter grows toward the balloon value; apogee and drift at 30-60 deg hardly move
why: with the indices swapped between rows, D's Arctic gain on training rows turns from -15.7 to +5.4 %, so the recall leans on them

## 8. discriminating_screen_2019_21
data: fit 1991-2018, raw scores on 2019-21 against mr16_s100, same seed 100
hours: 0.4 (training only: arms C and D took about 22 min each; the bench comes on top and I did not time it)
pass: the s1.145 rule as written, all parts, nothing loosened (tropical T link at most -.30 below 30 deg and at most -.45 at 30-60 deg, matrix gap at most .15, polar p18 at most 1.10, no other cell more than 1 % worse)
fail: any part of that rule missed. The idea closes for good if the Arctic winter gap stays at 11 points or more (half of 22): then place and calendar day are enough to recall a profile and the indices are not the main key

Not checked: training with fewer steps or a lower rate, the pull toward the start weights, base rows mixed in, seeds other than 100, and the wind cost of the arm. No 2022-23 score was made and no repo file was changed.
