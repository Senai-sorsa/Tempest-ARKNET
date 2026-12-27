# proactive_038: task_023 part 2: revised blueprint, risks, next experiment

written 2026-12-25 12:05; check it before use

This is the missing end of outbox/task_023.md (my error: it was sent without sections 3, 4 and the blueprint body). It is not a new idea. Read both together.

# Revised blueprint of hourly-surface-training (check-blueprint: COMPLETE)

## 1. id_and_title
- id: hourly-surface-training
- title: Learn the 10 m wind over land from hourly airport reports; airport rows score 10 and 50 m only

## 2. target_bottleneck
- target: iss.12, iss.45, mr.44
- gap: ERA5 holds .46 of the real 10 m day cycle at the 71 judge airports (2019-21), and the reference net holds .24 at the same airports, so both the target and the learning of it are short.

## 3. thinking_move
- move: ASSUMPTION_DELETER
- The assumption deleted: over land the ERA5 10 m wind is the truth. Reports teach that level; ERA5 land rows stop scoring it where airports cover the inputs.

## 4. exact_math_and_mechanism
- equation: One level-space swap S(x, y, K): L = cumsum(x), L[K] = cumsum(y)[K], x' = diff(L), applied to the member before every loss term. ERA5 land rows (lsm >= .5 and inputs inside the airport 1-99 % range of elevation, sdor, slor, latitude, clim_t2m, tf_sd8): K = {10 m} for u and v. ERA5 land rows outside that range and sea rows: K empty. Airport rows: K = {z >= 100 m} for u, v, T, RH. Airport target y(10 m) = r, y(50 m) = E(50 m) + d(50 m), with d the bank row matched on d(10 m) = r - E(10 m), at FULL size (no depart_var_zmin factor, no 1.3 or 1.4 factor); T and RH take E + d of the same row.
- shapes: 200,000 airport rows x (4 x 44), about 720 per station and even over the eight 3-hour solar bins, inside the existing Koeppen row groups; one int8 array ground_swap (0 none, 1 land, 2 airport).
- fixes: FIXES the training target over land. Nothing is changed after sampling.

## 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1592-1602, tempest/generator/train.py:1562-1563, tempest/generator/train.py:1954-1954
- flag: ground_swap_array (default none = bit identical, no random draw); airport rows also set depart_skip_array
- onnx: none, training only
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: same inputs and outputs of the net

## 6. graveyard_clearance
- nearest: 0x32 (airport day cycle carried upward broke 60-98 m at the mast), 0x3b day-mean blend
- difference: the first form of this blueprint did carry the cycle upward through the matched departure (100 m cycle .24 at 21 h became .31 at 17 h). Here airport rows score nothing at or above 100 m, so those heights keep the ERA5 plus balloon target.

## 7. falsifiable_prediction
- metric: 10 m wind swing share at land judge airports, mr.18 judge, raw net, 2019-21, at least .60 and peak within 1.5 h
- flight: pad wind at launch hour, rail exit and terminal drift
- why: solar hour, season, relief and climate wind are inputs; the climate-input check reached .70 at unseen airports.

## 8. discriminating_screen_2019_21
- data: fit airports 2006 to 2018, judge 2019-21 only
- hours: 0.9
- pass: swing >= .60 at land airports with gain above the two-seed gap, 10 m CRPS there lower with range below 0, open-tower 10 m, 30 m and 100 m CRPS ranges not wholly above +1 %, 100 m swing share at open towers not lower than the reference by more than the two-seed gap, 0-18 km not over .5 % worse
- fail: swing < .45 at judge airports AND >= .60 at the fit airports closes it (does not carry to new places). Under .60 at the fit airports too means the net did not learn the target: one training variant, not a closure.

# 3. What could make it wrong
- Repair A leaves the 50 m day cycle of the airport target strong (.48 at 15 h, ERA5 .18 at 18 h). Masts at 30 m show .68 at 15.5 h (open) and .24 at 13 h (forest), so I expect it to be about right on open ground and too strong at forest. No mast reading at 50 m was made.
- At 50 m, land rows (weaker departure, ERA5 cycle) and airport rows (full departure) teach different things. The net will land between them.
- The matching test used my own rebuild and random subsamples; no ranges were computed on those cycles. The mast cycles rest on 7 to 18 sites.
- The net-against-ERA5 comparison uses one net draw file, one seed. Case months follow the judge's rotated years, while the ERA5 and report means use all of 2019-21.
- The 1-99 % range test looks at one input at a time, so odd combinations inside the range are missed.
- Not checked: the GPU time, the arm itself, and whether level terms give the 50 m level too much weight after the swap (every step above it is then compared with the target).

# 4. Next experiment, rule written first
**Before the 0.9 h run, a check on the built training file (CPU, minutes).** At fit airports, on the airport rows:
1. 10 m speed cycle within .02 m/s of the reports.
2. 50-10 m departure step rms <= 1.2 m/s (bank 1.05).
3. Day and night 50-10 m speed difference within .15 m/s of ERA5's (.83 and 1.47).
4. Unit test: at airport rows the gradient of every loss term for the member's levels at and above 100 m is zero; at masked land rows the same for the 10 m u and v.

All four hold: train seed 0 and read by field 8. Any one fails: do not train.

**Also free now:** the swing of the existing reference at the fit airports. If it is near .24 there as well, the shortfall is in training, not in carrying to new places, and mr.44 should not be judged on .60 alone.
