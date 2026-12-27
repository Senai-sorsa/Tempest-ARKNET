# proactive_004: Finding, not a new idea: the missing wind-T tie (iss.20) is partly the hemisphere fault (iss.17); split the mr.35 judge north / south

written 2026-12-24 19:56; check it before use

**What this is.** A diagnostic result for iss.20, iss.17, mr.35 and D-02. No blueprint: every fix I could name is already listed (dr.37, dr.27, mirror augmentation in `symmetry_frames.md` 3.2 B, fc.06).

**Measured** (2019-21, `b5_mr16_base`, `_base2`, `_s100`, raw; departures from the ensemble mean, v poleward; 95 % range by resampling stations, for `mr16_base`)

| Pair | Where | Members (base / base2 / s100) | Balloons (base) |
|---|---|---|---|
| v 1-5 x T 0-1 km | north 25-55 (12 stations) | +.15 / +.17 / +.16 | +.22 [+.11, +.33] |
| v 1-5 x T 0-1 km | **south 25-55 (9 stations)** | **-.03 / -.08 / -.02** | **+.44 [+.27, +.56]** |
| v 0-1 x T 0-1 km | north 25-55 | +.05 / +.09 / +.08 | +.30 [+.16, +.43] |
| v 0-1 x T 0-1 km | south 25-55 | +.04 / +.03 / +.06 | +.46 [+.24, +.56] |
| u 5-12 x T 1-5 km | north 25-55 | -.16 / -.13 / -.17 | -.14 [-.31, -.01] |
| u 5-12 x T 1-5 km | south 25-55 | -.21 / -.13 / -.20 | -.09 [-.17, +.02] |
| u 5-12 x T 1-5 km | tropics (8 stations) | -.18 / -.23 / -.18 | -.41 [-.57, -.21] |

**What it says**
1. The tie is day-to-day weather, not a shared error of our mean: with each station-season's mean taken out, the balloon values barely move (v 0-1 x T 0-1: north +.28, south +.51).
2. For v 1-5 km the north is about right and the south has no tie. The pooled 25-55 number hides this. It is the same pattern as iss.17 (southern members turn the northern way).
3. The sign is not the whole story: v 0-1 x T 0-1 is weak in **both** hemispheres.
4. The u 5-12 x T 1-5 km part of iss.20 shows no shortfall at 25-55 deg on these files; it does in the tropics. The issue text (members +.10) comes from an older model.

**Guess, not tested.** dr.37 stalled at a third of the gap, and weight 1.0 did no better than .3 (0wy, 0x2). A net that cannot tell the hemispheres apart would stall like that, because one answer has to serve both signs. The dr.37 forecast files are 2022-23, so I computed nothing on them.

**Asked of Main (no GPU time)**
- mr.35 `v10tie`: the target reads only the pooled `v0-1 T0-1` at 25-55 deg (`v3_screen_score.py:247`), so the north alone could pass it. Before the arm is scored, add an advisory line with north and south apart, for `v0-1 T0-1` and `v1-5 T0-1`. Keep the pass rule as registered.
- Reading: if the north closes and the south does not, the loss is not the limit and the hemisphere sign is. If both close, dr.27 is not needed for this.
- D-02: this is a second fault, beside turning, that the smooth sign tanh(lat / 10) might fix. Worth adding to the numbers the user sees; the ruling stays the user's.

**Limits.** 9 southern and 12 northern stations, one period, correlations of band means only. Pooled over cases. No model was trained or changed.
