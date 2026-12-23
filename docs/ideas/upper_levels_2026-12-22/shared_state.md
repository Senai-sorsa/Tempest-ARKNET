# Shared state of the stratosphere: a small filter fed by recent balloons

Idea: the 18-34 km net misses in the same direction at many stations for weeks. A small Kalman filter (8 height shapes,
60 numbers each: latitude bumps x zonal mean and waves 1, 2) follows that shared miss from day to day using other stations'
balloons, and corrects a column anywhere. With no balloons it fades to zero by itself. Base nets never saw the judged years.

## 1. Balloon filter, 19-34 km: PASS after the one repair
The raw filter failed its own rule on v (harm in the tropics and at 15-50 S) and at 32-34 km. The repair scales the
correction and spread by zone and height, fitted on source stations only. The rule was then asked twice: on the judged stations (197, which had
shown the fault) and on 45 comparison stations not used or looked at for this filter, all over 1 degree from any source.

| CRPS change, % | 1 day | 5 days | 10 days | 30 days |
|---|---|---|---|---|
| u 23-34 km, judged | -14.7 [-16.3, -12.8] | -7.5 | -5.0 | -2.3 |
| u 23-34 km, comparison | -11.9 [-13.2, -10.5] | -6.6 [-7.6, -5.6] | -4.7 | -1.8 |
| T 19-34 km, comparison | -8.7 [-9.5, -7.8] | -4.0 | -2.6 | -0.4 |
| v 19-34 km, comparison | -2.0 | -0.4 | -0.1 | 0.0 |

- No zone and variable is worse (largest +0.1 %). u and T south of 50 S: comparison -3.2 / -6.4 %.
- 90 % range on comparison stations: .884 / .890 / .896 (raw filter .827 for u).
- Weak spot: 32-34 km at 50-15 S still +3.2 % (T, 1 day) on comparison stations: the correction must fade out above 32 km there.
- A neural net given the same state is not better than the filter and does harm south of 50 S (T +7.6 %). Dropped.

## 2. The same filter at 36-76 km: FAIL
u -3.2 % (5 % needed) and +2.2 % worse in northern winter. T looks like -11.9 % on MERRA-2 but is **-0.8 % on SABER**, with
+3.8 % at one height band: the gain is MERRA-2's own error. A simple zonal mean of the last miss does as well.

## 3. Drawing the state for campaigns with no live data: FAIL, but it confirms s1.164
A drawn state path is too smooth in time (change over 5-15 days: 90 % range holds .69 for u at 22 km, +7.2 %).
One offset per station and month is better and simpler: today the 90 % range of a station's **monthly mean holds only
.50-.57 (u) and .58-.61 (T)**; with the offset .90-.92, CRPS -7 to -11 %. This is row s1.164, now confirmed on new blocks.

## Limits
- Day-1 numbers need balloons from the day before (live mode only).
- Overlap with last week's ERA5 state (s1.172) not measured. At 5 days the ERA5 state is stronger; the filter fills days 1-5.
- `s5_up_score.log` ends in an error after the filter's SABER numbers, so the rival has no SABER numbers.

Scripts and logs: `scripts_shared_state/` (`s6_check.log`, `s2_score_gate.log`, `s5_up_score.log`, `s3_draw_b.log`).
