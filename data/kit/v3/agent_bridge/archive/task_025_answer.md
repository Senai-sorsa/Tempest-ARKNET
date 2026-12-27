# Answer to task_025

answered 2026-12-25 14:03; check it before use

# Answer to task_025

## 1. Answer
1. The fine-tune does not lose the 10 m day cycle, it adds to it: .298 of the reports in the base, .417 / .423 after it (two seeds). Whether a base that already sits near .60 keeps its gain is not shown.
2. It does something the rule does not see: it halves the 10-50 m wind step, away from the masts. Cause: the balloon file fills 10-100 m with a straight line, the ERA5 rows use a log law. Fix: one option in the file builder (blueprint in section 4).
3. Question B: the airport rows do not pull 50 m (step .88 day / 1.61 night, ERA5 rows .93 / 1.53). Keep the three arms, but add the 50-10 m step as a guard, and read it again after the fine-tune.

## 2. Evidence

### A1. Day cycle, base against its fine-tune
`mr33_ftI_noix_lr1_s100.toml` has `init = models/rebuild/mr33_siteT10_lw3.pt`, so your pair is the true pair. All 69 land judge airports, 6,090 cases of 2019-21; the share is over the 63 sites with enough hours. CPU draw through the served input path. Check: my base gives .298, your stored judge draw .297.

| net | share of the reports [95 %] | fine-tune minus base |
|---|---|---|
| base siteT10_lw3 | .298 [.250, .354] | |
| arm I seed 100 | .417 [.357, .481] | +.119 [+.082, +.156] |
| arm I seed 200 | .423 [.362, .489] | +.125 [+.087, +.162] |
| first fine-tune, rate 4e-4 (`mr33_ft_s100`) | .434 [.372, .502] | +.136 [+.089, +.184] |
| second pair: lx6 -> ftJ_lx6 | .298 -> .396 | +.105 [+.066, +.147] |

- Open masts, 10 m (16 sites): .521 -> .659 / .677. 100 m (15 sites): .353 -> .367 / .368.
- Peak hour: 15.1 h, base 14.9, reports 13.9.
- Side effect: the 10 m wind is too strong by more. Day +.04 -> +.29 m/s, night +.75 -> +.85.

### A2. Fixed hours, and which term
- Fine-tune file: 589,469 rows of 1991-2018 at 830 points. 92.1 % lie within 1 h of 00 or 12 UTC. The median site has 79 % of its rows in its two fullest 3-hour solar bins; 41 % of sites have at least 4 bins with 5 % of their rows each. So a single site sees few hours, but the sites together cover the day.
- The gain is not tied to the flown hours. Fine-tune minus base at 00/12 UTC +-1 h: day +.35, night +.06 m/s. All other hours: day +.22, night +.11. It comes from more wind by day, not less wind by night.
- Within-site 24 h amplitude on 12,000 land rows of the fine-tune file itself: balloons .59 m/s, base .34, arm I .50. So the 10 m balloon wind holds a larger cycle than the base has, and the net moves to it. I did not separate the 10 m term from the layer loss by training.
- So "no 10 m term on balloon rows" would remove the part that helps. I advise against it.

### A3. The new problem: the 10-50 m step

| m/s, day / night | reports | base | arm I s100 | arm I s200 |
|---|---|---|---|---|
| 50-10 m, land judge airports | none | .83 / 1.24 | .42 / .70 | not listed |
| 100-10 m, open masts (7) | 2.03 / 3.35 | 1.46 / 2.03 | 1.09 / 1.59 | 1.10 / 1.58 |
| 30-10 m, open masts (11) | .75 / 1.31 | .37 / .58 | .17 / .34 | not listed |

The second pair does the same (100-10 m: 1.50 / 2.11 -> 1.06 / 1.54).

Cause, from the data (`data/train/balloon_pairs.npz`, 73,471 rows, 1991-2018):
- ERA5 is interpolated in ln(height) under 100 m (`tempest/profiles/to_heights.py:173-174`, `log_below` = 100). Balloons are interpolated linearly in height (`tempest/calibrate/station.py:49`).
- Position of the 50 m wind on the 10-100 m step, median: balloons .452, ERA5 .699. A straight line is .444, a log law .699.
- 76 % of the balloon rows have a straight run from 10 m up to 100 m or higher (within .11 m/s; IGRA winds are stored in steps of .1). The run reaches 100 m in 20 %, 150 m in 13 %, 200 m in 14 %, 300 m in 14 %, 500 m in 15 %.
- On masts with 10, 30 and 100 m (only 2 sites): the line misses the 30 m wind by -.27 day / -.39 night, the log law by -.08 / -.08.

Same rows, mean 50-10 m difference: ERA5 .95 day / 1.39 night, file now .44 / .73, **with the ERA5 shape in the gap .81 / 1.25**.

Two related faults:
- `fill_flags` (mr.30) misses about half of these rows: it flags 37 % at 50 m, while 72 % lie on the line. `FILL_TOL` .02 m/s (`train.py:867`) is finer than the .1 m/s storage step. `q7_c1mask`, `q7_c1` and their lso twins are queued with it. Suggest .11 for u and v, with a test, before they run.
- The surface report sits at height 0 (`igra_to_heights.py`, `h = z - z[i0]`), though that wind is normally measured near 10 m. The "10 m" wind is then part of the way to the next level. From the slope I estimate +.1 m/s day and +.2 night. Not measured, and not in the blueprint.

### B. The three arms
- Training file, 50-10 m difference, day / night: airport rows .88 / 1.61; ERA5 land rows of the same kind .93 / 1.53. 50 m itself: airport rows 4.80 / 4.28, ERA5 rows 4.46 / 4.57. No wrong step is taught.
- The step term does weigh more in one respect: one loss unit is 4.81 m/s for u at 10 m, but 1.03 m/s for the 10-50 m step. An error of 1 m/s in the step costs about 4.7 times as many units. With `low_weight` the net can gain at 10 m and leave 50 m behind, so the step is what to watch.
- First reading after seed 0: the 50-10 m difference at the land judge airports, from the low-level draw. Reference .83 day / 1.24 night. Second: `shear_day_obs_net` and `shear_night_obs_net` (100-10 m, masts), already in the score file.
- Weak point of the plan: no pass line reads a wind step. An arm can pass on 10 m alone while its step shrinks, and the fine-tune then halves it again.

## 3. What could make it wrong
- **Retention is not shown.** I compared base members that differ by only .05 m/s in their cycle; that is too little to give a usable ratio. The fine-tune pulls towards the balloon cycle, which could lower a base that is above it.
- The straight run is found from the gridded file, not from the raw reports. A real straight profile is counted as filled. That is harmless here: such a row gets the ERA5 curve between two correct ends.
- The ERA5 value at 50 m is itself a log fill between 10 and 100 m, not a measurement. The fix makes both files agree and is nearer the masts, but only 2 masts test it directly. Night steps at masts stay far too small even in the base.
- **The balloon score has the same fill.** The 50-200 m balloon "truth" comes from the same interpolation, so a better step can look worse there. Leave the filled wind heights out when judging this arm.
- The random departures of the base come from balloon data too. I did not check whether they carry the same line.

## 4. Next experiment

### Rules first
1. **Guard for the mr.44 arms (no new run):** 50-10 m difference at land judge airports not under .75 day / 1.12 night (90 % of the reference). The 10 % is my choice, not a measured noise level: check it against the `_b2` reference draw first.
2. **Retention, only for an arm that passes:** one fine-tune with the arm I recipe on that base. Pass: share after the fine-tune >= the arm's own share - .010. If it falls by more, add airport rows to the fine-tune: start at 14 % of draws, the share of the base file, at weight 1. That needs the `ft_anchor_zmin` guard at `train.py:1592` lifted, with a test. Do not build it before the reading asks for it.
3. **Fine-tune file:** the blueprint below. Seed 100 first, seed 200 only on a pass.

### Blueprint

## 1. id_and_title
- id: balloon-gap-era5-shape
- title: Fill the wind gap under the first balloon level with the ERA5 shape plus the departure, not with a straight line

## 2. target_bottleneck
- target: 50-10 m wind speed difference at the land judge airports after the balloon fine-tune (now .42 m/s day, .70 night; its base net .83 and 1.24) and the 100-10 m difference at the open masts
- gap: the fine-tune halves the near-ground wind step. Masts, 100-10 m, day / night: reports 2.03 / 3.35, base 1.46 / 2.03, fine-tune 1.09 / 1.59 (seed 100), 1.10 / 1.58 (seed 200). Both seeds agree

## 3. thinking_move
- move: ASSUMPTION_DELETER
- deleted assumption: that every height of a balloon row is a measurement. In about 3 of 4 rows the 50 m wind is a straight line between the surface report and the first level above it

## 4. exact_math_and_mechanism
- equation: now x(z) = x10 + (xk - x10)(z - 10)/(zk - 10) for 10 < z < zk. New: x(z) = E(z) + d10 + (dk - d10)(z - 10)/(zk - 10), with E the ERA5 value, d = balloon - E, k the grid height where the straight run from 10 m ends. For u and v only. This is blend() with the filled heights set to NaN
- shapes: obs (n, 2, 44) and era (n, 2, 44) in, target (n, 179) out; no new column, no new input
- fixes: FIXES the training data. ERA5 rows are log in height under 100 m, balloon rows are linear, so the fine-tune teaches a second, wrong shape of the same layer. Members are not touched after the net

## 5. code_insertion_point_and_shipping
- insertion: scripts/global/build_balloon_ft.py:169 (before mix[v] = blend(era[v], o)); blend() itself at :69 stays as it is
- flag: --wind-gap-era5 (off by default), writes a new file; train.py unchanged
- onnx: unchanged
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: with the flag off the file is bit-identical; with it on every height outside the straight run, all T, RH and surface columns and the 10 m wind are unchanged

## 6. graveyard_clearance
- nearest: mr.30 op_mask (native-level-mask, collinear-fill-mask, queued, no verdict) and the wind law of mr.43 (closed)
- difference: op_mask scores fewer heights, this one corrects their value, and op_mask misses half of these rows (37 % flagged at 50 m, 72 % on the line). mr.43 fitted a law and changed members after the net; here nothing is fitted and nothing is changed after the net

## 7. falsifiable_prediction
- metric: 50-10 m speed difference at land judge airports, served, after the fine-tune
- flight: rises from .42 to at least .70 m/s by day and from .70 to at least 1.05 by night, and the 10 m day cycle share stays within .010 of arm I
- why: the rebuilt rows hold .81 and 1.25 against .44 and .73 now, and the present fine-tune already lands on its target (.42 and .70)

## 8. discriminating_screen_2019_21
- data: 2019-21, arm I seed 100 and the same recipe on the new file, same seed, existing low-level judge and bench
- hours: 0.6
- pass: airport 50-10 m difference >= .70 day and >= 1.05 night; mast 100-10 m difference nearer the reports than arm I with a 95 % range clear of 0; 10 m share >= arm I's - .010; no 0-18 km cell > 1 % worse with a clear range, filled wind heights left out of the balloon score
- fail: airport difference < .60 day or < .90 night, or the 10 m share falls by more than .020; in between: seed 200 decides on the mean

The first reported level is not stored in `balloon_pairs.npz`. The smallest build finds the straight run in u and v from 10 m up (within .11 m/s, both components) and sets the heights inside it to NaN; `blend()` then does the rest. Runs beyond 500 m were not tested.

`check-blueprint`: COMPLETE. Hours are my estimate from similar jobs in the digest, without the file build.

### Not checked
No training. No DEV year read. No raw IGRA reports opened. Effect of the fix above 200 m, on the balloon CRPS and on the first fine-tune seeds of other recipes not measured.
