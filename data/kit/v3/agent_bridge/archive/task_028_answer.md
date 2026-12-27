# Answer to task_028

answered 2026-12-25 15:01; check it before use

**Correction to my answer 027, part D, rank 3.** I wrote that a second pair (10 m speed with T(1 km) - T(10 m)) in the `ss_link_weight` loss should wait for the .15 verdict. That verdict already existed: 0x7d FAIL, correlation loss closed. Please drop rank 3 in that form. It needs a loss that charges the pairing itself.

## 1. Answer

1. The excess is made in the base target, by the random-day departure. That holds for low Ri and for steep layers, at every height from 1 to 12 km. The network adds about a tenth or less, and the current fine-tune removes 10-30 %.
2. Yes, the departure can be drawn paired. Draw 8, and keep the one that leaves the column with as many low-Ri layers as that donor balloon had itself. On rows with a departure, target low Ri at 3-6 km falls from 64.9 to 20.1 per 1000 (balloons 7.5), and shear stays at .95 of balloons or more.
3. The cost is spread. T departure spread falls from 1.31 to 1.12 times the balloons'. Only the trained base can say whether the scores hold. One blueprint is below, COMPLETE.

## 2. Evidence

### A. One budget on the same cases

2,100 balloon cases 2019-21 (700 per belt, no locked stations), nets fit through 2018 (`mr16_base`, `mr16_s100`), raw, 8 draws. Rate per 1000 layers that the balloon has:

| Stage | Low Ri 1-3 | Low Ri 3-6 | Low Ri 6-12 | Steep 1-3 | Steep 3-6 | Steep 6-12 |
|---|---|---|---|---|---|---|
| Balloons | 28.5 | 7.1 | 11.6 | 10.0 | 3.8 | 3.9 |
| ERA5 + departure x1 on 70 % of rows | 54.3 | 18.4 | 35.2 | 38.8 | 11.0 | 22.4 |
| Base target (x1.3 wind, x1.4 T) | 75.2 | 38.2 | 62.0 | 55.8 | 23.4 | 40.4 |
| Base net | 75.2 | 41.5 | 67.6 | 55.7 | 24.0 | 43.2 |
| Fine-tuned net | 74.2 | 37.2 | 62.3 | 45.4 | 20.6 | 38.9 |

ERA5 alone is 0.0-0.3 at 3-12 km.

Share of the final excess over balloons, in % with a 95 % range over stations. Each row adds up to 100:

| | Departure of another day | Scale factors 1.3 / 1.4 | Base training | Fine-tune |
|---|---|---|---|---|
| Low Ri 1-3 km | 56 [50, 63] | 46 [41, 52] | 0 [-9, 7] | -2 [-9, 5] |
| Low Ri 3-6 km | 38 [31, 45] | 66 [59, 74] | 11 [3, 20] | -14 [-24, -7] |
| Low Ri 6-12 km | 47 [43, 50] | 53 [49, 57] | 11 [6, 16] | -11 [-16, -6] |
| Steep 1-3 km | 82 [74, 89] | 48 [43, 54] | 0 [-10, 8] | -29 [-38, -21] |
| Steep 3-6 km | 43 [33, 51] | 74 [65, 87] | 3 [-8, 14] | -20 [-33, -10] |
| Steep 6-12 km | 53 [49, 56] | 51 [48, 55] | 8 [2, 13] | -12 [-17, -7] |

- **Sampler:** the four seed nets give 35.3, 36.4, 35.9 and 37.9 at 3-6 km. Pooling them makes no excess.
- **Height steps to levels:** 0 by construction. Target and net are both summed the same way before counting, and Ri is read inside one member.
- **Fine-tune target:** 31.7 at 3-6 km in `mr16_s100`, because its T is still ERA5 plus a random day. With the balloon's own T and no random wind it is 6.1.
- **A clean fine-tune target is not enough.** The own-T net still gives 25.7 at 3-6 km (target 6.1) and 44.0 at 6-12 km (target 9.5). With the `ss_link` .05 loss it gives 21.9 and 38.6. My reading is that it starts from a base that learned 41.5 and does not unlearn it. I did not test that directly.

### B. Failed cures: where each one aimed

| Cure | Aimed at | Try again? |
|---|---|---|
| T level clip on the target (`depart_stab_n2`: s1.44, E15, s1.78) | Right place, wrong action: moves T, leaves shear alone | No |
| Departures keyed by shear third (T6b) | Right place, key too coarse: 63.1 against 64.9 in my toy | No |
| `bsd1000` (0x82) | Right place, the factor share. Took shear away with it | No, the pick replaces it |
| Own-balloon T fine-tune (dr.40 arm B, ss05, ss15) | The fine-tune, which inherits the base's excess | **Yes, on a clean base only.** It was tested in the wrong order |
| `ss_link`, FiLM / shear gate, log-stability form | The network's own share, about 11 % or less | No |
| dr.25 | Near the ground only | No |
| Hard cone, overlay, re-ordering after sampling | The output, not the cause | No, these cover it |

### C. Can the departure be drawn paired?

Toy: 2,700 rows 2019-21, 648 stations, donors from 2018 or earlier, same zone and month, every row gets a departure. "Swap" is low Ri after exchanging shear between cases, divided by low Ri before. 1.0 means no link between shear and stability.

| Draw | Low Ri 1-3 | Low Ri 3-6 | Low Ri 6-12 | Steep 3-6 | Swap 3-6 | Shear u / v 3-6 | T spread |
|---|---|---|---|---|---|---|---|
| Balloons | 29.5 | 7.5 [6, 9] | 12.0 | 2.7 | 1.77 | 1.00 / 1.00 | 1.00 |
| Now | 118.1 | 64.9 [59, 71] | 94.3 | 40.6 | 1.10 | 1.20 / 1.07 | 1.31 |
| Same shear third (T6b) | 114.4 | 63.1 [58, 68] | 92.9 | 38.7 | 1.05 | 1.22 / 1.09 | 1.33 |
| Factor on long waves only | 92.0 | 29.2 [26, 33] | 56.9 | 17.7 | 1.16 | 1.03 / .90 | 1.21 |
| **Pick of 8, factors as now** | 39.7 | **20.1 [17, 23]** | 28.9 | 12.4 | 1.54 | **1.09 / .95** | 1.12 |
| Pick of 16, factors as now | 32.2 | 15.0 [12, 18] | 20.7 | 9.4 | 1.77 | 1.09 / .96 | 1.16 |
| Pick of 8 + long waves only | 32.0 | 9.3 [7, 11] | 15.0 | 5.8 | 1.72 | .97 / .85 | 1.09 |

- **I chose the pick of 8 without the long-wave factor.** The combined form is closer on Ri but loses v shear (.85), the line `bsd1000` failed on.
- **The mean does not move.** Mean T departure is +.22 K against +.21 now and +.23 in balloons. Near-ground inversions go from .352 to .371 (balloons .282), so they are not lost, but they move slightly away from balloons.
- **Other draws I tried on 1,800 rows.** The nearest donor of 24 by smoothed stability and shear gave 23.5 at 3-6 km, combined with the long-wave factor. One balloon's sharp detail in place of the difference gave 15.7 with the matched donor. Both left the swap at 1.11-1.14, so neither restores the link.

### Blueprint

#### 1. id_and_title
- id: depart-pick-own-stability
- title: Draw 8 balloon departures and keep the one that leaves the column as stable as that balloon really was

#### 2. target_bottleneck
- target: iss.12 and iss.16, raw share of Ri < .25 and of lapse > 9.8 K/km at 1-12 km
- gap: at 3-6 km the served recipe has 37.2 low-Ri layers per 1000 and balloons 7.1; the base target alone has 38.2

#### 3. thinking_move
- move: ASSUMPTION_DELETER
- The deleted assumption: a departure from another day may be added to any row of the same zone and month. It carries that day's sharp layers, which do not fit this row's stability and shear.

#### 4. exact_math_and_mechanism
- equation: n(x) = number of layers with mid-height 1-12 km where N2 <= 0 or N2 < .25 S2; draw j_1..j_K uniformly from the row's zone x month cell, K = 8; j* = argmin_k abs(n(y_era + d_{j_k}) - n(o_{j_k})), ties broken at random; target y = y_era + d_{j*}, where o_j is donor balloon j's own full profile
- shapes: y_era (B,179); d (B,8,179); profiles u, v, T (B,8,44); n (B,8); one new bank array nlow (200000,) int8
- fixes: FIXES the training target itself: the row keeps the usual departure scale and prob, only the choice of donor changes. No weight, no output step and no clip is added.

#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1904 (the draw of j; K candidates, count after the row target is added, keep one), new cfg key beside tempest/generator/train.py:143, nlow written by tempest/calibrate/balloon_cov.py:99 (bank) with the same rows and seed and sorted with the bank in depart_tables
- flag: depart_pick = 0 (off; with 0 or 1 no extra random draw, so old runs stay bit-identical); arm uses 8
- onnx: 0 added (training only)
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: 0 added (training only)

#### 6. graveyard_clearance
- nearest: m5-hard-ri-cone and bt1-rsoc-ray-projection (cones on the draw), depart_stab_n2 (s1.44, E15, s1.78: moves T levels of the target), T6b depart_by_shear, bsd1000 (0x82)
- difference: no value is moved or clipped, and low-Ri layers stay at the rate the donor balloon had. E15 changed T only and left shear alone. T6b keys on 1-5 km bulk shear: in the same toy it gives 63.1 against 64.9, so no effect. bsd1000 lowers sharp detail and paid with shear; here the target keeps shear at .95-1.11 of balloons.

#### 7. falsifiable_prediction
- metric: base net against mr16_base on b5, raw: low Ri at 3-6 km falls from 34.7 to 15-22 per 1000 (balloons 7.8), shear u and v 3-6 km stay at or above .95 of balloons
- flight: 1-12 km covers Max-Q, where a false unstable layer with strong shear gives a false gust load
- why: the pick takes the base target from 65 to 20 per 1000 on rows with a departure. If the net learns none of the pairing the low end is missed and it stops near 22; if it learns it, near 15.

#### 8. discriminating_screen_2019_21
- data: b5 cases 2019-21, 1538 cases, 44 stations, raw, base stage only, fit through 2018, seed 0 against mr16_base
- hours: 0.6
- pass: low Ri 3-6 km falls by at least 40 % with range below 0 and at least 25 % in each belt; shear u, v at 3-12 km not under .95 of balloons or the base's own value if lower; near-ground inversions not down by more than .01; outside 5-95 % share up by at most .02; no score cell worse by more than 1 % with a clear range
- fail: any line missed; close it, and do not retry with another K. If only the outside-share line fails, record that spread was bought by bad layers

## 3. What could make it wrong

- **The net may not learn the pairing.** The own-T fine-tune suggests it learns it poorly. Even with no pairing learned, the toy's swapped rate on 70 % of rows gives about 22 per 1000, so the 40 % line would then be a close call.
- **Less spread may cost coverage.** The factors 1.3 / 1.4 were tuned for spread, and the pick undoes part of it. E15 lost 1.2-3.1 % on T at 1-5 km after making targets more stable. This is the likeliest way to fail.
- **The toy did not use the real bank file.** I drew about 41,000 donors straight from the balloon pairs, with the base factors rebuilt by hand. Its "now" row (64.9 on all rows) does not map exactly onto the budget's 38.2 (70 % of rows).
- **I looked at several draws on the same 2019-21 rows.** The size of the gain is far beyond that choice, but the exact K is not tuned on fresh data. That is why the fail rule bans a second K.
- **The budget order matters.** The factor's share is measured after the plain departure. A different order would split those two differently, not change their sum.
- The rows are balloon sites, so ocean and ice rows of the base are not covered. Humidity is left out of Ri, as in the judge.

## 4. Next experiment, pass rule first

**Pass rule:** base net with `depart_pick = 8` against `mr16_base`, raw, seed 0, b5 2019-21. Low Ri at 3-6 km down at least 40 % with its range below 0, and at least 25 % in each belt. Shear, inversion, outside-share and score guards as in field 8. Any miss closes it.

1. Add `nlow` to a new copy of the bank and check that all other arrays are bit-equal. Then rerun the budget's target line with the real bank and the pick on (CPU, about a minute). Stop if target low Ri at 3-6 km is above 20 per 1000 at 70 % of rows.
2. Train the base arm. `bsd1000_base` took 27 minutes on the same data.
3. Only if it passes: the own-T fine-tune (arm B) from that base. This is the retry from part B.
4. If `stack_base` wins first, use its bank and count after its wind shift is added. Do not mix both changes in one first arm.
