# Review of the lagged flow shift (dr.33) and the station climatology blend (dr.34)

2026-12-22. Own code, CPU only, DEV = 2022-23, 1056 cases, 44 stations. No gate, no training. Fits use <= 2021 only.
Numbers are changes of fair CRPS in %, with 95 % station-block intervals, mean of draws a, b, c unless stated. Measured unless marked.

## Verdicts

1. **dr.33 on CRPS: survives.** No leak found. The gain is new information, not a repair of a weak mean.
2. **dr.33 on the full post stack: the 20-pattern version stays a FAIL.** The hot-tail loss is seen again. It depends on how the tail cell sets its thresholds, but it cannot be dismissed.
3. **80 patterns are the best extension, but they missed the bar set before the run.** Better in all 9 cells; in the two bar cells the interval reaches above 0.
4. **dr.34: survives, with two corrections.** The weight refit on 2019-21 is 0.5, not 0.3. The blend must come BEFORE the lapse cap. Too steep layers below 500 m still get more frequent.

## Which results are blind to DEV

| Variant | Chosen on | Blind to DEV? |
|---|---|---|
| 20 patterns, own strengths | 2019-21 | choice yes; the claim had been seen on DEV before |
| 80 patterns | ERA5 2019-21, rule first | yes at the first look (extend.log). The later run on the full stack is a second look |
| guard (T strength limited by the tails) | strengths from 2019-21 | **no**: designed after the DEV tail loss was known |
| T12 (T shift only above 12 km) | nothing, taken as an example | **no**, same reason |
| tail checks with other thresholds, perfect-world test | - | **no**, same reason |
| dr.34, weight 0.5, fade 1-3 km | 2019-21, rule first | yes for the choice; the idea itself had been seen on DEV |
| dr.34, weight 0.3, fade 1-2 km | - | **no** (its own report says so) |

## dr.33: attempts to refute it (audit.log)

- Window: corrupting days t-4 to t+3 changes nothing; corrupting t-5 does. The newest ERA5 hour used is at least 97 h before the balloon (median 115 h).
- Own rebuild of the scores agrees with the cached ones (R2 1.0000). Stations match distinct points, at most 17 km away.
- Pattern fit, scaling and map fit use <= 2018, penalty and strengths 2019-21 (code read, and rebuilt that way).
- Own result: u 5-12 -1.27 [-2.27,-0.25], u 12-18 -1.87 [-2.75,-1.00], T 12-18 -1.81 [-3.20,-0.39], v 12-18 -0.72 [-1.24,-0.17], v 5-12 -0.09 (no gain). Month blocks agree.
- Null: scores of the same calendar day in 31 other years. None is as good as the true ones, except in v 5-12 (10 %).
- Weak mean at these stations? A map with slow drivers and season only gives -0.03 in u 5-12 and u 12-18, and -0.65 in T 12-18. So it does not explain u; it could explain up to about a third of T 12-18.
- Slope of (balloon - mean) on the shift: 0.86 [0.51,1.21] in u 5-12, 0.89 in u 12-18, 0.96 in T 12-18, only 0.45-0.59 in T 1-12 km.
- Redundancy: all index inputs of the net together (ENSO, QBO, vf50, AO/AAO, NAO, PNA, RMM, with season, linear) explain 27 % of the scores. Largest alone: RMM 8 %, AO/AAO 7 %, NAO/PNA 6 %, ENSO 6 %.
  The part outside the indices keeps most of the gain (u 5-12 -1.11, u 12-18 -1.37, T 12-18 -1.39, all CI < 0). The part inside gives nothing sure. So it adds to the daily indices (AO/AAO, NAO, PNA, RMM), it does not repeat them. A non-linear overlap was not tested.
- Speed tail above q90: 5-12 km -0.00 [-1.46,+1.27], 12-18 km -0.86 [-2.48,+0.80]: no harm, no sure gain. Cover of the 90 % range goes up by 0.000-0.006. T 12-18 is 0.838 before and 0.844 after, below 0.86 both times.

## Extension (extend.log, more_patterns.log)

- Error on ERA5 2019-21, mean of the four rule cells: 10 patterns -3.3 %, 20 -5.3, 40 -6.8, **80 -7.8**, 120 -7.9, 160 -7.7, 200 -7.6. So it is flat from about 80 (120-200 run later, no DEV look).
- Supervised patterns (reduced rank) help at equal number (20: -6.2; 40: -7.5) but do not beat 80 plain ones. T850, z200 or a second window add nothing or make it worse.
- One DEV look, 80 against 20 patterns: u 5-12 -0.74 [-1.71,+0.29], T 12-18 -0.77 [-1.69,+0.23]: **bar missed**. Outside the bar: T 5-12 -1.00 [-1.61,-0.37], v 12-18 -0.91 [-1.55,-0.22].

## The tail loss on the full post stack (tail.log, tail2.log)

Same rule as flow_on_stack.py, draws a / b / c:

| Version | Rule | u 5-12 | u 12-18 | T 12-18 | T>q90 5-12 |
|---|---|---|---|---|---|
| 20 patterns | FAIL x3 | -1.2 | -1.9 | -1.7 | +1.9 [+0.5,+3.4] |
| 80 patterns | PASS x3 | -1.9 | -2.6 | -2.4 | +1.5 to +1.6 [-0.5,+3.7] |
| 80, guard (not blind) | PASS x3 | -1.9 | -2.6 | -0.1 | 0.0 |
| 20, guard = no T shift (not blind) | FAIL x3 (no T gain) | -1.2 | -1.9 | 0 | 0 |
| 20, T12 (not blind) | PASS x3 | -1.2 | -1.9 | -1.6 | 0 |
| 80, T12 (not blind) | PASS x3 | -1.9 | -2.6 | -2.2 | 0 |

**The PASS of the 80 patterns is weak.** Their tail loss is nearly as large; only the wider interval crosses 0. The difference between the two in that cell is -0.3 [-1.9,+1.4]. They do have the problem too.

Is the loss real? Mixed evidence.
- For a build effect: the cell takes q90 from the judged balloons, about 24 per station. With thresholds from the station's balloons <= 2018 the loss is +0.3 [-1.0,+1.8] (20 patterns) and -0.5 (80 patterns). This is not because those thresholds are lower: the same share of balloons lies above them (12 %). By the rule set first, this is a build effect.
- Against: in a perfect-world test, where the shift is right by construction, the same cell gives -0.05 with a range of -1.2 to +1.0. The seen +1.8 lies outside. So a right shift would not normally score this badly.
- 2019-21 shows the same sign: 5-12 km +1.2 [-0.1,+2.9], 12-18 km +1.8 [+0.65,+3.1] (80 patterns: +4.0 [+1.4,+7.4]). With <= 2018 thresholds: +0.5 and +1.0, CIs cross 0. DEV has the opposite sign at 12-18 km (-1.3).
- Not one station, year or region: 26 of 44 stations are worse, leaving one out gives +1.4 to +1.9, both years are positive, all three latitude bands are positive. 88 % of the cell is the warm half-year, so it is mostly a summer score. About 150 effective cases.
- The loss comes from cases where the balloon was NOT in the hot tail (+7.7 % there, against +0.3 % in hot cases): false warm alarms. At q95 the loss is +3.2.
- Reading (inferred): the shift is slightly too strong for warm T in the troposphere, in line with the low slope of 0.45-0.59. The size of 1.9 % is inflated by the thresholds.

Does a variant chosen on 2019-21 only avoid it? Yes, but at a price.
- The guard removes the tail loss. It also removes nearly all of the T 12-18 gain, because 2019-21 shows a tail loss there.
- **T only above 12 km is not what 2019-21 supports.** It passes on DEV only because DEV has no tail loss at 12-18 km. It must not be adopted on this evidence.
- The part that no tail check speaks against is the u and v shift with 80 patterns.

## dr.34: T 0-1 km blend (clim.log, clim_2.log)

- No judged year is in the climatology for DEV (bank <= 2020). For 2019-21 cases the original bank would hold 2019-20 balloons, so the refit used a bank <= 2018.
- The 30 % was not chosen blind. Refit on 2019-21: 0.5, full to 1 km, zero at 3 km. Each single year alone gives 0.5, 0.5, 0.6. The fade height hardly matters.
- On the full post stack, cap last, T 0-1 km, a / b / c: weight 0.5 gives -2.56 / -2.39 / -2.38 (all CI < 0, upper end about -1.0); weight 0.3 gives -2.31 / -2.21 / -2.21 (upper end about -1.4). T 1-5 km -0.4 and -0.2. No T cell, T tail or path worse. The rule set first is met on a, b and c.
- Very uneven in time: weight 0.5 gives about -4.2 in 2022 but only -0.6 to -0.8 in 2023; weight 0.3 gives -3.2 and -1.2 to -1.3. So 0.5 is the blind choice, 0.3 the steadier one. The gap between them was not tested.
- The gain is larger than the claimed -1.7 to -1.8. Likely cause (inferred): I use quantiles of all matching balloons, the original 100 random picks.

Layers above 10.5 K/km, share in %, draw a (b and c alike):

| | 500-1000 m | 0-1000 m |
|---|---|---|
| balloons | 0.47 | 9.26 |
| full stack | 0.00 | 14.16 |
| + blend 0.5 or 0.3, cap last | 0.00 | 16.11 or 15.45 |
| + blend 0.5 after the cap | **5.39** | 18.27 |

- So the order matters: blend first, cap last. If "after the lapse map" in row dr.34 means after dr.11, it must be changed.
- Even with the cap last the share over 0-1000 m rises by 1.3 (weight 0.3) to 1.9 points (0.5). The cap works from 300 m up, so this sits near the ground. If "not up" in row dr.34 means the whole 0-1 km, **the blend fails that line**. My own rule only covered 500-1000 m.

## Not checked

- RH, joint cells and the standard gate for either result; dr.33 and dr.34 together.
- The 80-pattern version with u and v only as a run of its own (its u and v cells are the ones in the table).
- Places without a station; new stations. The ERA5 delay in real use (the newest hour is about 4 days old).
- Strengths and weights were chosen on raw swap benches of 2019-21, not on the post stack; no 2019-21 full stack was built.
- Many cells were looked at; no correction for that.

## Files

scripts_flow_review/: build.py, flow.py, audit.py, extend.py, more_patterns.py, tail.py, tail2.py, clim.py and logs. clim.log stops after draw a (print error); clim_2.log is the full run of the same script.
