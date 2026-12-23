# Carry-over: how errors at 12-18 km travel upward (18-34 km)

## Bottom line
- **The suspicion is right.** More than half of the error of the ensemble mean at 19-22 km, and still about a third at 26 km (wind), comes from the 16-18 km input. With a perfect 18 km top the CRPS at 19-22 km would fall by about 32 % (u, v, T), and by 53-60 % poleward of 50 degrees. The pooled-seam check could not see this: it asks whether the join looks natural, not whether the whole column sits in the wrong place.
- **But strat_ext is mostly not the culprit.** Its reaction to the 18 km input matches the reaction in real balloons to within about 0.05. It passes on a wrong input as faithfully as a right one. No re-weighting, shrinking, blending or rebuilt join I tried recovered 5 % of CRPS.
- **Pressure never forgets.** The error in ln p made below 18 km stays constant upward and the part made above adds to it. New finding, no fix found yet.
- **No breakthrough found.** Two small usable things: real error columns as noise (tropical pressure step -5 %, less jagged polar columns) and day-of polar indices as extra input (about -1 % T on the test years, about -6 % polar u on the look-only years; failed its pass rule).
- The lever that is left is a better 12-18 km mean poleward of 50 degrees, not another layer above it.

## Data and method
- Chain: recipe members (100) -> `strat_v2_fit2021` -> 19-34 km. Balloons at 44 comparison stations.
- **b5** = 2019-21, 963 cases (judging). **DEV** = 2022-23, 696 cases (look only; nothing fitted or chosen on it). My nets were fitted on other stations, 1991-2018.
- Caveat: the shipped extension itself trained on 1991-2020 at other stations, so 2019-20 is not fully out of time for it. Only experiment 1 was split by year: 2021 alone gives T -1.7 to -2.1 %, polar u -2.1 to -2.7 % (3 seeds), 2020 gives about nothing (split chosen after seeing the pooled result).
- Brackets are 95 % station-bootstrap intervals. Negative = better. All numbers measured unless marked (derived) or (guess).
- Station and index files on disk contain later rows; the loaders cut them by year (<= 2023) before any use.

## Part 1: issues
| # | Issue | Size | Cause | Known? |
|---|---|---|---|---|
| 1 | Model top instead of real top | CRPS with real top, b5, at 19-22 / 23-26 / 27-30 / 32-34 km: u -32/-19/-11/-3 %, v -33/-22/-14/-6, T -32/-13/-4/-2. DEV similar | mean error at 16-18 km | pooled size known; split and cause new |
| 2 | Almost all of it is poleward of 25 degrees | 50-90 lat: u -54/-39/-25/-9 %, v -60/-43/-29/-16, T -53/-26/-10/-9. 25-50: u -23/-11/-5. 0-25: u -14/-3/-1; T nothing above 22 km | winter polar flow is deep, tropics decouple | new |
| 3 | Mean error is copied up | station-mean error correlates with that at 18 km: u .82/.70/.56/.19 at 19/22/26/30 km, v .86/.85/.66/.22, T .87/.57/.24 at 19/22/26. Share of mean-error variance caused by the top: u 64/54/36/6 %, v 70/68/55/26, T 67/43/21/18 | as 1 | new |
| 4 | Pressure error does not decay | ln p step from 10 km, rms error: 1.4 % at 18 km, 2.4 % at 30; polar 2.1 -> 4.1 % (DEV 2.1 -> 6.1 %). 1 % is about 60-70 m of height (derived). Density at 30 km: 2.3 % all, 3.5 % polar | T error integrates; errors above and below correlate +0.5 to +0.7 at the poles | **new** |
| 5 | Pressure spread wrong | spread/error at 30-32 km: poles 0.8-0.9 (DEV 0.65-0.78), tropics about 1.7 | same T noise pattern for the whole world | **new** |
| 6 | Polar anomalies too weak at the top | balloon anomaly per ensemble-mean anomaly at 16-18 km, first estimate: u 1.1-1.3 (DEV 1.3-1.6). Mid-latitudes the other way: u 0.6-0.7, T 0.5-0.85 | recipe under-reacts to polar vortex state | new |
| 7 | u-v-T relation missing at poles | u-v correlation at 18-22 km: balloons -.18 to -.25, members about 0; v-T +.16 to +.30 against +.05 to +.08 | already missing in the 0-18 km recipe | new |
| 8 | Polar columns too jagged | kink sd ratio T 1.75-2.0 at 22-28 km, v 1.3-1.8; the same with a real top | one world noise matrix; NOT carry-over | known (dr.28) |
| 9 | Upper bias | DEV u -1.0 to -1.8 m/s at 19-34 km, tropics u -4.0 at 27-30; T +0.6 to +0.9 K | QBO/trend part, not the top | known |

**How fast an input error decays.** Share of a uniform 16-18 km shift left at 19/22/26/30/32 km:
| | 50-90 | 25-50 | 0-25 |
|---|---|---|---|
| u | .84/.71/.62/.54/.49 | .69/.50/.41/.34/.29 | .43/.11/.08/.04/.02 |
| T | .86/.72/.51/.23/.09 | .68/.37/.18/.05/0 | .34/.16/.16/.09/.05 |

v at the poles: .81/.64/.49/.38/.33.

**Is a climatology draw treated as an observation?** Yes in form (each member's top is taken as true), but the harm is small. The member-level slope is right, because members differ from each other like balloons do. Only the ensemble-mean slope is off (issue 6), and correcting it gives nothing (experiment 5).

**What survives the join.** Member rank with 18 km survives: poles .90/.80/.65 at 19/22/26 km against .92/.81/.71 in balloons. Mid-latitude members are slightly too coupled (.74 against .63 at 19 km). The lapse-rate link has the right sign and is a bit weak. Tropopause height itself was not measured.

**Where the top helps.** Replacing the top by station climatology makes polar u +27 to +32 % and T +38/+19/+7 % worse, and changes other latitudes by 0-4 %. So cutting the link is wrong at the poles and nearly free in the tropics.

**QBO phase and seeds.** Poles, real top, u at 27-30 km: b5 -7 % in QBO east and -31 % in west, but DEV is the reverse (-21 and -14 %). No stable phase effect. Member seeds a, b, c agree within 0.5 points.

**Tropical T kinks at 16-18 km: cause found.** They are made inside the 0-18 km recipe, not by the extension. Member correlation between 16 and 17 km is .36 (balloons .50-.57), and T spread at 18 km is slightly wide. Kink sd ratio is 1.25/1.26/1.18 at 16/17/18 km; with a real top 18 km drops to 1.06. At 17 km the ensemble mean itself carries kinks of 1.9 K. (The older "x2.5-2.9" counts members outside the balloon 1-99 % range; it is not an sd ratio.) The fix belongs in the recipe's vertical noise.

## Part 2: experiments
Change in CRPS against today's chain unless stated. Pass = 5 % better with CI < 0 on b5 and nothing else more than 1 % worse.
| # | Idea | Result | Verdict |
|---|---|---|---|
| 1 | Day-of indices (polar-cap 50 hPa T, AO, AAO) as extra input on top of the shipped net | b5 u -0.3, T -1.0, polar u -0.6[-2.8,+1.8]. DEV u -2.6[-4.1,-1.1], T -2.3[-3.6,-1.2], polar u -6.2[-9.1,-2.8]; same sign for 3 seeds | FAIL, small real-looking gain |
| 2 | More QBO levels / lags | in a small net tropics u -8 to -13 %, but on the shipped net b5 +0.5, DEV -1.5 | FAIL |
| 3 | Wider input layer 12-18 km | small net only: b5 u -1.8, polar u -4.6 | FAIL; not tested on the shipped net |
| 4 | Noisy or shrunk inputs in training | +1.2 to +1.3 worse, polar T +3 to +6 | killed |
| 5 | Ensemble mean and deviation apart: rescale the mean anomaly at 16-18 km (station folds) | b5 all u +0.1[-0.5,+0.7], polar u -0.5[-2.0,+0.9]; DEV polar u -1.9[-3.9,+0.5] | killed |
| 6 | Same rescaling per height on the finished chain, with / without offset | b5 u +0.1 / +0.5, T +0.6 / +0.4; DEV T +0.8 / +1.3 | killed |
| 7 | No top at all (location, season, QBO) | +19 to +25 % worse, poles +39 to +63 % | killed |
| 8 | No top, day-of indices instead | +12 % worse, poles +28 to +30 % | killed; the indices recover about half of what the top gives at the poles |
| 9 | Blend chain with 8, weights by station folds | b5 u +0.7, T 0.0; DEV T -0.7[-2.0,+0.9] | killed |
| 10 | Real balloon error columns as noise (same latitude band and season) | tropical 10-30 km pressure step b5 -5.2[-6.8,-2.0], DEV -6.1[-11.0,+2.4]; all -1.7[-2.6,-0.7]; polar T kinks 1.75-1.95 -> 1.3-1.4, v 1.3-1.6 -> 1.1; no u, v, T score worse | **PASS** (tropical pressure only) |
| 11 | One noise matrix per latitude band (known dr.28, yardstick) | tropical pressure b5 -5.3[-6.6,-2.4], DEV -4.8; polar T kinks 1.47-1.64 | PASS; 10 is smoother at the poles |
| 12 | Schaake reordering with whole real station columns | tropical pressure -4.7[-6.3,0.0]; polar T kinks 1.4-1.6; usable in 58 % of cases | FAIL, worse than 10 |
| 13 | Pressure step pulled to station climatology ("anchor at the top") | b5 +2.1[-1.4,+7.2], DEV +0.8[-1.9,+4.5] | killed |

- Experiment 12 first ran with no usable columns because I demanded data to 34 km; the table shows the repaired run (complete to 30 km). Experiment 5 first ran with an empty climatology and changed nothing; the table shows the repaired run.
- My small nets are 5-15 % worse than the shipped net, so "small net" results only compare with my own base net.
- **Downward bridge** (draw the stratosphere first): not built. Judged from experiment 8: above 18 km the only information that does not come from below is the indices and QBO, and alone they do much worse than the top.

## Ranked proposals
1. **Attack the polar 12-18 km mean itself.**
   - Why: it is the source of over half the error up to 22 km. A perfect top is the ceiling: -32 % pooled, -53 to -60 % at the poles. Any real part of that reaches 26 km for free.
   - Smallest test: for each change to the 0-18 km recipe, also score 19-26 km through the unchanged extension, at 50-90 lat. Cost: minutes on CPU per candidate.
   - Risk: most of that error may be weather that cannot be known without a forecast or an analysis. Kill: polar CRPS at 14-18 km improves by 2 % or more but 19-22 km does not follow.
2. **Real error columns as noise (experiment 10).**
   - Why: real columns carry the right vertical memory per region without a matrix. Cost: a table of about 20,000 columns, no training. Risk: repeats real columns; needs a rule where few exist. The 32-34 km levels still used the band matrix in part.
   - Compare directly with dr.28, which gets the same tropical gain. Kill: no better than dr.28 on polar kinks at a second member seed.
3. **Day-of polar indices in strat_ext (experiment 1).** The 0-18 km recipe has them, the extension (50-10 hPa) does not. Expect 1-3 % overall (guess). Test: full refit on years <= 2021 with the indices. Kill: polar u gain under 2 % on 2021.
4. **Score pressure and density as their own quantity at 20/24/30 km.** They are what a vehicle feels, and errors there do not decay. Cost: small. This is a new check, not a gain.
5. **Fix the 16-17-18 km T noise link in the tropics inside the recipe** (.36 -> about .5). Kill: kink ratio at 16-17 km stays above 1.15.

## Who would notice
- Polar and mid-latitude winter users at 19-26 km: typical mean error is 5.0 m/s (u), 4.7 m/s (v) and 2.0 K at 26 km.
- Anyone using pressure or density above 20 km at the poles. Tropical users above 22 km would not notice the top at all.

## Not checked
- Above 34 km (F1a): not tested here; an earlier report found a perfect top changes T spread at 36-76 km by only 1-3.5 %.
- Pressure error born at 0-10 km (it would add to issue 4).
- Tropopause-relative coordinates, overlap blending over 14-20 km, analog columns, starting the extension at 14-16 km.
- Experiments 1 and 10 together; experiment 10 at a second member seed.
- Experiments 5, 6 and 13 use the station's own <= 2018 climatology; a gridded one would do no better (guess).

Scripts and outputs: `scripts_carry_over/` (`issue*.py`, `nets.py`, `stack.py`, `sol_struct2.py`, `sol_mean.py`, `last_checks.py`; `.out` files hold every number). `sol_struct.out` (v1) is superseded by `sol_struct2.out`.
