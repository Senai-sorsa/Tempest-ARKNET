# Forecast mode research: status

Started 2026-12-22. Rules and background: [CHARTER.md](CHARTER.md). Breakthrough = at least 5 % better on a main score, or something the tool cannot do today. Ideas that need training go to the sideline (`docs/plans/V3_SPRINT_PLAN.md` §2.11).

| Report | Question | State |
|---|---|---|
| `gap_and_faults.md` | How far is Mode F from the best possible, and which faults come first? | done |
| `math_probability.md` | Mathematics 1: probability, statistics, information theory, optimal transport | done |
| `math_algebra_discrete.md` | Mathematics 3: linear algebra, random matrices, groups, number theory, graphs, combinatorics, games | done |
| `atmosphere.md` | What does the atmosphere know that Mode F does not use? | done |
| `math_dynamics_geometry.md` | Mathematics 2: dynamical systems, geometry, topology, variational methods | done |
| `task_design.md` | Is the task itself right? Whole paths in time, live updates, several places | done |
| `math_signals.md` | Mathematics 4: signal analysis, approximation, sampling, inverse problems | done |
| `math_control_finance.md` | Mathematics 5: control, filtering, finance, actuarial science, queues | done |

## Checked a second time with separate code

| Result | Verdict | Evidence |
|---|---|---|
| **High ground can probably be served.** The tool refuses a place when the forecast top is missing. Fill the gap with the last value, run the present nets, return only the real levels. Against the raw forecast with a shift and spread fitted on the same places, 0-12 km, 2022: u -9.8, v -10.4, T -7.6, RH -16.2 %. Above 3 km ground: -6.6, -6.5, -5.9, -13.8 %, coverage .90 | confirmed against ERA5, smaller above 3 km. **Balloon rule not met** (61 soundings, 5 stations in 2022, so weak evidence either way): u -9 %, v -15 %, RH -8 % are better, T is a tie (+9 % worse on days 1-3), and 90 % coverage is .83 for u and .82 for T (limit .84). Serve only with a warning and a wider spread, or after a larger balloon check | `scripts_main/verify_high_ground.log` (`..._run1_wrong_filter.log` is void: it also asked for complete truth); `scripts_main/high_ground_balloons.log` (`..._run1_no_stations.log` is void: no usable station in the shared sample) |
| **Drawn members lack the tie between poleward wind and temperature.** The two hemispheres cancel in one global table. Real correlation +.10 / +.22 / +.28 (days 1-3 / 4-6 / 7-10), served 0 | confirmed in both years | `scripts_main/verify_hemi_copula.log` |
| **Two places at once can be served right (new ability, no training).** Members carry the same noise everywhere for one seed (`global_forecast.py:268-270`) and unrelated noise for two seeds; both are wrong. A tie by distance and lead, fitted on 2021, scored in 2022 on the difference between two places 150-300 km apart (0-12 km mean of u, v, T): day 5 -18 to -21 % against one seed and -12 to -26 % against two; day 10 -19 to -22 % and -22 to -33 % | confirmed; intervals resample places too. One fixed tie is not enough (day 10: the distance tie is 5-13 % better). One test year | `scripts_main/verify_two_places.log` |
| **The same tie holds with balloons as truth at both places.** Days 7-10, 0-600 km, served balloon layers on: against one seed u -21.8, v -19.8, T -19.4 %; against two seeds -11.2, -10.3, -13.6 %. Preset rule met | confirmed (606 / 606 / 601 pair-times, but only 45 pairs of places). Days 1-3 gain little over separate seeds (-3 to -5 %, T not certain); beyond 600 km separate seeds are as good for wind. The tie fitted on ERA5 is as good as one fitted on balloons. Not yet run through the real `sample()` | `scripts_main/verify_places_balloons.log` |
| **Members are far too smooth in the vertical against balloons.** The strongest change of wind over 1 km goes above the tool's 95 % limit in 39 % of soundings at 0-12 km and 55 % at 0-18 km (days 4-10; it should be 5 %), in the tropics 66 % and 91 % | new fault, 2022, 2245 / 2185 soundings | `scripts_main/verify_zone_balloons.log`, `scripts_main/verify_balloon_table_guard.log` |
| **A correlation table fitted on balloon residuals, per lead group and zone, repairs part of it, with no training.** Stations the table never saw, days 4-10: CRPS of that shear -16.3 % [-17.6, -15.0] at 0-12 km (tropics -44, north -4.5, south -8 %) and -37 % at 0-18 km. Strongest wind -1.3 %, layer means -.2 to -.5 %, no output worse worldwide | **partial repair by its preset rule:** the 95 % limit is still passed in 22 % of soundings (limit was 10 %). Wind change .5-6 km in the south +1.1 % [-.2, +2.2]. A shift and stretch of the shear output alone gains more at 0-12 km (-21.5 %), and with it the table adds only -1.2 %, but -15.8 % at 0-18 km. Few southern soundings (188 to fit). u and v only: T and RH need the same test | `scripts_main/verify_balloon_table_guard.log` |
| **The zone table fitted on ERA5 fails with balloons.** Largest 1 km shear 0-12 km, days 4-10: +2.1 % [+1.3, +2.9] (rule: -3 %); tropics -19 %, north +9 %, south +26 % | killed as proposed: members were too rough for ERA5, too smooth for balloons. The table must come from balloons | `scripts_main/verify_zone_balloons.log` |
| **Tropical T at 1-12 km drifts warm, and a rolling shift repairs it, with no training.** Shift from the last 180 days plus a fixed offset fitted on 2021 balloons, scored on 2022 balloons, tropics, days 4-10: CRPS -7.5 % [-9.3, -5.6] at 1-5 km and -7.3 % [-8.8, -5.8] at 5-12 km; mean error falls from +.40 to about +.05 to +.11 K | confirmed, preset rule met. A fixed shift alone gives -5.8 and -3.8 %, so the rolling part adds -1.8 and -3.6 %. Days 1-3: -4.8 and -3.0 %. No gain at 0-1 km; at 12-18 km the fixed offset does the work (-4.0 % together). Tropics and T only, one test year (589 soundings) | `scripts_main/verify_tropical_drift.log` |
| **The tool can say how fine its forecast is worth reading (new ability, no training).** A table gives the thinnest layer, per variable, zone and day, in which the forecast explains at least half of the variation around climatology. Day 1: T 1 km outside the tropics and 3-4 km in them, wind 2 km (tropics 3-4 km). From day 7-8 on no layer up to 6 km qualifies, for wind mostly from day 5-7 | confirmed at stations the table never saw: chosen on half of the places in 2021 and read on the other half in 2022, 87 of 87 promises kept (82 with the lower bound too). The same table chosen on ERA5 keeps 35 of 117, so balloons are needed. "Kept" means a share of at least .40 where .50 was promised. Balloon noise counts as forecast error, so the table is strict. RH: no layer qualifies (report only) | `scripts_main/verify_resolution_table.log`, `math_signals.md` |

## Measured by one report only

- **`rep_bias` for T at 1-12 km is .2-.5 K too warm.** A table per zone, height and lead: -4 % days 1-3, -1.5 % days 7-10. Overlaps with the drift.
- **"Decide now or wait"** as an output: go / no-go cost 10-13 % lower at the best price of waiting, 4-9 % around it; a rule of thumb gets part of it.
- **No room by day 10** for near-surface wind and RH: the mean has no skill over climate there.
- **Largest wind shear over 1 km:** the 90 % range holds only .61-.76 of truths, and at day 10 it is 19 % worse than a weak one-year climatology. Shift and stretch repairs coverage (-2 to -10 %). Balloon check: see above, it is worse there.
- **Launch window of several hours:** the same question gets .50-.56 from one seed and .08-.11 from separate seeds. The truth needs same-run forecasts at 6-48 h (not on disk): sideline.
- **Odds beat yes / no** for go / no-go when a miss is expensive; small odds are too small (told 5 %, seen 4-10 %).
- **Zone table fitted on ERA5** (Mathematics 2): -8 % on days 3-9 against ERA5, but it fails against balloons; see above.
- **List of launch sites with a shared risk** (Mathematics 5, builds on the tie between places; ERA5 truth). Three sites, days 7 and 10, strongest wind 0-12 km: best site -5.1 % against one seed and -3.4 % against separate seeds; worst minus best -20 and -22 %. The odds that all three are good come out .039 too low. A plain blend of the smallest odds and their product does as well as drawing members in 15 of 16 cases.
- **Worst site of a list:** its 95 % wind limit is passed in 6-7 % of cases. Open.
- **Older runs of the same valid time** (12 and 24 h older) as a small fitted shift, no training: -0.5 to -3 % on days 1-9, all four variables, against ERA5. Three reports measured the same effect; do not add them up. The live path would have to fetch 2-3 runs. The ledger has both a PASS (0bz, BR13b, 2021) and an "earlier FAIL" (F20) for this family: the PASS is for the signed difference as a net input, the closed one is the member-mean input (BR13a), and the 24 h variant (BR13c) was a tie.
- **Separate noise for the balloon part** (`math_signals.md` s6): the balloon noise in the spread gets its own, rougher correlation over height. 500 m wind differences -4 to -7 % CRPS and 90 % coverage from .60-.70 to .87-.90. **Missed its preset rule**, because RH at 12-18 km got 1-2 % worse. Needs a new test for u, v, T only.
- Largest prize left: a second source of information. Measured -4 to -5 % with one weak extra model; ceiling -19 to -29 % for wind and T to day 7 (formula, perfect-ensemble assumption).

## Killed by the last two reports

- Weather regimes read from the forecast column (11 indices): at most -0.20 %. Displacement errors: mostly matched by a placebo. Spread from run-to-run jumps or gradients: at most -0.55 %. Recent squared errors as a spread factor: nothing.
- Detail between the 13 levels, Wiener filter, damping per vertical scale, a forecast given as a few numbers: all missed their rules.

## Bottom line

No idea makes the single-height scores 5 % better everywhere without new information. The gains are in what the scores of one height at one place do not see: several places, the shape of a member in the vertical, a drift in the tropics, and saying how fine the forecast is. The work that follows is in `docs/plans/V3_SPRINT_PLAN.md`: `fc.01`-`fc.09` (no training) and `sl.08`-`sl.16` (sideline).

## Down-weighted here

- The run-start fault (`tempest/output/global_forecast.py:50-56`: after a 06/18 UTC run, hours beyond 144 h come from the run before) was marked high. The error grows about 17 % per day at days 5-7, so a lead that is 6 h short makes the spread about 4 % too small: a cheap correctness fix, not a gain in score. Inferred, not tested.
- Place offsets fitted on ERA5 gain 6-8 % for T near the ground on day 1 against ERA5, but almost nothing against balloons. Only RH holds (-1.2 %).
