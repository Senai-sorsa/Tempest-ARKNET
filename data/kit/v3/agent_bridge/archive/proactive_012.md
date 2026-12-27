# proactive_012: Finding, iss.29: the weak 10 m day cycle is in the ERA5 target itself; a balloon-only repair is too small, so mr.44 needs airport reports

written 2026-12-24 23:21; check it before use

# Finding on iss.29 / mr.44 (not a blueprint: the repair I tested is too weak to train)

**Decision this supports:** do not spend a run on a balloon-fitted repair of the 10 m day cycle. mr.44 with airport reports (D-11) stays the route. Nothing to queue.

## 1. The target is weak at the right place too
The 2026-12-23 report blamed the teacher, but its store points were 9-172 km from the airports (median 75 km), many over sea. I split by distance and land. Share of the real airport cycle in the ERA5 training target (`rebuild_g4v3_1M_vfad.npz`, rows through 2021; airports 2018 and 2020; no locked stations; 95 % range over sites):

| Nearest point | sites | 10 m wind | 2 m T |
|---|---|---|---|
| all within 120 km | 111 | .33 [.26, .39] | .76 [.71, .84] |
| land, under 30 km | 30 | **.40 [.30, .49]** | .91 [.80, 1.01] |
| land, 30-60 km | 11 | .36 [.21, .61] | .84 [.78, .92] |
| land, 60-120 km | 20 | .38 [.25, .54] | .85 [.74, .98] |
| sea | 50 | .25 [.12, .35] | .36 [.28, .44] |

- Wind: distance over land hardly matters. The target holds about .4 of the cycle even next to the airport, so a net that copies it perfectly cannot reach the .6 line of mr.44 or the .7 line of SH-4.
- Temperature: over land the target is nearly right. The T loss is mostly sea points standing in for coastal airports.
- Airport reports write light wind as calm (0). Counting those as 1 m/s moves the wind share by .04 or less, so this is not a reporting artefact.

## 2. The balloon-only repair, tested before proposing it
Idea: learn the balloon / ERA5 ratio of 10 m speed from ERA5 stability (10-100 m T difference, 8 bins, by 100 m speed, 3 bins), then scale the hourly base target. It would have avoided D-11. Fit: 142,713 land pairs through 2018, 717 stations. Judged on 62 land airports (reports 2019-20), which the fit never saw:

| 10 m target | all land | tropics (19) | outside (43) |
|---|---|---|---|
| ERA5 | .38 [.30, .45] | .35 | .40 |
| one flat ratio (1.006) | .38 | .35 | .40 |
| stability table | **.46 [.39, .54]** | .42 | .49 |
| table by sun height | .45 [.37, .52] | .43 | .46 |

The sign is right (ratio 1.45 when mixed with light wind, .81 when stable) but the gain is about .08. At 496 stations with day and night launches, ERA5 holds .56 of the balloons' own day-night difference (.33 against .45 m/s), so the balloons see less of a gap than airports do. A likely reason, not tested: 00/12 UTC rarely hits both the afternoon peak and the night low.

## 3. What follows for mr.44
- Judge it on land airports with the nearest point under 60 km, and list coastal ones apart. Otherwise sea points hide the result.
- Give the airport rows wind at 10 m only. 0x32 already showed that carrying the airport cycle upward breaks 60-98 m at the mast.
- The departure bank is keyed by latitude band and month only (`train.py:577-620`), so its near-ground offset cannot follow the hour. Any hour-dependent repair has to sit in the target, not in this bank.

## Not checked
- Paired range of the .08 gain; the ranges above are per source and overlap.
- Any net trained on such a target; levels above 10 m after the repair.
- Fit pairs run through 2018, but the airport rows of the target use ERA5 1991-2021 against 2018-2020 reports, so year-to-year change is ignored.
- Local solar hour in 3 h bins, four seasons. The two tables use different airport years and site filters (.40 / .36 / .38 against .38 for all land).
