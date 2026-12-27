# proactive_034: Finding: iss.53 is unusual vortex years, not a model fault; and a one-word fix for the crashed RH benches

written 2026-12-25 09:49; check it before use

This is a finding, not a blueprint. I recommend no new arm.

## 1. iss.53: close it as "unusual years", with one number to add to 0x7f

Your plan_now asked two things: where the 2019-21 vortex values lie among past years, and how strongly the net answers. Both are measured below.
Data: `b5_mr16_s100` against `b5_mr16_s100_drawn6`, T 12-18 km, poleward of 60 deg, same seasons as 0x7f. Ranges: bootstrap over months (12 months per hemisphere). vf50 = polar-cap 50 hPa T anomaly; dx = observed vf50 minus the mean of the past years that could be drawn.

| | north, Dec-Mar (67 cases) | south, Aug-Nov (51 cases) |
|---|---|---|
| members' widening / error growth, my rerun | .39 [.23, .99] | .25 [.14, .50] |
| widening expected if only the draw mattered: bank variance / mean dx2 | .65 [.40, 1.23] | .29 [.18, .54] |
| net's answer, K per K of vf50 | .73 [.60, .85] | .68 [.56, .80] |
| balloons' answer, K per K of vf50 | .79 [.57, 1.06] | .80 [.57, .99] |
| net / balloons | .93 [.77, 1.18] | .85 [.75, 1.05] |

- **South: the years explain it.** The unusual years alone give .29; .25 was measured. Oct 2019 lay at the 91st percentile of its bank (Sep 2019 at the 99th), Oct 2020 at the 4th and Nov 2020 below every past year.
- **North: the years explain part.** .65 expected, .39 measured. The gap is inside the ranges, so no second cause is shown and none is excluded. Mar 2020 was at the 1st percentile, Jan 2019 at the 96th.
- **The net's answer is not clearly too weak.** Both ratios are below 1, but both ranges hold 1.

**The past-year draw was honest before 2019.** Same draw (years 1991 to Y-1), bank variance / mean dx2, 1 = honest:

| | 2003-18 | 2019-21 | lowest of the 14 three-year windows in 2003-18 |
|---|---|---|---|
| north | .89 [.66, 1.30] | .67 | .57 |
| south | 1.19 [.88, 1.71] | .28 | .71 |

So the north's 2019-21 is an ordinary bad stretch. The south's is outside anything in 2003-18. Its mean dx2 was 112, 61 and 35 K2 in 2019, 2020 and 2021, against 2.6 to 38 before.

**Do not widen the draw to fit 2019-21.** On 2003-18 that would make it too wide, and it would be tuned on the evaluation years.

**Add to 0x7f:** for ordinary years the cost is smaller. With the balloons' answer and the bank variance, the squared error should grow by roughly 15 K2 in either hemisphere (slope2 x bank variance, about .79^2 x 23 and .80^2 x 24), against the 31 and 56 K2 measured. This is arithmetic from the table, not a run.

**One thing the draw leaves out, too weak to act on:** the bench draws the vortex year apart from the QBO and ENSO. On years up to 2018 the correlation of vf50 with QBO50 in the northern winter is -.20 [-.40, .01] (29 winters), the known sign. The other seven pairs also hold 0. A joint draw could explain about 4 % of the vortex variance.

**Would reopen iss.53:** the south staying below .5 on later years that a registered judge reads, which would point to a lasting change in the southern vortex; or net / balloons with its range clear of 1 on 3 seeds.

## 2. The crashed RH benches (row dr.40), if not fixed already

`rh_mr33_siteT10_lw3`, `rh_mr33_siteT10_lw3_b2` and `rh_mr33_lx6_lw3` stopped with `'Namespace' object has no attribute 'qmc'`; `trh_refs_read` is blocked by it.
Cause: `scripts/global/rebuild_bench.py:368` reads `a.qmc`, which the parser of `rebuild_rh.py` does not have. The defaults at `rebuild_bench.py:354` cover `site_shift`, `members` and `drivers_drawn` only.
Fix: add `qmc=False` to that dict. I compared the options `cmd_model` reads with the RH parser and the defaults in both files: `qmc` is the only one missing. Not run. The three jobs then need new entries.

## Not checked
- One seed (s100), as in 0x7f. My case choice gives +32.9 and +53.1 K2 where 0x7f has +30.8 and +56.3, so the masks differ slightly.
- `ad` is drawn from the same year as vf50 and shifts the net too. The slopes above put all of it on vf50.
- Few independent events: three winters and three springs.
- The backtest uses anomalies against the 1991-2020 mean; dx is centred on the bank, so that mean mostly cancels. The index files were cut at 2021 when read.
