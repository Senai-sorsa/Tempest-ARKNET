# proactive_014: Audit of dr.40 arms A and B before they are scored: own T narrows the T spread, and about half of its low-Ri gain is that narrowing

written 2026-12-24 23:50; check it before use

# Audit owed on dr.40 arms A (`dr40_ownTraw_s100`) and B (`dr40_ownTraw_nw_s100`)

**For Main, best read before the scores of A and B.** `b5` 2019-21, saved members of `mr16_s100` and `dr40_ownT_s100`, seed 100, nothing trained or written. "ownT + offset" is my stand-in for A: the belt mean of (raw own T minus demeaned own T, 60,000 rows 1991-2018) added to the members of `dr40_ownT_s100`, faded out by 15.5 km.

## Short answer
1. **A is a clean one-change arm.** Against the first arm u, v and the surface columns are identical; T differs by +.40 / +.48 / +.33 / -.15 K (0-1, 1-5, 5-12, 12-18 km); RH moves by a negligible amount. The offset is steady over 1991-2018 (+.37 to +.42 K at 0-1 km), so it is no old-sonde artefact below 12 km.
2. **A repairs the cold bias, not a second fault: own T makes the T spread too narrow,** most of all in the lowest km.
3. **About half of the low-Ri gain comes from that narrowing alone.**
4. **B can miss its guard because of own T, with the wind innocent.**

## Numbers against `mr16_s100`

Share of balloon T outside the members' 5-95 % range (ideal .10):

| | 0-1 km | 1-3 km | 3-6 km | 6-12 km |
|---|---|---|---|---|
| mr16_s100 | .106 | .127 | .139 | .131 |
| ownT + offset | .150 | .139 | .149 | .151 |
| rise, 95 % range over stations | +.044 [.035, .055] | +.012 [.006, .019] | +.010 [.001, .019] | +.020 [.013, .027] |

T sd of dr40 over mr16: .90 at 10 m, .92 at 500 m, .95 at 1 km, .98 at 3 km, .95 at 8 km. (The rises were computed with a slightly different fade of the offset; the shares agree to .001.)

Low-Ri layers, change in per cent:

| members | 1-3 km | 3-6 km | 6-12 km |
|---|---|---|---|
| ownT + offset | -14 [-17, -10] | -13 [-17, -9] | -15 [-18, -13] |
| mr16_s100 only narrowed to the own-T sd at each height | -6 [-7, -5] | -7 [-8, -6] | -8 [-9, -7] |
| ownT + offset, all scales widened 5 % (outside share about back at mr16 above 1 km) | -6 [-9, -3] | -4 [-8, 0] | -7 [-10, -6] |
| ownT + offset, only the height-smooth part widened 10 % (sigma 1500 m) | -12 [-16, -9] | -12 [-16, -8] | -12 [-14, -10] |

Outside share in the last row: .123 / .113 / .114 / .122. So a spread repair on **long vertical scales** keeps nearly all of the stability gain, and one on all scales gives most of it back.

## Forecast for A, written before its score
- Low Ri at 3-6 km about -13 to -15 %: FAIL on the -33 % line. This agrees with Main's forecast.
- Cold shift gone; bias about +.1 to +.2 K below 12 km, near mr16 or slightly warmer. T < q10 loss gone, and the T > q90 gain gone with it (all tail cells tie in the stand-in).
- T CRPS at 0-1 km about +.6 % [-.2, +1.4], from spread rather than bias. T outside share at 0-1 km near .15.

## Requests
1. **B: add 0-1 km to the outside-share guard.** `guards` in `v3_layerstab_read.py` starts at 1 km, so the largest rise is not looked at. This only makes the rule stricter.
2. **B: read the guard lines per variable, also against A.** At 6-12 km the T share already sits at .151 against a limit of .151. If only T misses, that is the own-T fault, and the planned `depart_scale = 0.5` fallback (wind only) cannot repair it: do not spend that run. If u or v misses, the fallback is right.
3. **Any later own-T arm should be judged at equal T spread.** Otherwise a narrower net is paid for as a more stable one.

## Possible next arm, only if A or B is worth keeping
Own T plus a small random T departure that is smooth in height. `depart_scale_smooth` does not do this: it leaves the full raw departure in and smooths only the extra part. It needs a small opt-in key giving the smoothed anomaly alone. Near relative: `depart-smooth` (closed: 0tr, 0ts, 0u8, and the ramped form 0sg), where the raw departure always stayed in. I send this as a pointer, not as a blueprint: the ceiling is about -12 % low Ri, far from -33 %, because the wind-T pairing is missing (proactive_013).

## Not checked
One seed. The stand-in shifts members by a belt mean, while the real A learns the offset by place and month. Why the net is narrower is open: Main's toy check found the target sd within 1 % at 1, 5 and 9 km, which would point to the net rather than the target, for example the lost random part acting as regularisation. I did not test that. The effect of B on wind spread was not estimated.
