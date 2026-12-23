# Real forecasts at 50 hPa as input above 18 km (2026-12-22)

**Result: PASS by the rule set before the run, but only for 19-22 km outside the tropics. No new ability above 27 km.**

Question: forecast mode passes only 16-18 km to the layer above, although IFS also gives 50 hPa (about 20.5 km). Does using it help?
Test: archived HRES 2016-2021 against balloons. Fit 2016-2019 on other stations, judge 2020-21 on the comparison stations, 61 dates, intervals by date.
Arm A = present join with a recalibration; arm B = A + the forecast's u, v, T and height at 50 hPa, with the same recalibration.

CRPS change of B against A (the fair number: only the new input differs), 95 % interval:

| 19-22 km | north > 20, 24-48 h | north, 72-120 h | north, 168-240 h | south < -20, 24-48 h | south, 72-120 h | tropics, 24-48 h |
| --- | --- | --- | --- | --- | --- | --- |
| u | -6.5 [-7.7,-5.5] | -6.1 [-7.1,-5.2] | -3.1 [-3.9,-2.4] | -5.6 [-7.8,-3.3] | -5.1 [-7.0,-3.1] | -4.5 [-6.4,-2.7] |
| T | -7.9 [-9.2,-6.5] | -7.4 [-8.9,-6.0] | -3.8 [-4.9,-2.8] | -7.7 [-9.5,-5.9] | -7.2 [-9.3,-5.5] | -2.4 [-3.5,-1.2] |

v gains 1-2 % in the north. At 23-26 km u gains 3 % (north) and 6 % (south); from 27 km up about 0 in the north, 4 % for u in the south at 27-30 km.
Against the shipped layer without recalibration, B is 10-16 % better at 19-22 km outside the tropics to 120 h. Part of that is recalibration, and the shipped layer was fed raw HRES values here, not the calibrated members, so this larger number is not a claim about the served product.

Limits
- The recalibration itself makes u and T 2-5 % worse than shipped at 27-34 km in the north and the tropics (also after the shrink repair). Use it only up to 26 km, and fade to the shipped layer above; in the tropics only up to 22 km.
- Global 50 hPa patterns (arm C) add nothing consistent over B on the comparison stations. Idea "50 hPa patterns -> 34-80 km" is not supported by this test and is parked.
- The first run crashed on an empty layer (south, 32-34 km); `fc50.log` is that partial run, `fc50_2.log` is complete.
- A already holds part of the 50 hPa news through its interpolated 18 km value, so B against A is a lower limit.

Next: plan row in the upper-level lane: 50 hPa as an opt-in input of the forecast path, judged on the served members.
Scripts: `scripts_main/fc50_rows.py`, `fc50_extract.py`, `fc50_score2.py`.
