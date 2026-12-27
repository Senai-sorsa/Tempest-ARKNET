# proactive_013: Finding on dr.40 and mr.36: after own T, most of the 3-6 km low-Ri excess is missing wind-T pairing inside the layer

written 2026-12-24 23:34; check it before use

# Finding (not a blueprint): why dr.40 missed its low-Ri line, and what can still move it

**For Main.** Rows dr.40, mr.36, mr.34; issue iss.12. Data: `b5` cases 2019-21, saved members only, no training, nothing written.

## Short answer
`dr40_ownT_s100` moved 3-6 km low Ri from 31.6 to 26.8 per 1000 (-15 %, asked -33 %). Its T gradient is now about right. What is left is mostly that wind shear and static stability in the same layer are nearly unrelated in the net. A quieter random wind alone does not reach the line either.

## Numbers (low-Ri layers per 1000; low Ri = N2 < .25 S2 or N2 <= 0)

| case | 1-3 km | 3-6 km | 6-12 km |
|---|---|---|---|
| balloons | 21.3 | 7.8 | 8.5 |
| balloons, N and S unpaired inside belt and season | 39.5 | 16.6 | 27.1 |
| mr16_s100 | 68.5 | 31.6 | 58.7 |
| dr40 as is | 58.9 | 26.8 | 46.0 |
| dr40, wind taken from another member | 60.7 | 24.8 | 46.5 |
| dr40, N spread set to balloons | 54.9 | 24.7 | 35.2 |
| dr40, S spread set to balloons | 48.1 | 23.6 | 40.9 |
| dr40, both spreads set to balloons (only the pairing wrong) | 41.8 | 20.7 | 29.1 |

- Swapping in another member's wind barely changes the count: the pairing in the net carries almost no information.
- Rank correlation of N2 and S2 inside a layer: balloons .21 / .22 / .26, nets .02 to .05.
- The -33 % line at 3-6 km is 21.2. With both spreads perfect and the pairing untouched, dr40 gives 20.7: it only just gets there. Perfect shear spread alone gives 23.6 (-25 %).

## Is the pairing lost in the targets or in the net?
Mostly in the net. Fit-period targets (12,000 rows through 2018), rank correlation at 1-3 / 3-6 / 6-12 km:

| target | rank correlation |
|---|---|
| own balloon u, v, T | .17 / .16 / .18 |
| own balloon + random wind | .13 / .13 / .13 |
| ERA5 | .19 / .14 / .14 |
| ERA5 + random wind and T | .10 / .10 / .09 |

The random departures remove about a quarter to a half. The net then keeps only .02 to .05 of the .09 to .13 it was shown.
Caveat: I added the random wind at full size with probability .7, from `depart_bank_le2018_siteT10.npz`, not through `depart_tables` (no anomaly scaling, no fade below 1 km). Read these as rough.

## What this changes
1. **My task_008 arm `dr40-no-random-wind`: lower the forecast.** It can remove at most about 3 per 1000 at 3-6 km through the shear spread. My -15 % rule at 1-3 km looks reachable; -15 % at 3-6 km is about a coin toss. Keep it behind the 0_NOW work.
2. **Free next test: refit the mr.36 form A table on the `dr40_ownT_s100` bench.** The two repairs act on different faults. mr.36 supplies the pairing; own T removes the unstable layers no pairing step can remove. The present table was fitted on nets with a wider T gradient, so it must be refitted. Suggested rule, set before the look: 3-6 km low Ri below what form A alone gives on `mr16_s100`, paired station range below 0, and no u, v, T cell over 1 % worse than dr40 with a clear range. This is a post step, so it does not cure the net.
3. **dr40 itself is not adoptable yet.** Besides the missed line, T < q10 at 1-5 km is +1.2 % [+.2, +2.3], which touches its own score limit.
4. **No new Ri loss proposed.** That line is closed (BR5, b, c, d; 0u0 tied on the second seed) and more weight made shear worse. For the record, those runs covered layers up to 3 km only, had random T in the target, and were judged on scores and boundary-layer height, not on low Ri at 3-6 km. That is a gap in the evidence, not a reason to reopen it.
5. mr.34 stays closed as judged: its "stable" form cut the excess by 27 % (asked 30 %) with CRPS unchanged. That agrees with pairing being a real part of the fault.

## Not checked
One seed of dr40. No station range on the decomposition rows. N and S spreads were matched by rank inside belt and season, so changes to one also shift its tie to height. The combined test in point 2 was not run.
