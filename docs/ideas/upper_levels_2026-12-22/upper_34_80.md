# 34-80 km and the joins near 34, 50 and 76-85 km

Marks: (m) measured here, (d) derived, (g) guessed. Minus % = better CRPS than the served setting. Fit rows are 2021 or earlier; DEV = 2022-23, one read per arm unless said.
All tests are offline CPU emulations of the served steps. The net got true MERRA-2 columns at 18-34 km ("perfect input") or the same columns
with made-up errors ("poor input"). **The full served chain was not run**, so every gain below still needs a gate run.

## 1. Bottom line
1. **The north-south wind (v) spread above 34 km is far too small.** The 90 % band holds the reference wind 70 / 39 / 26 / 17 % of the time at
   40-46 / 48-56 / 58-66 / 66-72 km (m, perfect input). Cause: the served v never uses F1a; it only carries a fading 34 km spread. An honest spread gives
   CRPS -15 % against MERRA-2 and -5 to -7 % against MLS balance wind (m, poor input). Giving F1a a weight of 0.25 as well gives -22 % / -10 %.
2. **Above 85 km the chain has zero spread, and MSIS density is 4.5-6.5 % too high at 78-90 km against SABER.** Spread plus a bias table:
   density CRPS -42 % (m). Most of that is a gift of going from no spread to some; the mean density error falls from 7.9-9.4 to 6.4-7.8 %.
3. **F1a copied MERRA-2's temperature bias** (+2 K near 46-50 km, -2 to -3 K at 54-58 and 66-70 km). One offset per height helps against SABER (-8 %) and
   lidar (-4 %), but MLS, which disagrees by up to 4 K, gets worse. Someone has to decide which instrument is the truth.
4. Members are too smooth: 1/2 (40-56 km) to 1/3 (64-70 km) of the real 4 km waves. SABER-shaped noise fixes the look; the score gain is under 1 %.
5. Breakthrough size by the charter (5 %): items 1 and 2 only. Both mostly repair missing spread; they do not make the forecast mean much smarter.

## 2. Data and what each reference can prove
| Reference | Good for | Weak point |
|---|---|---|
| SABER T, p (2016-23, about 3960 columns a year used) | independent of MERRA-2; sees waves | noise assumed 1 K up to 60 km, 2 K at 80 km (g) |
| Lidar T (2019-23) | independent, sharp | in practice one site at 44 N, night only; 892 fit and 643 DEV rows |
| MLS T | global | coarse, used inside MERRA-2, known 3-5 K cold against lidar above 50 km |
| MERRA-2 wind | full columns | F1a was trained on it, so it flatters F1a |
| MLS balance wind | not F1a's target | too smooth (planetary waves 1-2, no tides), only outside 15 S-15 N |

## 3. Issues
| # | Issue | Size | Who notices | Fault of | Fixable | New? |
|---|---|---|---|---|---|---|
| 1 | v spread too small above 34 km | sd 4.8 3.3 2.3 1.7 m/s against rms error 8.7 12.4 13.0 14.2 (m) | rocket drift, dispersion | served formula | yes | size is new |
| 2 | u spread too small | cover 70 62 58 52 %; sd 5-8 against rms 10-16 m/s (m) | same | formula + net | not with my tables | partly known |
| 3 | No spread above 85 km, MSIS density too high | bias +4.5..+6.5 %, sd 9-10 %; T error sd 12-14 K (m) | re-entry, top of ascent | splice | yes | new |
| 4 | T bias by height, 38 to 74 km every 4 km, net - SABER | 0.0 -0.3 +2.3 +1.9 -2.3 -3.0 -1.1 -1.7 -2.0 -0.2 K (m) | density | truth data (MERRA-2 has the same shape); lidar agrees in sign | yes, if SABER is trusted | cause new |
| 5 | Summer and spring polar 58-66 km too cold | -4 to -5 K (m) | polar launches | truth data | partly | new |
| 6 | T spread too small high up | error / own sd 1.2 low, 1.9 at 74 km, 2.0-2.3 in tropics; 90 % band holds 83 % falling to about 61 % (m, SABER) | all | model (learned smooth truth) | partly | known (0qu), split new |
| 7 | Density error | sd 1.8 % at 38 km, 3.0 at 54, 5.4 at 66, 7.2 at 74; own spread at 36-44 km is 2.6-3.4 times too small (m) | rocket drag | model + SABER/MERRA pressure offset near 34 km | partly | new |
| 8 | Missing waves, 4 km second difference | SABER 6.7 / 7.7 / 11.7 / 17.1 K at 40 / 54 / 64 / 72 km; draws 3.7-5.3 K up to 68 km (m) | anyone using single members | truth data + 6 km smooth noise | statistics yes, phase no | size new |
| 9 | Too few inversions of 10 K or more | SABER 24 % of columns, draws 4.2 %, MERRA-2 2.4 % (m) | same | same | statistics only | new |
| 10 | Stratopause too fixed | height sd 4.0 km real, 2.8 draws, 1.2 MERRA-2; above 58 km at over 50 deg: 6.3 % real, 1.7 % draws (m) | winter polar | truth data | little | new |
| 11 | Tropical wind | u bias up to +11 m/s, rms 13-18 m/s inside 15 deg (m, against MERRA-2) | tropical launches | natural + no reference | not now | known (0r1, 0r3, 0r4) |

**Joins.** 34 km: clean, known from `upper_air.md`. 50 km: not tested on its own.
76-85 km (read from the code): the spread fades to zero there (issue 3); that is the real join problem.

**Natural limit.** Waves of a few km cannot be placed in time from an 18 or 34 km top. Earlier work showed that a perfect 18 km top changes the
T spread aloft by only 1-3.5 %. So the mean has little room; bias, spread and wave statistics have more.

## 4. Experiments
Scripts and logs are in `scripts_upper_34_80/`; each script carries its rule at the top.

| Test | Result on DEV | Verdict |
|---|---|---|
| E1 T bias by height, season, latitude (fit SABER 2016-21) | SABER -11.4 % [-12.5, -10.4]; lidar -3.6 % [-4.8, -2.4]; MLS +20 % | passes own rule, below 5 % on lidar |
| E1 plus tide by local time / student net / analogs / climatology blend | SABER -12.6 / -13.6 / -13.1 / -12.7 %; lidar -1.0 / -0.8 / -1.4 / -1.1 % | FAIL: learns SABER, not the air |
| E1 climatology alone; blend weight | +11.5 %; best net weight 0.83-1.0 | dead |
| E1b choice on lidar 2019-21, fit SABER 2016-18 | one offset per height: lidar -4.4 % [-5.8, -3.3], SABER -7.9 %; full table: -2.2 %, -10.4 % | works; the simple one is as good or better |
| E1 direct ln-density correction | SABER -12.8 % [-14.2, -11.5]; MLS +21 % | depends on the trusted instrument |
| E7 v and u spread, perfect input | v -15.4 % MERRA-2, -5.2 % balance; u -4.3 % and -2.0 % | pass, but see E12 |
| E12 same, poor input | v spread -15.3 % and -5.2 % [-6.4, -3.9]; u +0.7 % and +4.4 % | v PASS, u FAIL |
| E12b sd table chosen on 2020-21 (second DEV look) | v -15.0 % and -6.6 % [-7.5, -5.6]; u -0.2 % (tie) and +2.9 % | v PASS, u FAIL again |
| E12b F1a weight in v, with spread | 0.25: -21.9 % and -10.3 %; 0.5: -27.1 % and -9.1 %; 0.75: -30.5 % and -2.4 % (tie) | 0.25 and 0.5 beat spread only on both |
| E8 noise with SABER's vertical correlation | energy score -0.85 % [-1.08, -0.61]; density -0.52 %; roughness 7.4-16.6 K against 6.4-15.7 real | small gain, new ability; density spread at 48-56 km slightly worse |
| E9 winter-only spread; two-bell mixture | -0.31 % (tie); -0.57 % [-0.97, -0.21] | not worth it; heavy tails are not a winter thing |
| E10 few-parameter stratopause model | +16 % | dead |
| E11 (new) last satellite pass, about 10 days old | T -1.0 % [-1.5, -0.6]; density unchanged; memory only 0.12-0.15 | real but tiny, close |
| E13 / E13b (new) wind waves from a thermometer | 51 of 64 cells within 0.75-1.33 (79.7 %, rule 80 %); first run 75 % | FAIL by a hair; 20-50 deg 30 of 32 |
| E14 78-90 km spread and bias | density -42 % [-44, -40], T -30 %, cover 88-91 % | PASS |

Notes
- E12's u failure: the fitted sd is 15-31 m/s where the error is 10-16. Even the table chosen on 2020-21 overshoots on DEV. A constant sd per level
  scored only 2 % worse on 2020-21 and cannot blow up; I did not try it on DEV after two failures.
- An older gate test (0qy) found F1a's v worse against balance wind. There the narrow spread was kept. With an honest spread the sign turns. Only the real
  chain can settle it. 0.25 is the safe choice: 0.5 is slightly worse than served at 66-72 km on balance wind (+0.8 %).
- E14: 78-84 km is approximate, because the fading F1a tail was not reproduced. Without spread CRPS is just the absolute error, so -29 % comes from spread
  alone for both T and density; the bias table is what takes density on to -42 %.

## 5. The really new idea: measure wind waves with a thermometer (E13)
No instrument on disk sees instant wind at 40-76 km, but SABER sees temperature waves, and gravity-wave theory ties the two by an energy ratio.
Tested inside MERRA-2, which has both: fit the ratio on 2016-19, predict the small-scale wind sd on 2020-21. The ratio came out at 0.61 0.83 0.60 0.69, close
to theory (0.5-0.8). At 20-50 deg it works (0.72-1.10 of the true sd). At 50-80 deg it overshoots by up to 1.9 (planetary waves, summer).
Applied to SABER it says MERRA-2 lacks wave wind of about 2.3 / 4.6 / 6.4 / 10.3 m/s per component at 40-46 / 48-56 / 58-66 / 66-72 km (d; 20-80 deg, so partly
too high; the first run on fewer rows gave 2.2 / 3.6 / 4.6 / 8.4). This would be a new ability: a wind spread that does not lean on MERRA-2.
The first run (E13, 75 %) lost two thirds of the rows and all polar winter to a filter; E13b repaired that. The rule was not changed, and it still fails.

## 6. Ranked proposals
| Rank | Do | Cost | Risk | Kill rule |
|---|---|---|---|---|
| 1 | v above 34 km: sd table by latitude and season fitted on 2021 or earlier, plus F1a weight 0.25 | table + small change in the wind layer; one gate run | MERRA-2 flatters F1a; members need the extra spread as smooth columns, not white noise | drop the weight if balance wind is not better with CI < 0 on the real chain; drop the table if cover leaves 85-95 % |
| 2 | 78-90 km: density and T bias table + spread from SABER, faded in from 76 km | table + splice change | SABER bias near 85-90 km; must keep p and density consistent | density gain under 5 % on the real chain, or a kink in any member at 76-85 km |
| 3 | T: one offset per height from SABER (36-76 km) | ten-line table | MLS gets worse | owner picks the reference first; drop if lidar CI touches 0 on the real chain |
| 4 | Member noise with SABER's vertical shape, as an option | one matrix | rougher columns surprise users; ascents need no unstable layers | any band of density CRPS worse by over 1 % |
| 5 | Wave wind from SABER for 20-50 deg as extra spread in u and v | half a day CPU | theory ratio, no direct check | needs one independent wind set; stop if none |
| 6 | Retrain F1a on SABER-corrected MERRA-2 instead of patching (g) | GPU training | same truth question | only after 3 passes |

## 7. Killed
Climatology blend; tide by local time, student net and analogs on top of the bias table (no lidar gain); stratopause model; winter-only spread and mixture;
older satellite pass; u spread tables as tested; u weight change (better on MERRA-2 only, agrees with 0r0 and 0r2).

## 8. Not checked
- The real served chain end to end, and real 18-34 km member errors (mine were made up; the 18 km sizes are guesses).
- Sudden warmings as events, and the summer mesopause as its own feature: only seen through winter rows and the 78-90 km table.
- Whether T, wind and density still move together inside a member after these fixes.
- A dedicated jump test at 50 km. Wind above 80 km (earlier work: TIDI residual sd 47-50 m/s with noise, served about 1 m/s).
- Lidar outside 44 N. Place and time mismatch between satellite and model column is inside all errors above.
- Several arms were read on DEV. Only the T bias arm was chosen without DEV; the v weight was compared on DEV, so its gain is a little optimistic.
- One wrong line stands in `p1_bias.log`: the lidar "cover 90" row counts missing rows as misses. Use `p1b_lidar_cover.log`.
