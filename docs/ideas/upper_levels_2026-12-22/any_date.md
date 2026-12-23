# Any-date draws above 34 km: ranges and vertical shape

Date: 2026-12-23. Offline, CPU only, no gate. Fit on SABER 2016-21 or on half of the rocket stations; SABER and lidar 2022-23 and the other rockets are a look only.

## What was asked
Most checks above 34 km used the true column of the day. An any-date draw has columns of other years. Is the net still useful, are the ranges right, do single members look like real profiles?

## Findings
1. **Skill (`a2`)**: with columns of other years the net equals a plain climate table (SABER +1.6 %, lidar +1.1 %, rocket u +1.3 %, v +0.8 %, limit 2 %). The true column gives -12 to -14 %, but nothing on lidar outside winter.
2. **Ranges too narrow (`a3`)**: 90 % range of T holds .78 of SABER and .76 of lidar. Extra noise per height, latitude band and season: SABER CRPS -1.5 % (68-76 km -4.8 %), range .91; lidar -1.0 %, range .85, but only 2 of 4 bands in .85-.95, so T FAILS by the rule. Winds of the raw net, stations split in half: u -0.6 %, v -1.5 %, 68-76 km -4 to -7 %, ranges .85-.92: PASS, not tested on the served wind blend.
3. **Members far too smooth (`a4`)**: above 34 km they hold 4-34 % of the 2 km T step variance that SABER shows, and 4-44 % for the winds that rockets show. This matters for a vehicle flying through single members.
4. **Repair for T (`a5`, `a7`)**: replace the hand-set 6 km correlation and the sd factor of s1.177 by the covariance measured on SABER, per latitude band and winter / other half-year; then allow no layer steeper than 9.8 K/km.

| judge, change against s1.177 with its sd factor | 2 km step CRPS | 4 km step | energy score | T CRPS | step variance drawn / seen, 2 km |
|---|---|---|---|---|---|
| SABER, true column | -7.6 [-8.1, -7.1] | -4.7 | -1.1 | -0.1 | 1.01 (was .21) |
| SABER, any date | -6.9 [-7.3, -6.5] | -4.1 | -0.8 | -0.1 | 1.00 (was .23) |
| rockets 36-60 km, any date | -6.9 [-7.5, -6.2] | -4.2 | -0.4 | -0.3 | .86 (was .33) |
| lidar, true column | **+1.6** [+0.4, +3.1] | **+2.3** | -0.6 | +0.2 | .77 (was .18) |
| lidar, any date | **+3.6** [+2.3, +5.1] | **+4.8** | -0.4 | +0.1 | .78 (was .21) |

## How far to trust the repair
- The first rule asked for SABER **and** lidar, and the repair failed it on lidar. The rocket judge and the steepness limit were added after that failure, with their rule written before the second run. So this is a pass on a second rule, not a clean pass.
- The fit and the best judge are both SABER, so SABER noise can be inside the shape. The rockets are the independent evidence: sensors of 1969-88, whose 2 km steps are larger than SABER's at 36-56 km (`a6`).
- Why lidar disagrees is not settled. Its profiles are 22-48 h apart, and a few file headers looked at give averaging times of 1 to 4 hours, which would remove part of the short waves.
- Rocket T is far off today's mean (90 % range holds only .34-.62), so only its steps are used, not its mean.

## T and wind together (`a8`)
Rockets measure T, u and v at once. For waves under about 10 km, T at one height goes with u 2 km higher: +.21 to +.30 equatorward of 25 deg, with the opposite sign 2 km lower, the same in both halves of the stations. That is the pattern of a travelling wave. Poleward of 25 deg it stays under .17. The rule (at least .2) is met in the tropics only, and .3 is under 10 % of the variance, so a joint draw is a small realism gain there and has no priority.

## Next
Row s1.179: the learned T shape as an opt-in, `scripts_any_date/t_shape.npz`.

## Correction, 2026-12-23: a lidar site was missing
The 2019-23 lidar rows held one site; Hohenpeissenberg had been dropped because its position was missing in the cache. Rerun of the learned shape with both (`scripts_yesterday/redo_a7_lidar.log`): 2 km step +0.8 % (true column) and +2.4 % (any date), was +1.6 and +3.6 %. It still fails on lidar, by less. The lidar numbers of `a2`, `a3` and `a4` above are still from one site and were not rerun.
