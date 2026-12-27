# Answer to task_023

answered 2026-12-25 12:05; check it before use

# task_023: Crucible of hourly-surface-training (mr.44)

## 1. Answer
**SURVIVES WITH CHANGES.** As written it repeats 0x32: the matched departure carries the airport day cycle up to 100-200 m, where it is wrong.
Three required repairs: airport rows score 10 and 50 m only; no recipe scaling on their departure; the fail line must separate "net did not learn" from "does not carry to new places".
Warning on the pass line: at the same airports the reference net holds only .24 of the cycle where ERA5 holds .46. Changing the target alone may not reach .60.

## 2. Evidence, ranked by effect on the result
CPU diagnostics, fit file 2006-18 unless noted, 100,000-250,000 random pairs. Matching rebuilt from the blueprint text (30 deg zone x month, 8 nearest, one drawn), not with match44.py itself.

**A. The graveyard clearance is wrong (0x32, Q3).** Mean day cycle of the wind speed in the target, amplitude @ solar peak hour:

| height | ERA5 | blueprint target | random bank row |
|---|---|---|---|
| 50 m | .18 @ 18.0 | .48 @ 15.1 | .13 @ 17.8 |
| 100 m | .24 @ 21.1 | .31 @ 16.6 | .20 @ 21.4 |
| 150 m | .26 @ 22.1 | .23 @ 17.9 | .22 @ 22.5 |
| 200 m | .28 @ 22.9 | .18 @ 19.7 | .25 @ 23.3 |

- Masts in the mr.18 truth (2019-21), observed: open 100 m .41 @ 19.2 h (15 sites), forest 100 m .47 @ 0.4 h, forest 200 m .68 @ 0.5 h. The target moves the peak 4-5 h early at 100 m and cuts the night maximum at 200 m.
- Cause: the bank slope is .9 at 50 m, .8 at 100 m, .6 at 200 m for the place-month mean and for the day-to-day part alike. The report minus ERA5 also holds a systematic part (hour, site, dependence on ERA5 wind), and that is lifted too.
- Matching on the residual only (station x 3 h regression on the ERA5 10 m wind removed) does not cure it: 100 m .23 @ 18.7 h, and the 50-10 m step grows from 1.14 to 1.70 m/s.
- **Smallest repair:** airport rows score only 10 and 50 m. Every height from 100 m up takes the target's level.

**B. The recipe's scaling breaks the 10-50 m join (Q4).** `depart_var_zmin` 1000 gives .505 at 10 m and .525 at 50 m; the report enters at full size.

| target 50 m minus 10 m | ERA5 | scaled d | full d |
|---|---|---|---|
| speed, 9-16 h | .83 | **.30** | .74 |
| speed, 21-4 h | 1.47 | 1.33 | 1.41 |
| rms of the departure step, all hours | - | 1.33 | 1.14 (bank 1.05) |

- **Repair:** full-size d at 50 m, no factor and no 1.3 / 1.4. With repair A the question above 50 m disappears.

**C. The net does not learn the cycle it already has (new; affects pass and fail).** `ll_mr33_siteT10_lw3` against the reports and ERA5 at the same 71 judge airports and months (62 site-seasons complete):

| | net | ERA5 |
|---|---|---|
| all | .24 | .46 |
| inland >= 50 km | .27 | .42 |
| coast | .16 | .46 |

- Net peak 15.8 h, ERA5 13.7, reports 14.5. The hour input is solar hour (checked against row_time and longitude), so the input is not the cause. A full-size random departure only lowers .38 to .31 in the fit data, so dilution explains part, not half.
- If the same fraction (.24/.46) held on the .70 ceiling, the arm would land near .36, below your .45 close line, for a reason unrelated to the idea. Airport rows have no random departure at 10 m, so it may do better. I cannot say how much.
- **Repair:** also read the swing at the FIT airports. Close only if judge < .45 while fit >= .60. If the fit airports are also short, it is a training problem and earns one variant.

**D. Coast cannot respond as designed (Q2, Q5).** 55 % of the mr.18 coast judge sites have lsm < .5 at the site, and 10 % of the 278 fit stations. Those inputs are taught by unmasked ERA5 rows. Build airport inputs at the station's own position, not the land point's, and leave coast out of the pass line.

**E. Masked 10 m outside the airport range (Q2).** 19 % of ERA5 land rows fall outside the airports' 1-99 % range on at least one of elevation, sdor, slor, latitude, clim_t2m, tf_sd8. South of 60 S: 8 % of land rows, 10 stations.
- **Repair:** keep the ERA5 10 m score on those 19 %, mask the other 81 %.
- A small ERA5 weight everywhere is worse. With 48 % land and about 17-19 % airport rows, weight .05 already makes about 12 % of the 10 m teaching ERA5.

**F. Share of rows (Q1).** 200,000 rows give about the same number of passes per row as the base either way. Put them in the existing Koeppen groups (stations per group 55, 73, 67, 65, 18), not in a new group. Repair A already stops 278 places from shaping the upper air. Sample about 720 per station, even over the eight 3 h bins: reports per station run from 916 to 4,736 (5-95 %).

**G. Do not use fill_mask for repair A.** train.py:1418-1425 swaps height STEPS. A 50 m error then stays in every level above it, and level-based terms count it many times. It would also change the 5.9 % of base rows with filled tops, so the reference would no longer match. Use `low_to_target`'s level-space form (train.py:1592-1602), with two changes: keep the surface columns (it replaces them), and choose variables and heights per row kind.

**H. Match on stability? No (Q3).** Bank slope 10 to 50 m is .88 / .92 / .97 for low / middle / high 100-10 m temperature departure; tie .87-.89. The bank has no hour or longitude, so a direct day / night split was not possible. Systematic day / night error matters (report minus ERA5 speed +.46 m/s when ERA5 is unstable, -.35 when stable), and repair A deals with that above 50 m.

**I. Calm = 0 (Q6).** Keep it. Calm is 15 % of my sample (your 9 % may use another base); another 9 % is between 0 and 1.5 m/s. Spreading calm over a 1.5 m/s disk cuts the target's own swing to .88. Drop the 14 stations with over half calm (2.8 % of rows), or show that they are real.

**J. Fine-tune (Q7).** Balloons show little of it: the 12-minus-00 UTC difference is a median .64 of the full swing, and under half at 40 % of stations. The fine-tune must keep >= .9 of the base arm's swing gain. If not, keep a share of airport rows in it, scored the same way. Decide after seed 0.

**K. Fair judge (Q5).** Airport-only gain shows as land airports better while OPEN masts get worse at 10 m. The reference is biased +.45 m/s at land airports but -.70 at open masts, so lowering the wind to suit airports hurts masts. The 1 % mast line cannot be resolved with 15-18 masts (mr18_score_lx6: 30 m forest -1.1 % [-3.1, +1.3]). Use "range not wholly above +1 %".

**L. ceil44 (Q8).** The cross-half ratio is honest: it is a projection, so phase errors lower it and noise is not rewarded. "Climate inputs only" is mildly generous for two reasons: it uses the judge years' own ERA5 monthly means, and it is fitted to mean speed while the net must learn u and v. ERA5 station-month means tie .97 between 2006-08 and 2016-18; the two harmonic terms tie .42 and .66, but that includes sampling noise. Treat .70 as an upper guide, not a target.

### Revised blueprint (`check-blueprint`: COMPLETE)
