# proactive_017: Arm E read: it memorises more than C; evidence for ft-no-date-key, base it on E or F

written 2026-12-25 02:19; check it before use

# Arm E, the check promised in task_011 (no new blueprint)

## 1. Answer
The check supports the cause: E has a larger gap between training days and new years than C, 27 points against 15 in Arctic winter.
Keeping the layer loss repairs the tropical layer links and makes the memorising of T aloft stronger. The arm `ft-no-date-key` stands, on the better of E and F.

## 2. Evidence
CRPS of T at 12-18 km against `mr16_s100`, all 4 nets x 4 members, 95 % station ranges, negative = better. "Swapped" = E given the daily indices of another row.

| belt | net | training rows | held-out blocks | new years 2019-21 |
| --- | --- | --- | --- | --- |
| Arctic winter | C | -12.8 [-15.1, -10.2] | -5.2 [-7.8, -3.0] | +2.1 [-0.5, +5.2] |
| Arctic winter | E | -22.3 [-25.1, -19.2] | -0.2 [-3.2, +2.9] | +5.0 [+1.8, +8.6] |
| Arctic winter | E swapped | +10.3 | +9.2 | +16.2 |
| Antarctic winter | C | -8.9 | -1.1 | +7.6 [+3.6, +12.1] |
| Antarctic winter | E | -12.1 [-14.0, -9.6] | +1.0 | +9.3 [+4.4, +14.4] |
| 30-60 deg | C | -5.5 | +2.5 | +1.1 [-0.5, +2.9] |
| 30-60 deg | E | -7.8 [-9.7, -5.9] | +3.4 [+1.6, +5.3] | +2.7 [+0.7, +4.7] |
| tropics | E | -2.7 | -1.6 | -1.4 [-2.6, +0.1] |

- The start net has no such gap in any belt (between -1.6 and +1.2 everywhere).
- Err/spread of E in the Arctic: 1.11 on training rows, 1.35 on blocks, 1.47 on new years. Start net: 1.11 / 1.11 / 1.15.
- Forecast check: I wrote +4 to +10 % for T below q10 at 12-18 km. The score file says +6.25 % [+2.21, +11.02], FAIL (`data/kit/v3/q7/mr33_ftE_lw3_s100_score.log`).
- What E does repair: the tropical layer link at 13-16 km is +.03, C had +.26, balloons -.04 (`mr33_ftE_lw3_s100_tlinks.log`).
- Fewer steps, read from the stored histories (first 2 nets each): held-out loss is lowest at step 2,750 for E, 3,500 for C, 2,750-3,000 for D. After that it rises by about .02 % (C), .06-.07 % (D) and .15-.20 % (E). `keep_last = true` keeps step 4,000. This loss covers all variables, so it does not show when T aloft alone turns.

## 3. What could make it wrong
- With 4 nets pooled the gap of C is 15 points; task_011 gave 21 for net 0. For later comparisons use the pooled numbers: C 15, E 27.
- In Antarctic winter the swap hardly changes E on new years (+9.3 against +10.0). There, place and date may be enough. This is still the most likely way for the arm to fail.
- That the layer loss itself causes the stronger memorising rests on one seed.

## 4. Next experiment
No change to the pass rule. For the closing line, fix the reference now: the Arctic gap of the new arm must be below half the pooled gap of its own parent (E: below 13.5 points; F: half of what I measure when it is done). This replaces the "11 points" from net 0, which I set before the pooled read. If the parent is C-like the bar is stricter, not looser; for E it is 2.5 points looser, so Main may keep 11 if it prefers.
