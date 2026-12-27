# Answer to task_037

answered 2026-12-25 19:42; check it before use

# task_037: iss.07, iss.14, iss.40, iss.39

## 1. Answer
- **iss.07: close** (cured below 60 degrees on both arm I seeds; a small polar rest). **iss.14: KILL as a fine-tune row filter;** WAIT for ftK on the part above 15.5 km.
- **iss.40: reword.** Gusts at 10 m and daytime vertical wind already have tests; open are 0-200 m, night, rain, lightning. Truth sets and a rule are below.
- **iss.39: rule written below** (90 km belt inside the box). No blueprint: none of the four supports one today.

## 2. Evidence

### iss.07, T see-saw 5-10 against 12.5-17 km
b5, 2019-21, 1,538 launches. "Truth" is the correlation of balloon minus ensemble mean, the member link is about the same mean.

| belt | members s100 / s200 | truth about s100 / s200 | launches |
|---|---|---|---|
| < 30 | -.645 / -.643 | -.673 / -.672 | 423 |
| 30-60 | -.687 / -.685 | -.740 / -.738 | 334 |
| > 60 | -.035 / -.024 | -.171 / -.163 | 254 |

p18 error over spread (1 = right, below 1 = too wide), s100, station bootstrap:

| net | < 30 | 30-60 | > 60 |
|---|---|---|---|
| start net `mr16_s100` | .503 [.45, .54] | .557 [.49, .63] | 1.031 [.86, 1.19] |
| base `mr33_siteT10_lw3` | .925 [.84, 1.01] | .890 [.82, 1.00] | 1.110 [.96, 1.26] |
| arm I s100 | .910 [.82, .98] | .872 [.80, .98] | 1.069 [.92, 1.23] |

- The start net had link +.149 / -.105 / +.048. The **base** cured it (-.625 / -.680 / -.005); the fine-tune only kept it.
- Best gain left: about 9-13 % of p18 spread below 60 degrees. Not a gate cell. Verdict: **close**. Do not open mr.66 for this reason.

### iss.14, sparse older soundings
Random 220,000 of 677,132 unlocked rows, 1991-2018, `balloon_pairs.npz`. Wind-step mean square against 2011-18 at the same stations [95 %, stations resampled]:

| band km | u 1991-2000 | u 2001-10 | v 1991-2000 | v 2001-10 |
|---|---|---|---|---|
| 1-5 | .86 [.81, .91] | 1.12 [1.02, 1.23] | .81 [.77, .86] | 1.07 [.99, 1.15] |
| 5-11 | 1.01 [.94, 1.09] | 1.05 [1.01, 1.11] | .90 [.86, .95] | .99 [.95, 1.03] |
| 11-15.5 | .76 [.72, .82] | .89 [.86, .93] | .64 [.61, .68] | .85 [.82, .88] |
| 15.5-18 | .62 [.58, .67] | .87 [.84, .91] | .47 [.44, .52] | .80 [.77, .84] |

- It is not climate: divided by the same ratio in ERA5, 15.5-18 km is still .67 (u) and .55 (v).
- Tail, fourth moment over squared second, 1991-2000 / 2001-10 / 2011-18: u 5-11 km 54 / 27 / 11; v 15.5-18 km 49 / 12 / 5. At 1-5 km a few outliers rule the figure (u 42 / 205 / 47), so do not use that band.
- Reported wind levels per km, 850-100 hPa, from raw IGRA text (30 stations read, 126 station-years matched): median .43 / 1.17 / 1.46 by period. Straight-line share .164 below 1 per km, .107 at 1-1.5, .085 at 1.5-2.5. Rank correlation of share and levels only -.38, so the share is a weak proxy.
- **`--wind-qc` and true tops do not touch it.** Wind-qc acts on 10 m winds only (`build_balloon_ft.py:143-161`); true tops act above the sounding's top. The fault lies between reported levels.

**Dropping the worst tenth** (station-years by straight share, mean year 2002): costs 7.7 / 10.8 / 12.3 % of rows below 30 / 30-60 / above 60, and 11 stations lose every row. It raises pool step variance by 3.1-3.5 % at 1-11 km and 2.0-2.3 % at 15.5-18 km.

**Members against truth**, step variance on b5 (1 = right):

| net | u 1-5 / 5-11 / 11-15.5 / 15.5-18 | v same |
|---|---|---|
| base | .99 / 1.03 / .93 / .81 | .97 / 1.08 / 1.01 / .82 |
| arm I s100 | 1.24 / 1.14 / 1.12 / .83 | 1.21 / 1.13 / 1.16 / .81 |
| arm I s200 | 1.24 / 1.14 / 1.12 / .82 | 1.21 / 1.13 / 1.16 / .81 |

- Below 15.5 km arm I is already too rough, so the filter pushes the **wrong way**. At 15.5-18 km it could win about 2 of the 17-19 points missing.
- Arm I has the 11 km splice, so its fine-tune rows do not teach u and v up there: base and arm I agree (.81-.83). The rows matter there only without a splice (ftK).
- **Side finding:** the fine-tune itself adds the roughness at 1-11 km (u .99 to 1.24 at 1-5 km, both seeds). Part is truth that is too smooth: against the third of launches with the fewest straight lines it is 1.16 / 1.06 (u) and 1.10 / 1.04 (v).

### iss.40, truth sets
**What exists.** Gusts at 10 m: a censored gust law, fit through 2021 and served (`MASTER_PLAN.md:494-499`, 0p7b and 0pc PASS). Vertical wind: daytime spread against Cloudnet lidar at .2-.8 of the mixed layer, PASS at two flat sites, 1.78-2.10 times too large at Granada (`:913`, 0m7). The row's words "no truth set named" are out of date.

**GHCNh gusts** (random 120 of the 492 fit stations; judge stations not opened):

| year | wind reports with a gust | at wind >= 8 m/s | same, below 30 degrees | stations with 100+ gusts |
|---|---|---|---|---|
| 2008 | 6.5 % | 25 % | 5 % | 33 |
| 2015 | 3.8 % | 19 % | 9 % | 29 |
| 2019 | 4.7 % | 20 % | 6 % | 37 |
| 2021 | 6.3 % | 19 % | 6 % | 39 |

A missing gust means "not reported", not "no gust", and synoptic (FM12) and airport (FM15) reports are mixed. Usable only through a law with a reporting threshold, which is what already exists. Not a plain gust truth, least of all in the tropics.

**One set each**

| | gusts | vertical wind |
|---|---|---|
| set | ASOS 1-minute page 1, NCEI DSI-6405 | Leipzig Doppler lidar, UDINE 2010-13, Zenodo 3385388 |
| content | 5-second peak and 2-minute mean wind, every minute | mean vertical velocity in time and height, mostly 2 s |
| licence | not stated on the pages found; ask before use | CC BY 4.0 |
| size | not found | one 11.7 GB zip |
| height | 10 m only | not stated; lowest gate must be checked first |
| gap | US only; some stations changed from 5 s to 3 s | one flat site; probably blind in the lowest tens of metres |

- Second vertical-wind choice: Falkenberg vertical-stare lidar, summers 2020 and 2021, 3-4 s, about 80 MB a day, open access, but its own data policy and not a named licence. It would serve the 2019-21 screen.
- The Cloudnet stare files on disk (`data/raw/cloudnet/w10`) are 2022-23: not used here.
- **Neither set reaches the whole 0-200 m.** Sonic masts would (WFIP2, 50 and 80 m, CC BY 4.0), but that record warns of unexplained vertical-wind bias at one tower.

**Rule for a net-free model.** Input is only what a member carries (wind and T profile, mixed-layer height, hour); constants are fitted through 2018 and frozen. The score is CRPS of the log of hourly vertical-wind spread (instrument noise removed) per height bin inside 0-200 m, day and night apart, on 2019-21 at a site not used in the fit. PASS needs all three: at least 10 % better than `0.1 x 6 m wind` (the MIL rule in `turbulence.py`), with the 95 % range from resampled days clear of 0; median predicted over observed in .8-1.25 by day **and** by night; no height bin worse with a clear range. Gusts: the same three lines on the peak above the 2-minute mean, plus error in the chance of a gust above 15 m/s at most .01. No claim below the lowest measured height.

### iss.39, the missing rule
Steps today (`r8_box_edge.log`, rms of the ensemble mean): T 2.38 K at 10 m, 1.84 at 750 m, 1.31 at 9 km; u up to 1.63 and v up to 2.22 m/s at 9 km. The same 10 km move inside one model: T .02-.30 K, wind .02-.15 m/s.

- **Quantity.** Rms change between points 10 km apart, across the edge, per variable and level: (a) ensemble mean, (b) member spread, (c) each member with its noise held. All four edges and all corners.
- **Width.** 90 km, **inside** the box, weight linear in distance to the nearest edge (0 at the edge, 1 at 90 km). 2.38 K over 90 km is .26 K per 10 km; 2.22 m/s is .25. Not outside: the regional net has no training there. Linear, because an S-curve is 1.5 times steeper in the middle. Midland is about 110 km from the edge at -101, so it stays purely regional; a 140 km belt would reach it.
- **Smooth means:** (a) at most .3 K and .3 m/s per 10 km at every level, or 1.5 times the larger one-model change if that is more; (b) spread changes by at most 5 % per 10 km; (c) no 10 km pair in the belt above 1.5 times the one-model member change plus the limit in (a).
- **No harm:** output more than 90 km inside and everywhere outside is bit-identical; inside the belt CRPS is not worse than the **better** of the two models by more than 1 % with a clear range; spread is not below the smaller of the two models'. This last line bars averaging independent members, which narrows spread.
- Gain: no gate cell. It removes a visible jump for flights and maps that cross the edge. Verdict: **candidate, low priority**; mechanism left to s1.218.

## 3. What could make it wrong
- iss.07: the polar link is weak in truth too, and its -.13 gap has no confidence range here.
- iss.14: decades also differ in instrument and launch hour. The density check rests on 30 stations with small files. "Pool variance up 2 % gives members up 2 %" is an assumption.
- iss.40: ARM's site was down (error 503), so its lidar statistics product was not judged. Zenodo and Falkenberg facts come from their landing pages, not from files.
- iss.39: step sizes come from one edge of one box, 48 finished cases. Other edges may be steeper, and then the width must grow. Midland's distance is worked out from its coordinates, not from code.

## 4. Next experiment
No new job: a read on ftK when its b5 file exists (it does not yet). **Question:** do old smooth rows pull winds down at 15.5-18 km once the splice is gone?
- **Rule, set now:** member over truth step variance at 15.5-18 km, ftK minus arm I, same seed, stations resampled. If **both** u and v fall by .05 or more with the range clear of 0, iss.14 is a live target there, and the arm to try hides u and v above 15.5 km in 1991-2000 rows only (about 35 % of rows lose that band, none is dropped; belongs under mr.30).
- Otherwise close iss.14. For scale, two arm I seeds differ by at most .011.

**Not checked:** iss.14 rows with fewer valid levels than the straight-line test needs; the fine-tune store itself (its source pairs were read); GHCNh years other than the four shown; rain and lightning truth; box corners.

Sources: https://zenodo.org/records/3385388 , https://www.geo.uni-hamburg.de/service/icdc/data/atmosphere/samd-st-datasets/samd-st-fesstval/fval-fmi-dlidst00-l1-any.html , https://www.ncei.noaa.gov/metadata/geoportal/rest/metadata/item/gov.noaa.ncdc:C00386/html , https://engrxiv.org/preprint/download/2190/4318 , https://data.amerigeoss.org/dataset/surface-meteorological-station-anl-50m-sonic-physics-site-12-reviewed-data-7ee94
