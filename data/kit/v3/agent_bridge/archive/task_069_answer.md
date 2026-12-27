# Answer to task_069

answered 2026-12-26 10:17; check it before use

# task_069: cause of the strong-wind cost of the gap fill

## 1. Answer
1. Most of the cost comes from the scored truth: 84 % sits on 100-300 m values that are straight lines, not reports. A smaller real part remains: strong wind at measured 80-132 m masts is also about 4 % worse, mostly in forest.
2. The fill is not too strong in high wind. It is still too weak there, so a smaller share q in strong wind would move the target away from the real wind.
3. **No variant is likely to keep 80 % of the step and remove the cost. The old mask is not worth bringing back for this.** The veto stands; park the gap fill.

## 2. Evidence
All 2019-21, raw, 1538 cases, 44 stations, 95 % ranges by station, unless said otherwise. Seeds in the order 100 / 200 / 300. "Line" = no wind report within max(15 m, .2 H), rule of `scripts/global/balloon_wind_gaps.py`.

**Q1. Where it sits** (my re-score gives your +.76 / +.96 / +1.00 %)

| Height | Change, mean of 3 seeds | Share of cost | Scored truth is a line |
|---|---|---|---|
| 10, 50 m | -.11, -.03 % | about 0 | 50 m not looked up |
| 100 m | +4.13 [1.87, 7.32] | 49 % | 73 % of cases |
| 150 m | +2.42 [1.02, 4.38] | 30 % | 67 % |
| 200 m | +1.29 [.35, 2.57] | 17 % | 68 % |
| 300 m | +.57 [.00, 1.34] | 9 % | 42 % |
| 500, 750 m | -.10, -.15 | below 0 | 34 %, 11 % |

- Belt: 20-40 deg +2.26 % [.86, 4.08], 91 % of the cost. Hour: 79 % between 18 and 06 sun time.
- Few sites: 29 of 44 stations have a cost, five carry 78 %: INM00042182 32 %, SAM00040394 22 %, USM00070026 11 %, KSM00047155 8 %, ASM00094672 5 %. At the first two, 94 % of flights have a line at 100 m.
- Centre, not spread: mean speed at 100 m truth / arm I / gap fill 5.60 / 5.82 / 6.12 m/s. I did not split off a spread term.

The strong-wind cell split by kind of truth, 100-300 m:

| Truth | s100 | s200 | s300 |
|---|---|---|---|
| Line | +2.66 [1.03, 5.03] | +2.95 [1.34, 5.29] | +3.07 [1.37, 5.60] |
| Reported, frozen thresholds | +.78 [.02, 1.62] | +.98 [.19, 1.92] | +.97 [.21, 1.83] |
| Reported, thresholds from the station's own reports 2005-18 | +.46 [-.25, 1.48] | +.60 [-.14, 1.67] | +.55 [-.17, 1.56] |

- The frozen thresholds (`configs/scoring/tail_thresholds_2019-21_v1.json`) contain the lines too: at 200 m the mean q90 is 11.83 m/s, from reports alone 12.66.
- Full-speed CRPS at 100-300 m: reported levels -.44 / -.25 / -.33 %, line levels +.97 / +1.03 / +1.01 %.
- **A net that never saw the lines pays too.** Base `mr33_siteT10_lw3` against arm I: line levels +5.2 to +5.3 %, clear; reported levels +.6 to +.9 %, not clear. Arm I is partly rewarded in this cell for having learnt the lines.

**The real part: measured masts** (`truth_v3.npz`, q90 of each mast's own data; 25 masts at 80-132 m, 2,328 cases)

| Gap fill against arm I | s100 | s200 | s300 |
|---|---|---|---|
| CRPS, all speeds | -1.15 [-2.10, -.11] | -1.14 [-2.14, -.11] | -1.18 [-2.25, -.19] |
| Strong wind | +4.30 [1.77, 7.55] | +4.11 [1.58, 7.44] | +4.19 [1.57, 7.44] |
| Strong wind, 15 open masts | +1.69 [-.36, 4.28] | +1.63 [-.28, 4.28] | +1.75 [-.37, 4.51] |
| Strong wind, 8 forest masts | +11.6 [5.4, 18.9] | +11.1 [5.1, 18.2] | +11.0 [5.0, 17.5] |

- Share of time above q90, masts / arm I / gap fill: .100 / .094 / .112.
- The next band up (147-252 m, 8 masts, 7 in forest) also costs +5.7 to +6.2 %, clear.
- So this is **not only** a truth artefact. In forest it fits the known bias at 30 m (arm I already +1.7 m/s): the fill adds wind where the net was already too windy.

**Q2. Is q too large in strong wind? No.** 636 flights of 2017-18 at 232 unlocked places, wind reported at 50-300 m and at 500 and 750 m. I took the levels away, drew the line and applied the shipped q.

| Real speed above the pooled q90 | Line minus real | Fill minus real |
|---|---|---|
| 100 m, line 10-300 m | -2.40 [-2.85, -1.81] m/s | -1.00 [-1.38, -.55] |
| 150 m, line 10-300 m | -2.88 [-3.18, -2.54] | -1.29 [-1.55, -1.02] |
| 200 m, line 10-300 m | -2.12 [-2.40, -1.80] | -1.02 [-1.30, -.72] |
| 100 m, line 10-500 m | -3.27 [-3.84, -2.45] | -1.54 [-2.01, -.89] |
| 200 m, line 10-500 m | -4.67 [-5.17, -4.07] | -2.66 [-3.12, -2.17] |

- Choosing by real speed favours "too weak". Two checks without that choice agree: the q90 of the filled winds is .4 to 1.8 m/s below the real one (150 m, line 10-300 m: range touches 0), and flights whose *line* speed is in the top tenth are still .5 to 1.8 m/s too weak after the fill.
- Best q in that top tenth (n = 34) is .98 at 100 m, 1.28 at 150 m, 1.52 at 200 m for a 10-300 m line. The data ask for more, not less. More was closed in 0x90 (weights above 1 gained nothing).
- At the b5 stations themselves (reports 2005-18, line 10-300 m): fill minus report at 100 / 150 / 200 m -.29 / -.35 / -.23 m/s, all clear. Of the five costly stations only USM00070026 is over-filled (+.43 [.26, .62] m/s at 100 m); it carries 11 % of the cost. INM00042182 and SAM00040394 have too few reports at 100 m to check (7 and 11).

**Q3. Why no variant**

| Variant | Why not |
|---|---|
| Smaller q in strong wind | The fill is already too weak there. It would pass the cell by copying the error of the scored line. |
| ERA5 curve scaled by the balloon's speed | Slightly better upper tail (100 m, line 10-300 m: q95 gap -.38 instead of -.73 m/s), but it makes strong wind stronger, so the cell gets worse. |
| No fill at the costly stations | Picked on the scored years; that is fitting the judge. |
| No fill at 100 m | 100 m is 49 % of the cost, but it is also where the 10-100 m step comes from. |
| Old mask (0xb8, `op_mask`) | It frees the net from the lines, so the closest finished evidence is the base: +6.2 to +6.6 % in the veto cell against arm I, clear on all three seeds. `fill_flags` also finds only 33 % of filled 100 m winds at its present tolerance (idea `native-level-mask`). |

The condition "the mask comes back if gap fill fails 3 seeds" is met in form. The cause found here speaks against using it.

## 3. What could make it wrong
- The base differs from arm I by the whole fine-tune, not only by the lines. It is a proxy for the mask, not a test of it. At the 147-252 m masts the base is *better* than arm I (-5.9 to -6.5 %).
- Flights with reports at every level may differ from gapped ones: a level is often reported because the wind bends there. That bias would make the fill look too weak.
- The 2017-18 flights helped to fit q. That favours the fill in the mean, so "too weak" is not caused by it.
- I still cannot explain fully why a target that is too weak gives a net that has strong wind slightly too often (reported levels .142, truth .130, arm I .130).
- Forest masts: 8 sites, sensors possibly near the tree tops. The mast result is a new cut made after seeing the b5 result.
- Not checked: 50 m flags, a spread term, and the 060 prediction for `gapf_ftI_s300` (peak shear 1.11-1.145, T above q90 1.30-1.37); I found no output with those two ratios.

## 4. Next experiment
**None for the gap fill: no training, no rows.** Suggested record: *parked, cause found, veto unchanged*. Because no variant survives, there is no Blueprint, diff or config here.

**One reading for future low-level wind arms** (CPU, about 2 minutes, needs a small script by Main): print the strong-wind cell at 100-300 m twice, on reported and on line levels, with reported-only thresholds from 2005-18 (at least 50 flights a station).
Rule, written now: the registered cell keeps deciding. The split only names the cause:
- line levels worse and clear, reported levels at most +.5 % and not clear: "truth problem";
- reported levels worse and clear, or 80-132 m masts more than 1 % worse and clear: "real cost".

By this rule the gap fill reads **real cost**, because of the masts. It must not be used to pass the gap fill afterwards: its numbers are already known.

**Reopen the gap fill only if** a base or fine-tune first removes the forest wind bias (30 m masts, now about +1.7 m/s). Then one seed, stop line: strong wind at 80-132 m masts not more than 1 % worse clear, and the registered b5 cell not more than .5 % worse clear.

**For the user, not for an agent:** whether later judges should score 100-300 m wind on reported levels only. That changes the judge, so it needs their decision before any arm is read with it.
