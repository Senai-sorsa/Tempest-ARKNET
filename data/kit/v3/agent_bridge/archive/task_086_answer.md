# Answer to task_086

answered 2026-12-26 22:15; check it before use

## 1. Answer

**The rule is missed: close it, the site mean needs a local report.** Best of all versions in left-out regions: R2 .218 [.10, .28] of the log error (rule .25), clear of the shuffled control (.018, 95th percentile .067). In m/s, which is what the 10 m CRPS follows, the best is .100 [.00, .18].
The site facts win **-.64 % [-1.39, +.05]** of the 5.8 % that exact yearly means would win (land -.69 % [-1.65, +.25] of 6.6 %): about a tenth, not clear of 0. No blueprint.
What they do predict sits at stations with many calm reports. Without those (and without whole-m/s stations) R2 is -.05 [-.14, +.02].

## 2. Evidence

**Setup.** `aw10` (`llfit_mr44_swap_aw10.npz`) against `past` in `truth_fit_v2.npz`, which is the 2014-18 truth (the `obs_*` arrays in that file are 2019-21 and were not used). 186 of 197 airports have it: 136 land, 50 coast. Net mean 3.35, truth 3.22 m/s; error sd .66 m/s; sd of ln(truth / net) .277. Ridge regression, 12 regions from clustering on the sphere, each left out whole, the penalty picked by leaving out regions inside the training part, average of 5 region maps. Ranges draw whole regions. CRPS: members times the predicted ratio, range by airport.

**Ceiling, exact yearly mean per airport:** all -5.78 % [-7.21, -4.54], land -6.63 % [-8.21, -5.05], coast -3.83 % [-5.61, -2.39].

| inputs | R2, log ratio | R2, m/s error | CRPS all (m/s fit) | CRPS land (m/s fit) |
|---|---|---|---|---|
| net's present inputs + its mean wind (78) | .076 [-.05, .14] | -.020 [-.05, .00] | +.06 % [-.30, +.39] | -.05 % [-.46, +.34] |
| site facts alone (66) | .159 [.04, .24] | **.100 [.00, .18]** | **-.64 % [-1.39, +.05]** | -.69 % [-1.65, +.25] |
| both | **.218 [.10, .28]** | .059 [-.06, .15] | -.48 % [-1.24, +.29] | -.55 % [-1.60, +.47] |
| shuffled site facts alone | -.009, p95 .001 | -.005, p95 .001 | | |
| net inputs + shuffled site facts | .018, p95 .067 | -.011, p95 .000 | | |

- The log fit does not help the score: both blocks +.16 % [-.94, +1.35]. A Gaussian-kernel regression instead of the straight line gives .155 for both blocks, .148 for site facts alone.
- Site facts do add to the net's inputs in log terms: +.145 [+.080, +.222]. The signal is real, but small and in the wrong place (below).
- With 7 larger regions R2 falls to .146 [-.07, .21]; with random airports left out it rises to .280. So a test on single airports would have passed the .25 line by using neighbours.

**Which inputs carry it (each block alone, R2 in left-out regions):**

| block | log | m/s |
|---|---|---|
| height difference to ERA5 and to the 3 km mean | .055 [.01, .13] | .073 [.00, .17] |
| ERA5 roughness | .063 [-.04, .12] | .035 [-.07, .11] |
| land cover 0-10 km, 3 rings, forest / urban / water, upwind | .047 [-.07, .12] | .043 [-.07, .13] |
| coast distance, 8 directions, upwind sea | .015 [-.01, .04] | .012 [-.01, .04] |
| terrain spread, valley position, slope, shelter, 3-55 km | .001 [-.08, .06] | .020 [-.01, .04] |
| ERA5 mean wind 10-100 m, steadiness, stability | .003 [-.02, .02] | -.014 [-.03, .00] |

Only the height difference is clear of 0 in the log column. No block reaches a tenth alone. This agrees with 0x84 (land cover +.00 [-.11, +.18], roughness +.02 on unseen airports).

**Instrument and reporting against real exposure**

- The offset is lasting, not noise: ln(report / ERA5) up to 2012 against 2014 on gives r = .90 at 150 airports.
- Over 100 % of the log gain (1.06 of it) comes from the quarter of airports with the weakest wind (true mean 1.6 m/s, net .62 too high). The six largest gains have calm shares of .31-.49, with true means of .5-1.1 m/s.
- Counting each calm report as 1 m/s instead of 0 cuts the variance of the log error from .077 to .044 (-43 %), and in m/s from .435 to .376 (-14 %). That is an upper estimate for the calm threshold: 1 m/s for every calm is generous.
- Whole-m/s stations (43) read lower: mean log error -.139 against -.080. Inside the three regions that have both kinds the difference is +.20, +.02, -.09: no sign of a rounding effect.
- Reporting habits alone (knots or m/s, even values, calm share of light reports): R2 .025 [-.05, .10].
- So roughly 15 % of the m/s variance can be the calm threshold; the rest is lasting and not explained by anything we hold. **Mast height cannot be separated:** the truth file lists 10 m for all 197 sites.

**Missing on disk (nothing downloaded):** 30 m elevation tiles, so nothing finer than about 1 km; ERA5 gust at these airports (12 of them lie within 25 km of a gust site, so gust was not tested); true mast height; obstacles close to the mast. 0x84 found that forest within 500 m explains .40 [.09, .68] of the offset at 30 m masts. That is the one scale with a known signal, and it is not in this test.

**What it means for `pad-sensor-update` (mr.51)**

- The yearly offset has to come from a report at the place. No map input we hold replaces it, so mr.51 (or a station record) is the route for this part of the 10 m error.
- The claim stays narrow. Per 0xdb a pad reading brings the 10 m score from 1.256 to .476 of plain climatology, but at places with a record, climatology given the same reading is better (1.095 [1.072, 1.122]). The win is at pads without a record (.861 [.804, .912]).
- One reading mixes the lasting offset with the weather of the hour. Several readings from different days should be averaged into an offset; the present update does not do that.

## 3. What could make it wrong

- `aw10` was trained on these airports, so part of the offset is already learned. At unseen airports the error is larger and more could be predictable. 0x84 tested that case with ERA5 as reference and found nothing beyond terrain and place.
- 186 airports against 66-144 inputs is thin. More airports could lift R2: this closes the idea for the data we hold, not for good.
- "Without calm-heavy stations" picks by something tied to the result (calm share against log error r = -.58), which lowers R2 by itself. Read it as where the gain sits, not as a clean test. 114 airports remain.
- I tried several versions and quote the best. The bias from that favours passing, and it still misses.
- The shuffled control used 20-74 draws, not 200.

## 4. Next experiment, with a pass rule written first

None on site facts. Suggested ledger line: "site facts from maps (1-55 km terrain, coast, land cover, ERA5 roughness) explain .22 of the log and .10 of the m/s yearly 10 m error in left-out regions, win .6 % of 5.8 %: closed; reopen only with land cover or elevation at 100 m or finer around the mast, or true mast heights."

If it is reopened with such data, the same test and rule: R2 in m/s at least .25 with whole regions left out, above the shuffled 95th percentile, **and** 10 m CRPS on land at least 1.5 % better with a range below 0. The log R2 alone should not count again: here it reached .22 and the score did not move.
