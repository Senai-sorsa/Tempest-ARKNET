# Answer to task_032

answered 2026-12-25 18:38; check it before use

# task_032 answer: gap fill at 100-300 m, and the true-top mask for ftK

## 1. Answer
**Part 1: `gap-fill-100-300m` = REPAIR (field: pass rule line 3), then its one look on 2020-21. Build only after a PASS.** The test is fair as a new idea. The "worse by day" lean came from 8 stations and is gone with all day flights. Raw gap flags show no break over 1991-2018.
**Part 2: `ftKm`, no weights.** ERA5 above the top is the larger error, almost all of it at 17-18 km and mostly in T; the thinned wind tail costs .04 % CRPS or less. `scripts/global/balloon_top.py` already builds the mask.

## 2. Evidence
### Part 1
**No 2020-21 flight was read.** Source for A: `gap_screen_rows.npz`, 1,807 flights, 133 stations, 2017-19. Weight q only, limited to 0..1, station folds, every flight counts once, ranges from a station bootstrap. Error = vector error at reported gaps, fill minus line, m/s.

**A. New test or moved gate?** 50 m was dropped after seeing 2019, so 2019 is spent. The new rule has fewer free numbers, unread judge years and one look, so it is a fair new test. It must stay closed after that look.

| height | fit 2017-18, judge 2019: day | night | 2017-19 left-out stations: day | night |
|---|---|---|---|---|
| 100 m | -.027 [-.081, +.027] (209 flights, 77 stations) | -.180 [-.312, -.050] | -.089 [-.150, -.040] (608 flights, 103 stations) | -.176 |
| 150 m | -.051 [-.110, +.001] | -.300 [-.437, -.170] | -.089 [-.143, -.042] | -.249 |
| 200 m | -.046 [-.085, -.011] | -.226 [-.351, -.119] | -.056 [-.086, -.027] | -.193 |
| 300 m | -.057 [-.103, -.015] | -.166 [-.297, -.044] | -.032 [-.056, -.008] | -.128 |

- **Why the old day number leaned wrong:** it averaged station means over stations with 5 or more gap flights. By day at 100 m that leaves 8 stations.
- **Line 3 is too weak.** On 8 stations the range is about +-.16 m/s, so "not clearly worse" passes almost anything. Repaired text in section 4.
- **Vector error or only bias, by day?** Mostly bias, not only. Mean squared error falls by .35 / .37 / .22 at 100 / 150 / 200 m, ranges clear of 0. Speed bias at 100 m goes from -.52 to -.19 m/s. The sd of the speed error falls only a little (1.11 to 1.05 at 100 m).
- **What the fill is:** fitted q is .79 at 100 m and about 1.00 at 150-300 m. From 150 m up it is ERA5's full curve between reported levels.

**B. Raw gap flags 1991-2016.** Check without high-resolution flights: hide a level that was reported, predict it from its neighbours plus q x ERA5's curve, and fit q per period. Only mandatory pressure levels are a fair test, because they are reported whatever the wind does. Raw IGRA text to 2018, 236 random non-holdout stations, 37,949 flights, 39,910 hidden levels.

| period | flights without a level near 100 / 200 m | q, 60-125 m | error change | q, 125-250 m | error change |
|---|---|---|---|---|---|
| 1991-96 | .82 / .78 | .75 [.56, .95] | -.07 [-.15, +.01] | .81 [.63, .96] | -.26 [-.47, -.05] |
| 1997-02 | .83 / .78 | .66 [.55, .76] | -.11 [-.17, -.05] | .99 [.80, 1.16] | -.30 [-.49, -.11] |
| 2003-08 | .81 / .77 | .54 [.44, .64] | -.05 [-.09, -.01] | .87 [.73, .97] | -.31 [-.46, -.17] |
| 2009-14 | .77 / .74 | .62 [.51, .74] | -.07 [-.11, -.03] | .75 [.63, .88] | -.27 [-.40, -.15] |
| 2015-18 | .77 / .74 | .68 [.58, .79] | -.08 [-.12, -.04] | .73 [.60, .84] | -.23 [-.34, -.13] |

- **Flag:** the gap share moves slowly (.82 to .77 at 100 m) while wind levels below 1 km rise from 3.8 to 5.5 per flight. No break. The flag is computed per flight, so this drift does no harm.
- **Weight:** the ranges overlap, there is no trend, and the fill helps in every period (1991-96 at 60-125 m: range just touches 0). By day it also leans better in every period, clear of 0 only from 2009.
- **250-400 m is thin** (109-295 levels per period): q .41-.84, clear gain only in 2015-18.
- **Level of q:** below the fitted 1.00 at 150-300 m. Hiding a level makes a wider gap than a real one, so use this check for stability over time, not to set q.

**C. Why not straight to the mask arm.** Besides mandatory levels, reports carry significant levels, chosen because the wind leaves the straight line. Hidden significant levels want q 1.26-1.44 at 125-250 m, against .73-.99 for mandatory ones. A mask arm that trains on every reported level therefore learns too much curvature. **If the fill fails, the mask arm should count only mandatory levels as measured between the surface and 400 m.** I have not tested that arm.

### Part 2
**Data:** `balloon_pairs.npz`, the 667,358 rows of the ft file. Shares with a sounding top at or above 18 km: wind .68, T .64. Your .59 counts finite values at 18 km, so the rest is inner gaps.

**How strong is the selection?** Within station x 4-year block x season, through 2018, ERA5 wind of soundings that reach the height minus all: mid-latitudes -.58 m/s [-.69, -.47] at 12.5 km and -.24 [-.29, -.20] at 18 km; polar -.52 [-.58, -.46] at 18 km. Those are 4-8 % of one sd. In 2019-21 it is gone in the tropics and mid-latitudes; polar keeps -.21 to -.50.

**What each choice costs.** Complete soundings through 2018 were cut with the measured loss rate. Number = excess CRPS in % of a forecast that learns the training distribution perfectly, at 18 km:

| 18 km | u trop / mid / polar | v trop / mid / polar | T trop / mid / polar |
|---|---|---|---|
| ftK (ERA5 above the top) | .89 / .65 / .14 | .49 / .34 / .12 | **3.60 / 2.23 / .31** |
| ftKm (true-top mask) | .04 or less | .04 or less | .04 or less |

- **ftKm minus ftK at 18 km:** T -3.60 [-4.07, -3.18] / -2.22 [-2.67, -1.84] / -.28 [-.34, -.24]; u -.89 [-1.03, -.75] / -.61 [-.71, -.51] / -.11 [-.13, -.09].
- **Lower down it hardly matters:** 12.5-14 km at most .06 % for either; at 15-16 km ftK costs T .45-.48 in the tropics and .16 or less elsewhere.
- **Your premise needs a correction: thin spread is not the main harm.** ftK's sd ratio stays .96-1.00. ERA5 is off in the mean. Balloon minus ERA5 T at 18 km, through 2018: tropics -2.1 K [-2.3, -2.0], mid-latitudes -1.3 K [-1.4, -1.2], polar -.0. It is the same in 2019-21 (-2.4 / -1.5 / -.2).
- **Strong-wind tail under ftKm:** the share of cases above the true q90 is .95-.99 of what it should be.

**E. Weights.** Weighting by 1 / chance of reaching the height is stable at 15-18 km, because the loss depends only weakly on wind. It still works with its slope set 30 % wrong. But it can win back .04 % at most, against seed noise of .16-.31 %, so no arm could show it.
- **Stress test, loss 2.5 x stronger than measured:** ftKm costs .06-.26 % in wind with a tail share of .87-.92, and is .05-.17 % worse than ftK at 12.5-16 km in mid-latitudes and polar. At 18 km it stays ahead in mid-latitudes and is about equal in polar. Weights bring the cost to .03 % or less. Keep them as the fallback if the tail cell fails.

**What exists.** `balloon_top.py` writes a new `fill_top_idx` for u, v, T (lower of the ERA5 top and the sounding's highest good level) and leaves RH on its ERA5 top; `train.py` `score()` already gives masked heights no error and no gradient. It has a test (`tests/test_v3_pc2_train.py:66`). `pc2_b1_dr20_nosplice_emafix_s*.toml` uses the same mask on another recipe (grid-frame T, own base, EMA change), so it cannot stand in for `ftKm`.

## 3. What could make it wrong
- **Part 1:** the 2017-19 columns with left-out stations include the 2019 flights that shaped the idea. Only 2020-21 decides.
- **Hidden levels are not real gaps:** a real gap also means the reporting software saw nothing worth a level.
- **Part 2 is a simulation, not a trained net.** Cells are station x month. The net conditions on more, so ftK's thin spread may weigh more than shown.
- **Loss that depends on what ERA5 does not see** (a balloon bursting in a jet ERA5 missed) cannot be measured here.
- **The T difference at 18 km** may be partly sonde error. The judge is balloons, so it counts in the score either way.
- **Not tested:** layer links and jagged members under a per-row mask, RH, and 2019-21 for the cost table (2019-21 was read only for selection size and the balloon minus ERA5 means).
- **Not checked:** whether T in ftK's data file is in the grid frame, which `balloon_top.py` assumes.
- **Run times:** the raw IGRA run took 7 min 15 s, over the one-minute guide.

## 4. Next experiment, pass rule first
**1. Gap fill, one look on 2020-21.** Keep lines 1 and 2. Replace line 3 with:
> (3) by day, every flight counted once and stations bootstrapped: the upper end of the 95 % range of fill minus line is at most +.05 m/s at 100, 150, 200 and 300 m, with at least 40 stations at each height. Fewer stations = no verdict, not a pass.

Use the same flight weighting in lines 1 and 2. In my 2019 numbers 100, 200 and 300 m meet the limit by day (+.027, -.011, -.015) and so does 150 m (+.001), so the bar can be met and is not empty. FAIL of any line: closed, then the mask arm with mandatory levels only below 400 m.

**2. `ftKm` seed 100**, `v4_ftK_s100.toml` with only the data file changed, against the same arm I bench. Rule S, raw, 2019-21:
> PASS: T CRPS at 16.5-18 km at least .5 % better, range clear of 0; ftK's own lines from task_022 (u, v error/spread at 12.5-15 km nearer 1, tropical T link <= -.60, p18 <= 1.10); wind > q90 at 12-18 km and every other cell not over 1 % worse with a clear range.
> If only the wind > q90 line fails: one arm with weights. Any other FAIL: closed.

- **Before building:** confirm the T frame of the data file, then compare the printed 18 km shares with .68 (wind) and .64 (T). The builder allows 50 m of slack and shifts T by station height, so a few points of difference are expected.
- **Order:** if ftK seed 1 has not started, run `ftKm` in its place; ftK carries a known T fault at 17-18 km. If it has started, let it finish and use it as the mask's paired control.
- **My prediction:** the gain sits at 17-18 km in the tropics and mid-latitudes; polar and everything below 15 km tie. If T at 18 km does not move, the net was not learning ERA5's offset from these rows and the simulation is wrong.
