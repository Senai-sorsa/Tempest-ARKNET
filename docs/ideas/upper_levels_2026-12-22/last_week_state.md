# Last week's state on the real chain (row s1.172)

Question: a launch is planned for a few days ahead, and the analysis of 5-10 days ago is known. Does the real chain
(`strat_v2` + F1a columns) get better if it is told that old state? Offline copy, linear steps, no training of the served
nets, no gate. Fit 2014 or earlier, judged 2015-21; 2022-23 is a look only. Live mode, never the any-date output.

"own" = the chain after its own steady errors are removed. The gain of the old state is counted against "own", which is
the strict comparison. Against the chain as served the gain is larger (T 5 days: -18.4 / -13.3 %).

**Rule (row s1.172, set before): PASS for T and u.** CRPS change against "own", %:

| | 18-34 km | 34-50 km | 50-65 km | 65-76 km |
|---|---|---|---|---|
| T, MLS, 5 days | -12.7 [-14.7, -11.0] | -8.4 [-9.9, -7.0] | -4.4 [-5.3, -3.6] | -2.4 |
| T, SABER, 5 days | -11.9 | -8.5 | -3.3 | -1.8 |
| T, MLS, 10 days | -8.3 | -5.3 | -2.6 | -1.1 |
| T, MLS, 20 days | -4.9 | -2.5 | -1.1 | -0.3 |
| T, MLS, 40 days (control) | -0.7 | +0.1 | -0.5 | 0.0 |
| u, balance wind above 34 km, 5 days | -12 | -11 to -13 | -5 to -7 | -1 to -2 |

- All 7 years agree at 5 and 10 days. 2022-23 look: T -15.1 / -9.9 / -5.7 / -2.9 % at 5 days.
- Rockets 1969-88 (10 stations, never fitted): u at 5 days -9.6 % [-12.2, -6.7] at 36-50 km and -8.6 % [-11.1, -5.9] at
  50-65 km; at 10 days -6.5 / -4.5; at 40 days about 0.
- Real balloons (147 stations): u 27-34 km -11.9 % [-14.1, -10.0] at 5 days, -7.9 at 10; T 27-34 km -6.1 / -3.0.
  Tropics u 27-34 km -25.9 % at 5 days and still -21.3 % at 20 (slow QBO wind; overlaps with row s1.174).
- **v: leave out.** -3 % at 5 days, nothing after 10, and worse at 65-76 km in the look years.
- 90 % range holds .86-.94 without a new spread.

**The 18 km worry, measured.** Better 18-34 km inputs alone carry the gain upward: at 50-65 km the old state helps -2.9 %
through the inputs and -1.4 % when it only corrects the output. A perfect 18-34 km column would give -26 % at 34-50 km,
-10 % at 50-65 km and -9 % at 65-76 km. So most of the repairable error above 34 km enters from below.

## Recipe to build
18-32 km: chain + old state and old chain error (waves 1-2, damped, free shift) + linear step forecast.
34-48 km: the same on top of F1a run on the corrected inputs. 50-64 km: F1a on corrected inputs + step forecast.
Above: F1a on corrected inputs only. T and u only. Fade by age to nothing at 40 days.

## Limits
- The parts of the recipe were chosen on 2015-21, so those numbers are slightly flattering; the look years are not worse.
- ERA5 is the old state. Never use it above 50 km. A live user needs it with a delay of about 5 days.
- u above 34 km was judged on MLS balance wind and rockets, not on a measured global wind.
- The overlap with the QBO net (s1.174) and the balloon filter (s1.176) is not measured.

Scripts and logs: `scripts_last_week_state/` (final T: `l10_final_recipe.log`; balloons `l4b_balloons_small.log`; rockets
`l9*`; inputs `l6*`). The run was cut off by a usage limit after the last log; the logs were re-read by the main session.
