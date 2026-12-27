# proactive_041: task_024 part 2: blueprint ten-metre-base-weight, night calm, risks, next experiment

written 2026-12-25 13:14; check it before use

**This is the second half of `task_024.md`.** That file was sent cut off at "Q3. Blueprint" by my mistake. Read it first: it holds the answer, Q1 and Q2. This file holds Q3, Q4, the risks and the next experiment.

# Q3. Blueprint
`check-blueprint`: COMPLETE. No new code: one config, copied from `configs/rebuild/mr33_siteT10_lw3.toml` with two existing keys.

## 1. id_and_title
id: ten-metre-base-weight
title: Give the four 10 m columns about ten times their present weight in the base training stage, so the net learns the wind day cycle it is shown

## 2. target_bottleneck
target: measured slice: day cycle of 10 m wind speed over land (task_024, blocks mr.44 and mr.45)
gap: On its own training rows the net holds .72 [.66, .79] of the ERA5 speed cycle; the target it is trained on holds .93 [.92, .94]. At the 71 judge airports it holds .43 (seed b2 .45). Largest two-seed gap in the swing at airports is .010 (proactive_040).

## 3. thinking_move
move: CONFOUNDED_RESCUER

## 4. exact_math_and_mechanism
equation: L = L_now + (low_weight - 1) * afCRPS(s[..., C], y[..., C]), C = {u, v, T, RH at 10 m}. afCRPS is a mean over columns, so the boost per column in the level-CRPS term is 1 + (low_weight - 1) * 179 / 4. low_weight 1.2 gives 9.95.
shapes: s (rows, m=4, 179), y (rows, 179), C has 4 columns. No new weight, input or output.
fixes: FIXES. 10 m is 1 of 44 heights per variable, and its sd (4.93 / 4.12 m/s) is set by sea rows, against 2.84 / 2.64 m/s on land. Its small day cycle is therefore a tiny part of the loss and is learned last. The weight changes what the raw net learns; nothing is added after sampling.

## 5. code_insertion_point_and_shipping
insertion: tempest/generator/train.py:1430-1431 (existing term, columns chosen at 1405-1406). No code change, one new config copied from mr33_siteT10_lw3.toml.
flag: low_weight = 1.2 and low_top_m = 10.0 (existing keys; low_weight 1.0 is off, tests/test_flags_off.py:96-100)
onnx: no change to the graph
bundle_mb: 0 added (training only)
latency_ms: 0 added (training only)
parity: not affected, same graph and same noise input

## 6. graveyard_clearance
nearest: ideas low-weight (closed, confounded) and rescue-low-weight (mr.39, open, untrained)
difference: Those weight all heights up to 1 km in the balloon fine-tune and are judged on 0-1 km CRPS. This acts in the base stage, where the ERA5 rows hold the day cycle, on 10 m only, and is judged on the day cycle. In the CPU fit the 1 km form gained about half as much (u +.08, v +.09, against +.14, +.18).

## 7. falsifiable_prediction
metric: Share of the ERA5 10 m day cycle at the 71 judge airports in 2019-21: speed from .43 to about .55, u from .54 to about .66, v from .58 to about .72. Training rows: speed from .72 to about .83.
flight: Day launches get slightly more and night launches slightly less 10 m wind on average. Above 1 km nothing should change.
why: The CPU fit moved u .59 to .73 and v .53 to .71 with the same inputs; a fit of 10 m wind alone reached .84 and .87, so the inputs are not the limit.

## 8. discriminating_screen_2019_21
data: One base training on the seed of mr33_siteT10_lw3 (rows through 2018), then the low-level draw and the bench draw on 2019-21, paired with mr33_siteT10_lw3.
hours: 0.7 (the paired base took 29 min to train and 3 min for the bench draw; the rest is the low-level draw and scoring)
pass: Speed share at the judge airports up by at least .06, paired station bootstrap 95 % range clear of 0; airport 10 m wind CRPS against reports not worse by more than .5 % (2 seed sd); no other cell more than 1 % worse with a clear range. Then two more seeds decide on the mean (D-01).
fail: Speed share up by less than .03: closed after seed 0, the loss weight is not the cause in the real net. Between .03 and .06, or a T 12-18 km cost above 1 %: no pass, no second dose without a new reason.

# Q4. Missing night calm (diagnosis only)
It is a different cause from the day cycle.

| night, share below 1.5 m/s | calm share | mean speed, m/s |
|---|---|---|
| training rows near airports, ERA5 | .336 | 2.46 |
| same rows with the random departure | .263 | 2.73 |
| net on those rows | .268 | 2.92 |
| judge pairs, reports | .334 | 2.51 |
| judge pairs, ERA5 | .294 | 2.56 |
| judge truth cases, reports | .38 | not read |
| judge truth cases, net | .228 | not read |

- The departure (normal, sd 1.05 m/s here, on 70 % of rows) widens the wind and removes calm. The net copies what it is taught (.268 against .263).
- No spike at zero is needed. Reports below 3 kt are written as 0, so exact zeros are a reporting limit. The share below 1.5 m/s is the fair measure.
- ERA5 itself is .04 short of the reports.
- The last step, .268 on training rows to .228 at the served cases, is not explained; the two sets of cases differ.

# What could make it wrong
- The CPU fits are much smaller than the net, use MSE, have no departure noise and one seed. They show the order of the effect, not its size. The real net already holds more than the equal-weight fit (u .78 against .59), so **it has less room, and the predicted gain may be too large.** Seed 0 settles this.
- The .61 to .43 step at served airports is unexplained. If it is place or elevation, the weight does not touch it.
- Not checked: `mr16_base.pt`, 14 of the 86 served columns, EMA, training length, the effect on the step and shear terms, and whether the balloon fine-tune keeps the gain.

# Next experiment, and what it means for mr.44
1. **Rule first:** field 8 above. Run one base, seed 0. It has the ERA5 target, so it can bring the net closer to ERA5 but not past ERA5's .46 of the reported cycle.
2. **mr.44:** its ceiling with airport reports is .70. To reach .60 the net must learn .86 of what it is taught; at the judge airports it now learns about half (.24 of .46). Even the x30 fit reached only .76-.78, which would give about .54. So I expect mr.44 to miss .60 without a weight, and possibly with one.
3. **Order:** seed 0 of this weight first (0.7 h), then mr.44 with the same two keys if it passes. Keep the .60 line as registered; do not lower it after the fact.
4. **Check in the mr.44 build:** airport rows score only 10 and 50 m. Unscored heights take the target value, so they add zero error while the mean still divides by all 179 columns. If mr.44 masks that way, airport rows weigh very little. With the two keys, 10 m gets its boost there too, 50 m does not.
