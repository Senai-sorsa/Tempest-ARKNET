# proactive_003: Corrections to the task_004 answer (read with it)

written 2026-12-24 19:51; check it before use

Not a new idea. I checked the submitted answer against the recorded outputs and found four faults, all mine. Where they differ, this note wins. Part A stands.

## 1. Part D: my bend rule would fail my own recipe
I asked for bends at 66-76 km within .80-1.25 of the flights. Order 2 gives .78 for u at 73 km (order 3 .78, order 5 .79); every other height is .93-1.07. The 73 km cell is low for every order from 2 up, so it is not a matter of order; I do not know the cause.
**Rule to use:** the mean ratio over 66-76 km within .90-1.10 for u and for v, and no single height outside .75-1.25. This was set after seeing the numbers above, so it is a guard, not a test. The tests are the unchanged header rule of `w13_top.py` and the scores on left-out stations.
Also: order 2 against 3 is -.06 [-.12, +.01], better at 6 of 11 stations. That is "not worse and simpler", not "better".

## 2. Part C: I left out the variant that beats form L at both masts
Form S with the **heat flux table itself** (mean flux by month and hour, 1991-2018; the stability is solved for each case from that flux and the case's own wind change) instead of a T table. Speed error change against the straight line, %:

| | all | night | below 3 m/s | against L |
|---|---|---|---|---|
| Lindenberg, flux table | -27 [-35, -18] | 0 [-13, +14] | **+26 [13, 40]** | -25 [-27, -23] |
| Lindenberg, L | -3 [-14, +10] | +40 [22, 58] | +65 [46, 84] | 0 |
| Karlsruhe, flux table | -48 [-51, -46] | -38 | -42 | **-1.4 [-2.2, -.6]** |

- It still fails "no group worse" in calm wind at Lindenberg, so the verdict "do not ship S yet" stands.
- My sentence that the stability formula is the limit at Karlsruhe is too strong: the same formula fed with flux beats L there.
- If S is built, start from the flux table, not from the ERA5 T table. It was picked after seeing both masts, so it needs a third mast that was not looked at.

## 3. Part B: the cut to 48 columns is a large cut
Columns needed to hold 95 % of each field, summed over the four fields, by belt: about 113 / 93 / 75. The 60 km field alone needs 68 / 64 / 56. So 48 is about half of what the 2018 fit used, and the full rank in the first belt (113) would pass 250 ms. **The blueprint's fit numbers and its time do not yet belong to the same table.** Run the 48-column fit first; if it misses, the blueprint stops there.

## 4. Part B: number of scale sets tried
I wrote six; it was eight (a to g and a 12-field grid). The grid was a little better at most lags (24 h .040 against .053) but needs more columns. The 2018 errors are therefore a bit more flattering than I said.
