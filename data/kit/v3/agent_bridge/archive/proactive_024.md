# proactive_024: task_017 Q2-Q3: low Ri comes from the factor on random departures in the base target; smooth-factor base net

written 2026-12-25 06:17; check it before use

# task_017 Q2 and Q3: low Ri comes from the training target, mostly from the factor on random departures; a smooth-factor base net

**Answer in 3 lines**
1. Q2: no. Too-wide directions carry only about 4 / 12 / 14 % of the excess. The target of the base net already has it: low Ri at 3-6 km per 1000 is 30 / 53 / 40 in the target, 36 / 56 / 45 in the net, 5 / 7 / 8 in balloons (below 30, 30-60, above 60 deg).
2. ERA5 alone has about 0. The random departure makes it, and 48 / 63 / 71 % of the target's excess comes from the factor 1.3 / 1.4 on sharp vertical detail.
3. Q3: train the base net with the factor on long vertical waves only (existing lever, config only), then arm B on it. A clean fine-tune target alone does not clear it: a target with the balloons' own T has 4 / 7 / 7, arm B's net still 24 / 28 / 20.

Labels: MEASURED unless marked. 2019-21, bank and nets fitted through 2018 (except the e0 / e9 pair, see "could be wrong"). Ranges: 95 %, 14-day blocks. Low Ri as in `v3_layerstab_read.layers()`.

## Evidence

**A. Where it is made** (3000 grid rows per belt, 8 draws; balloons on their own rows). Low Ri per 1000 at 3-6 km:

| | below 30 | 30-60 | above 60 |
| --- | --- | --- | --- |
| ERA5 alone | .3 | 0 | 0 |
| ERA5 + bank, factor 1 | 18.0 | 23.9 | 17.1 |
| ERA5 + bank as trained | 30.2 [28.2, 32.1] | 53.4 [51.5, 55.6] | 39.7 [37.9, 41.4] |
| `mr16_base` | 35.6 [34.5, 36.9] | 55.9 [53.4, 58.0] | 44.9 [43.1, 46.3] |
| balloons | 4.8 [3.6, 6.1] | 6.7 [5.4, 8.3] | 7.8 [6.3, 9.5] |

The net adds only about 5 / 3 / 5. So Q2 part 3 (which loss term) concerns a small rest; I did not trace it.

**B. Variance swap** (`mr16_base`, eigenvectors of the height-difference covariance, not the reader's basis). As drawn 35.6 / 55.9 / 44.9. Directions above 2 set to the target's variance: 35.5 / 55.6 / 44.4. Above 1.2: 34.5 / 50.1 / 39.9. All directions: 41.0 / 55.6 / 43.7. The wrong fine shape of Q1 is not the cause.

**C. The factor on smooth detail only** (`depart_scale_smooth`: anomaly + (f - 1) x smoothed anomaly). Target only, no training:

| target | low Ri 3-6 km | bank sd against today |
| --- | --- | --- |
| today | 30.3 / 53.0 / 40.3 | 1 |
| 500 m, T 1.45, wind 1.38 | 22.7 / 34.7 / 26.0 | .93-1.01 |
| 1000 m, T 1.6, wind 1.5 | 20.2 / 28.0 / 20.9 | .94-1.085 |
| 1000 m, T only, factor 1.4 | 24.2 / 32.0 / 23.7 | not held |

About 40 / 54 / 60 % of the excess goes, with spread held. It is not made too smooth. Shear rms per 1000 s / sd of dT/dz in K per km at 3-6 km: balloons 6.41/1.77, 6.48/1.68, 5.95/1.62; today 7.21/1.91, 7.31/2.08, 6.52/2.17; new 6.21/1.79, 6.47/1.76, 5.69/1.91.

**D. A trained net follows** (existing pair, `e0_mini` against `e9_sm`: T smooth 500 m, same width, members and seed; balloon rows, 1500 per belt). Low Ri 3-6 km changes by -5.2 [-7.6, -2.5], -12.3 [-15.3, -8.5], -8.3 [-10.5, -6.0]; layers steeper than 9.8 K/km by -4.1, -11.5, -8.1. Shear rms stays within 1 %. Cost, READ in `data/kit/v3/e0/score_e9.log` (finished verdict): T CRPS 1-5 km +.8 %, two tails +1.0 and +1.2 %, `minT_5_18` +1.0 %: FAIL. In that pair the T factor was not raised to hold the spread.

**E. Does the fine-tune erase it?** (1200 balloon rows per belt, 8 members) Low Ri 3-6 km:

| | below 30 | 30-60 | above 60 |
| --- | --- | --- | --- |
| target of `mr16_s100`, before / after its bank | 3.8 / 25.5 | 4.9 / 42.9 | 1.9 / 27.5 |
| `mr16_base` -> `mr16_s100` | 34.4 -> 29.3 | 54.8 -> 45.1 | 40.7 -> 33.5 |
| own balloon T, no bank (corrected-height file; arm B's own file has the height fault of 0x6a and was not read) | 4.0 | 7.2 | 6.8 |
| `mr16_base` -> `dr40_ownTraw_nw_s100` (arm B) | 34.4 -> 24.3 | 54.8 -> 28.2 | 40.7 -> 20.0 |

So the present fine-tune brings its own excess and would largely undo a better base net. Its own bank at 1000 m, T 1.9 gives only 23.6 / 33.8 / 21.3. With a clean target the net still keeps 17-21 per 1000 more than that target. Two readings: carried over from the base net, or a limit of the net itself (32 noise numbers, no pairing). GUESS: mostly the first. The test below separates them.

## What could make it wrong
- The net may be the limit, not the base net. Then step 2 fails while step 1 passes.
- It narrows sharp detail; it does not restore the stability-shear pairing (0x6a). About 13-21 per 1000 above balloons remains in the target. It is no full cure.
- Shear: arm B is already at .943 of balloons for v at 3-6 km (limit .95). This change can lower it further. This is my strongest objection.
- `e9_sm` had a real T cost. Holding the spread should reduce it; not shown.
- Bank sd is up to 8.5 % larger in some bands. One bank, one seed of draws. Grid rows and balloon rows are different places; `mr16_base` reads alike on both.
- `e0_mini` / `e9_sm` were read on 2019-21 here, but I did not check whether their training data end in 2018. Take D as "a net follows", not as a score.
- Not checked: CRPS of any new net, RH, heights above 12 km, effect on the v-T tie of `mr33`, second bank.

## 1. id_and_title
id: base-smooth-departure-factor
title: Base net whose extra departure spread lies on long vertical waves only, u, v and T, spread held

## 2. target_bottleneck
target: iss.12 (too many steep layers above 1 km) and the low-Ri share at 3-6 km, row SH-2
gap: base net 36 / 56 / 45 per 1000 against 5 / 7 / 8 in balloons (ranges in table A); its target has 30 / 53 / 40

## 3. thinking_move
move: CONFOUNDED_RESCUER

## 4. exact_math_and_mechanism
equation: a' = a + (f - 1) G a, G = Gaussian over height with sigma 1000 m, rows normalised; f(T) = 1.6, f(u, v) = 1.5. Today a' = f a, which also multiplies sharp layers by f, so N2 falls and squared shear rises by f squared in the same thin layers
shapes: a (bank rows, 44 heights) per variable, G (44, 44); target (batch, 179) unchanged
fixes: FIXES because the target of the raw model loses layers that ERA5 plus an unscaled balloon departure does not have; nothing is done to finished samples

## 5. code_insertion_point_and_shipping
insertion: none in code; tempest/generator/train.py:671-676 already does it. New config with base = mr16_base.toml
flag: depart_scale_smooth = { u = 1000.0, v = 1000.0, T = 1000.0 }, off value {}; depart_var_scale = { u = 1.5, v = 1.5, T = 1.6 }
onnx: no change to the graph
bundle_mb: 0 added (training only)
latency_ms: 0 added (training only)
parity: sampling is untouched, so member 0 is the same for M=1 and M=100

## 6. graveyard_clearance
nearest: depart-smooth (closed: thin pass, nothing stacked), s1.42 (e9_sm and its ramps), dr.25, same-balloon-t-rh (dr.40)
difference: depart-smooth was a T-only change in the fine-tune, where the base net's sharp layers stay. s1.42 changed the base net but T only, let the spread drop, and was never judged on low Ri. The flaw repaired is the spread that was not held. dr.25 edits unstable layers after the fact; dr.40 changes only the fine-tune

## 7. falsifiable_prediction
metric: base net, 2019-21, low Ri at 3-6 km from 36 / 56 / 45 to about 25 / 31 / 26 per 1000. After arm B from 24 / 28 / 20 to about 17 / 17 / 13 if the rest is carried over, unchanged if the net is the limit
flight: fewer false sharp shear layers at 3-6 km, so slightly lower upper-tail angle-of-attack loads near Max-Q; no change of apogee or drift expected
why: the net copies its target within 3-5 per 1000 (table A) and followed a weaker version of the same change (D)

## 8. discriminating_screen_2019_21
data: fit through 2018, read raw on 2019-21, seed 0 as `mr16_base`; arm B at seed 100
hours: 0.9 (base net .47 h, as `mr16_base` took 1694 s; arm B .36 h, 1290 s; scoring extra). Step 2 runs only if step 1 passes
pass: Step 1, base net against `mr16_base`: low Ri at 3-6 km at least 20 / 33 / 33 % lower by belt, each range below 0; shear rms of u and v at 3-6 km at least .95 of balloons in each belt; no u, v, T CRPS cell over 1 % worse with a clear range; share outside the members not over .02 worse; near-ground inversion share not over .01 lower. Step 2, same arm B recipe with the new init against `dr40_ownTraw_nw_s100`: low Ri at 3-6 km at least 20 % lower overall, range below 0, no cell over 1 % worse, shear v ratio not under .93. Then a second seed
fail: Step 1 misses low Ri: closed. Step 1 misses only shear or T CRPS: closed, no other sigma. Step 1 passes and step 2 changes low Ri by under 10 %: the net is the limit, so close every target-side cure for low Ri and leave the question to noise and pairing

## Cheapest order
Main's toy check (2 minutes, no GPU): `depart_tables` with the two settings, then `layers()` on 3000 rows of 2019-21 per belt; expect table C within its ranges. If it does not repeat, do not train. Queue it only if low Ri still blocks SH-2 after `ss_link_weight` .15. That loss acts on pairing and this one on spread, so do not run them stacked first.

Reader: helpers from the script in my Q1 answer (`layers()` on cumulated height differences, block bootstrap), target rows drawn as in `train.py:1758-1774`. I can send the full text on request.
