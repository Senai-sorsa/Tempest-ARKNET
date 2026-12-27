# proactive_007: task_006 part 1: the mr.36 new-station check needs a repair before it runs

written 2026-12-24 21:35; check it before use

# task_006 part 1: Crucible of the mr.36 new-station check

**Answer.** REPAIR before running. 20 stations per belt can tell an excess of 2.0 from 1.4 below 60 degrees, but not poleward of 60. The per-belt rule will most likely FAIL whatever the pairing does, because the b5 values per belt (3.17 / 2.48 / 6.65, task_005, not re-run) are already above any fair limit. "Median over station resamples" must not be compared with a limit that was not resampled the same way.

## Evidence
Source of all numbers unless marked: igra_heights balloons of **2016-18** at the candidate stations. I read no 2019-21 balloon content there, only counts, and no model output. Inline CPU scripts, 4 threads, 400 draws. "Excess" is `ri_excess`: the sum over 5 bands and 2 limits of 10 |log(share/share)|, floor 1e-2 per 1000.

**Stations available** (>= 100 soundings 2019-21, in no dev/b5/t40 case, not locked): 265 / 409 / 71 for <30 / 30-60 / >60. The packet's belts are not the table's belts: `turb_pair.py` splits at 23.5 and 50. 95 of the <30 and 123 of the 30-60 stations fall in another table belt. By 23.5/50 the counts are 170 / 381 / 194.

**Power.** Optimistic: the simulated model knows every station's true shares, and a fault is a uniform shift of all 10 cells. "Pass" = point estimate at or under the perfect model's 95 % point.

| set | belt | perfect median / 95 % | pass at 1.4 | at 2.0 | at 3.0 |
|---|---|---|---|---|---|
| 20 st x 36 cases | <30 | .88 / 1.38 | .27 | .03 | 0 |
| | 30-60 | .84 / 1.40 | .32 | .03 | 0 |
| | >60 | 1.38 / 4.39 | .88 | .84 | .77 |
| 40 st x 36 | <30 | - / 1.05 | .05 | 0 | - |
| | 30-60 | - / .97 | .01 | 0 | - |
| | >60 | - / 2.16 | .79 | .43 | - |
| 20 st x 100 | >60 | - / 1.61 | .40 | .07 | - |

- Poleward of 60 the check has no power because the 12-18 km, Ri < .25 cell holds only about .3-.5 per 1000. Near-zero counts meet the 1e-2 floor and one cell can jump by up to ~4.
- The median of station resamples passes a *perfect* model only .80 / .75 / .91 of the time (nominal .95): resampling adds noise, and an absolute log only goes up.

**Is one member as truth fair?** Only for case noise. It has no balloon-system noise and only as much station-to-station spread as the net has. Real stations differ a lot: 20 random stations against the pool of the others give a median excess of 1.41 / 1.48 / 1.54 (95 % 3.06 / 2.72 / 3.31), balloons against balloons. So a pooled table can fail on the station draw alone.

**Does the set differ from b5?** Yes, in ways that can fake a FAIL.
- Low-Ri share at 1-2 km per 1000, station median, 30-60: US 27, CA 40, JA 12, CH 15, RS 54, KZ 143, IR 216.
- Superadiabatic steps per 1000: RS 11, IR 9, KZ 26, against .3-1.4 for US/CA/JA/GM. That looks like the balloon system, not weather.
- New against b5, superadiabatic station median: 1.75/1.52/1.39 against 1.17/.91/.61. Median station height 53/118/47 m against 82/41/21 m.
- The resolution proxy (share of linear triplets) is only weakly tied to low Ri (rank correlation -.15 to .26).

## Repaired plan
1. Belts at 23.5 and 50, as in the table. 40 stations per belt, at most 4 per country, one seed, list written down first.
2. Bank balloons within 200 km of a **new** station leave the frozen table too (the b5 run did this for b5 stations). Otherwise the table has seen the place.
3. Merge 12-18 km Ri < .25 into Ri < 1 wherever the expected balloon count is under 20. Fix the cell list from 2016-18 balloons, before the look.
4. Point estimate, not the median of resamples. Station resamples only for the range.
5. Two statements, each with its own limit, because one number cannot carry both:
   - **Carries over (the question asked):** excess(repaired) - excess(unrepaired), same cases and draws, station-paired: 95 % range below 0 in every belt, and at least half of the unrepaired excess removed in every belt.
   - **Good enough:** excess(repaired) at or under the 95 % point of *20-station-type draws of balloons against the pool*, recomputed for the actual set and cell list from 2016-18 balloons. My figures for the original set (about 2.7-3.3) show the size; they are not the limit.
   PASS = both, in every belt. Only the first = "carries over, not finished", stays opt-in.
6. Report RS/KZ/IR separately as a reading, never as a reason to change the verdict.

## What could make this wrong
- The power figures assume a uniform shift. A fault in one cell is harder to see, so real power is lower.
- I did not compute the perfect-member limit on repaired members, the table frozen on b5, or the 2019-21 shares at new stations.
- "At least half" is a judgement, not derived. The country link to instruments is an inference from the size of the superadiabatic shares.

## Next step for the row
Write the station list and cell list from 2016-18 balloons, recompute the limit of statement 2 for that list, put both in the row, then bench once. Parts 2-4 follow in the packet answer.
