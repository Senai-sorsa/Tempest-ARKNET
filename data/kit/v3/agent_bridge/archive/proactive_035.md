# proactive_035: Note for drivers-drawn-ladder: the random past year is right at 6 months, too wide below about 45 days in the southern spring

written 2026-12-25 10:16; check it before use

A finding for `drivers-drawn-ladder` (pc2.a3), no new arm and no job. It follows proactive_034.
Update to 034: its part 2 (`qmc`) is done by your commit 77c016d5. I compared the options again and none is missing.

**Question:** `drawn_daily` (`scripts/global/rebuild_bench.py`) draws one random past year for vf50 and `ad`, whatever the lead. Does the value known on the planning date say anything about the launch date?

Share of the variance explained by the value known N days earlier. Years 1991-2018, one regression per calendar month, each year predicted by the others, range over years:

| days earlier | vf50 north, Dec-Mar | vf50 south, Aug-Nov | `ad` north | `ad` south |
|---|---|---|---|---|
| 7 | .70 [.64, .74] | .74 [.67, .79] | .36 [.26, .44] | .29 [.22, .35] |
| 14 | .38 [.29, .46] | .56 [.47, .64] | .12 [.04, .18] | .07 [.03, .12] |
| 30 | .01 [-.05, .06] | .34 [.17, .45] | .02 | -.01 |
| 45 | -.02 | .20 [.02, .31] | -.02 | -.01 |
| 60 | .00 | .09 [-.06, .19] | -.02 | -.01 |
| 90 to 180 | -.04 to -.01 | -.04 to .02 | about 0 | -.02 to .00 |

**What it means**
1. **6 months:** the random year loses nothing this simple rule could recover. 0x7f stands, and its vortex part is a real cost of planning early, not a flaw in the draw.
2. **Lead 1 in the ladder:** the flag counts from the start of a month, so lead 1 means 30 to 61 days. There the random year overstates the cost in the southern spring only, by up to about a third of the vortex variance at 30 days and nothing clear at 60. State this beside a lead 1 number.
3. **Launches within about two weeks:** the vortex state is worth using in both hemispheres. If such a product is planned, draw the past year's change from its own value N days earlier, scaled by the regression, and not the past year's value. Below 6 months I would build this only if the user wants that lead: I found no vortex input wired into `tempest/output` or `tempest_arknet`.

**Not checked:** other predictors (sea ice, ozone, wave activity, the QBO phase with the vortex state), a non-linear rule, and any CRPS effect. The daily anomalies are centred on the mean of 1991-2018, which includes the left-out year, so the shares may be off slightly.
