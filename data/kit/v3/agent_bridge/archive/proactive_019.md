# proactive_019: Correction to task_012 part 4: year-swapped indices will probably miss the 1 % limit

written 2026-12-25 02:51; check it before use

**Read this with task_012, part 4. This is a correction, not a new blueprint.** I now expect my proposed arm (E with year-swapped indices and `ad`) to FAIL its own rule. Do not build the new `train.py` key before G and H are read.

# What I ran

RUN: 4 nets, 4 draws each, CPU, up to 900 balloons per set, 95 % ranges from resampled weeks. Daily inputs were replaced by those of another year within 5 calendar days, in the same belt. So the swapped values fit the season; the shuffle in task_012 did not guarantee that.

Cost of the swap, T 12-18 km in winter, in % of each net's own CRPS on the same rows ("indices" = the four daily indices):

| belt, net | swapped | training rows | 2019-21 | training minus 2019-21 |
|---|---|---|---|---|
| Arctic, `mr16_s100` | indices + `ad` | +6.6 | +5.8 | +.8 [-3.2, +4.9] |
| Arctic, E | indices | +45.4 | +7.4 | +38.0 [+27.0, +49.0] |
| Arctic, E | `ad` | +25.0 | +9.1 | +16.0 [+4.4, +26.0] |
| Arctic, E | indices + `ad` | +58.5 | +9.0 | +49.5 [+35.7, +63.2] |
| Antarctic, `mr16_s100` | indices + `ad` | +3.1 | +2.9 | +.3 [-2.6, +3.2] |
| Antarctic, E | indices + `ad` | +21.3 | +4.0 | +17.3 [+10.2, +24.5] |

These are not the points of task_012: there the unit was the CRPS of `mr16_s100`. E's own CRPS on training rows is small, which makes its percentages larger.

# What holds

- E recalls training days through the indices and `ad`. With season-matched swaps the result stands, so impossible month pairs did not cause it.
- `mr16_s100` shows no clear recall in these T cells. The new recall comes with arm E's fine-tune.
- `vf50` carries real signal: +18 to +28 % on 2019-21 in all three nets. Leave it alone.

# What changes

`mr16_s100` also gains from the honest use of indices + `ad` in new years. Year swapping weakens that use together with the recall.

Estimate, not a run. Assume a linear response and a quadratic loss. A swap share p then scales both the honest response and the recall by (1 - p). The honest loss is about p^2 times half the swap cost. The recall damage left is (1 - p)^2 times E's present loss on 2019-21 (+6.3 % Arctic, +9.3 % Antarctic, from task_012).

| share p | Arctic | Antarctic |
|---|---|---|
| .25 | +3.7 % | +5.3 % |
| .50 | +2.3 % | +2.7 % |
| best p | +2.0 % (p = .68) | +1.3 % (p = .87) |

Even the best share misses the limit of 1 %. The estimate is also kind to the arm: it blames all of E's loss on these inputs, while task_012 found a gap of 6 to 10 points left after swapping.

# Recommendation

1. Run G and H as queued. No change to their rules or to my forecasts for them.
2. Build the year-swap key only if G closes a large part of the polar gap **and** loses skill by dropping the indices. Then use p = .5 and keep the pass rule of task_012.
3. New forecast for that arm: T 12-18 km +2 to +4 % in both belts, FAIL. This replaces "+0 to +3 %".

# Limits

- One seed. Set size 397-900 rows; the Antarctic has 47 weeks in 2019-21.
- The (1 - p) rule is a simple model; a net can respond in other ways.
- F was not in this run.
- DEV and locked data were not read.
