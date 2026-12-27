# Answer to task_014

answered 2026-12-25 04:10; check it before use

# task_014: T departure design, spread at 6-12 km against steep layers

## 1. Answer
1. Keep the clean bank and do not restore the old spread: 1.1 K of the old tropical spread is station height against ERA5 terrain height (iss.45), which the bench already corrects by moving the samples to the station.
2. siteT10 with today's factor 1.4 already gives the T departure spread the balloons have at 6-12 km (served .86 / 1.30 / 1.37 K; balloons in the grid frame .73 / 1.07 / 1.30 K, <30 / 30-60 / >60).
3. **No blueprint.** Form (d) gives spread back with fewer steep layers in the target, but that spread is false in the tropics. What is still missing is mostly not in the departure bank (section 2, Q2).

## 2. Evidence
All RUN items: no training, no net, no file written. 60,000 random pairs of 2019-21, 59,280 with full ERA5 (20,203 / 31,626 / 7,451 rows); banks <=2018; 70 % of rows get a departure; same uniform draws in all arms. My T transform matches `depart_tables` to .013 K on 3,000 bank rows (float16 rounding). Winds: as configured.

### Q1. Targets (RUN)
Steep = over 9.8 K/km per 1000 layers at 1-3 / 3-6 / 6-12 km; low Ri in the same bands; sd = served departure sd at 6-12 km (K).
Factors for (c) and (d) were solved so that the bank sd equals old bank x1.4.

| <30 deg | steep | low Ri | sd |
|---|---|---|---|
| balloons | 7.3 / 2.1 / 2.1 | 20 / 6 / 13 | 1.29 station frame, **.73 grid frame** |
| old bank x1.4 | 31 / 15 / 40 | 50 / 29 / 76 | 1.59 |
| (a) siteT10 x1.4 | 30 / 13 / 38 | 46 / 25 / 69 | .86 |
| (b) x1 | 30 / 8 / 17 | 46 / 20 / 45 | .62 |
| (c) x2.58 | 30 / 34 / **110** | 46 / 49 / 141 | 1.56 |
| (d) x2.97, smooth 500 m | 30 / 19 / 67 | 46 / 32 / 98 | 1.55 |
| (d) x3.41, 1000 m | 30 / 13 / 37 | 46 / 25 / 67 | 1.55 |
| (d) x3.98, 2000 m | 30 / 11 / 22 | 46 / 22 / 51 | 1.55 |
| one offset per row (`depart_lowmode_gain` 4.66) | 30 / 8 / 17 | 46 / 20 / 45 | 1.57 |
| (e) log form, mean kept | 7 / 0 / 0 | 23 / 7 / 19 | .70 |

| 30-60 | steep | low Ri | sd |
|---|---|---|---|
| balloons | 18 / 5 / 7 | 37 / 10 / 13 | 1.40, grid 1.07 |
| (a) | 81 / 32 / 51 | 102 / 48 / 72 | 1.30 |
| (b) | 52 / 14 / 30 | 72 / 26 / 50 | .93 |
| (c) x1.66 | 100 / 47 / 65 | 121 / 65 / 86 | 1.53 |
| (d) x2.09, 1000 m | 58 / 18 / 39 | 79 / 32 / 59 | 1.53 |
| (e) | 3 / 0 / 0 | 5 / 1 / 2 | .42 |

| >60 | steep | low Ri | sd |
|---|---|---|---|
| balloons | 12 / 6 / 8 | 24 / 9 / 11 | 1.42, grid 1.30 |
| (a) | 58 / 24 / 37 | 74 / 35 / 47 | 1.37 |
| (b) | 32 / 10 / 22 | 46 / 19 / 31 | .98 |
| (c) x1.51 | 66 / 29 / 41 | 82 / 41 / 51 | 1.47 |
| (d) x1.86, 1000 m | 35 / 13 / 27 | 51 / 22 / 37 | 1.47 |
| (e) | 8 / 0 / 0 | 23 / 7 / 7 | 1.25 |

- **Does (d) give spread back without steep layers? In the target, yes**, from 1000 m: about (a)'s count in the tropics, below (a) elsewhere. It never goes below x1, which is still far above the balloons.
- Links of the *departure* 1-5 with 5-10 km: balloons +.76 / +.81 / +.58, siteT10 +.45 / +.44 / +.37. That difference is the height frame too: balloons in the grid frame +.31 / +.43 / +.40. One offset per row pushes it to +.96 / +.91 / +.86 and widens the total T matrix gap (30-60: .029 to .065).
- Total T links hardly move between (a), (c) and (d): ERA5 sets them. These are links over rows, **not** the per-case member links of the s1.145 rule.
- (e) here is one-sided (clipped at neutral): too few steep layers, as in 0x63, and its sd at 30-60 is low.

### Q2. Is the missing spread real? (RUN)
Balloon minus ERA5 T at 6-12 km, 2019-21, stations with 20+ soundings, station part corrected for sampling noise:

| belt | frame | total | fixed station part | within station |
|---|---|---|---|---|
| <30 | station | 1.29 | **1.11** | .66 |
| <30 | grid | .79 | **.34** | .71 |
| 30-60 | station | 1.38 | .79 | 1.14 |
| 30-60 | grid | 1.26 | .31 | 1.22 |
| >60 | station | 1.37 | .47 | 1.29 |
| >60 | grid | 1.31 | .30 | 1.28 |

- Station T offset regressed on station height minus terrain height: -6.8 / -4.5 / -2.9 K/km, r2 .82 / .84 / .59. After the shift r2 is .01 or less.
- So iss.49's "partly sonde error" should read "mostly height frame" in the tropics and mid-latitudes. What remains for an unseen pad is about .3 K. It is honest spread, but tiny: .3 K added in quadrature to 3.44 K moves it by .4 %.
- The frame part is a known function of the pad height, so it belongs in the mean, and `sample(elevation=...)` already puts it there. In the target spread it is counted twice.
- siteT10 x1 has bank sd .72 / 1.10 / 1.18, against within-station .71 / 1.22 / 1.28 (grid frame). It is right to about 10 %. Factor 1.4 with 70 % of rows is x1.17 in served sd.
- **Total T sd, target against balloon** (grid frame, about the zone x month mean): (a) 5.14 / 6.68 / 5.31, balloons 5.19 / 6.75 / 5.46, old bank 5.29 / 6.74 / 5.35. The old bank is above the balloons in the tropics.
- In variance, (a) is short by about .5 / .9 / 1.6 K2. The bench gap for siteT10 (sd 3.44, error/spread 1.086) is about 2.1 K2. So the target may explain about a quarter in the tropics and under half at 30-60, more at the poles. The rest would be the net. This compares two different spreads, so read it as a size, not a split.
- The target's own shortfall is **not** missing departure spread, since (a) already has enough. It is a covariance: balloon T anomalies are a little larger than ERA5's, and a random-day departure cannot carry that. Same-balloon T (dr.40) does.
- **Not run:** the net's own T error by station. It needs member files, and free RAM was 7-9 GB, below the 10 GB limit.

### Q3. Names the cause, or only widens?
| form | verdict |
|---|---|
| (c) zone factor | **HIDES**: replaces a height-frame error with noise, and makes the most steep layers |
| (d) at the old spread | **HIDES** in the tropics: right number, wrong cause |
| one offset per row at the old spread | **HIDES**: the real unseen-pad offset is .3 K, not 1.1 K |
| (d) at today's spread or below | a fix for part of iss.12, not for iss.49 |
| (e) log form | names the iss.12 cause; does not touch iss.49 |

"Plain inflation HIDES" is kept, now with a measured reason.

### Q4. Earlier runs (READ)
- **T27** (T x1 tropics, x1.4 elsewhere): rejected. T outside share .135 against .125; tropics 5-18 km sd/rmse fell to .86-.92, but tropics 0-1 and 18-30 km improved. Old bank, before the frame error was known.
- **T59n** (fine-tune x1.7, extra smoothed 1 km): adopted then. T outside share .127 to .122, T 0-1 km CRPS .1 point better than T59j. Cost: T power at 1-3 km 1.15 to .79, 3-8 km .84 to .79. The net follows the bank's spectrum. Later changed to 500 m.
- **s1.42** (smoothing with a height ramp): FAIL. Only part of the inversion share came back; T CRPS at 1-5 km +.7 / +.3 %, one other cell worse per arm.
- **s1.44** (`depart_stab_n2`): FAIL. N2<=0 aloft 2.62 to 1.89 %, but T 1-5 km and warm tail 1.2-3.1 % worse.
- **s1.78** (same on the real recipe): TIE.
- The T27 and T59n figures are finished 2022-23 verdicts; I scored nothing.

### Q5. Blueprint
None. The old spread cannot be restored honestly, so no form meets both halves of the pass rule. If Main wants an arm for iss.12 alone, the config-only candidate is siteT10 with `depart_scale_smooth = {T = 1000}` and T still 1.4. In the target: steep at 6-12 km 38 / 51 / 37 to 19 / 33 / 24, served sd .86 / 1.30 / 1.37 to .76 / 1.14 / 1.20 K (grid-frame balloons .73 / 1.07 / 1.30). s1.42 warns about inversions and T at 1-5 km, and it lowers spread a little more, so it must not be sold as an iss.49 fix.

**Suggested change to iss.49 (Main's call):** the reference `mr16_s100` starts from the old bank, so part of its spread is the frame error. A guard of +.02 against it partly asks new nets to keep that error. I would keep the guard for arms on one base and not hold the bank change itself against siteT10.

## 3. What could make it wrong
- The grid-frame departure sd depends on the levels used: .73 / 1.07 / 1.30 on levels the balloon reported, .81 / 1.27 / 1.34 when interpolated gaps count. With the larger numbers (a) is still enough (.86 / 1.30 / 1.37).
- 13 of 857 stations have no grid height; one median height per station.
- Balloon levels are not independent of ERA5, which assimilates many of these soundings. At a pad with no balloon, ERA5 may be further off, so the honest spread there could be larger. Not tested.
- That the net loses the rest of the spread is an inference from targets, not a member read.
- No bootstrap; one draw seed. The layer differences between arms are large, the .1 K sd differences less certain.
- Owed parts of task_013 were not run (RAM).

## 4. Next experiment (free, existing members, needs 10 GB)
**Is the 6-12 km T gap in the target or in the net?** Take the 1,538 cases of 2019-21 and the saved members of `mr33_siteT10` and `mr16_base`. Score error/spread at 6-12 km twice: against the balloon (known: 1.086, 1.056), and against a draw from the net's own target (ERA5 of that case plus a random departure from its own bank, 70 % of rows, 20 draws). Bootstrap over stations.

Rule, written first, on `mr33_siteT10`:
- **Net is the cause:** error/spread against its own target >= 1.055, lower end of the range above 1.03. Then no departure design helps, and work goes to the net's lost spread.
- **Target is the cause:** <= 1.03, upper end below 1.055. Then the ERA5-balloon covariance (same-balloon T in the base) is next.
- Anything else: undecided, no arm.
- Side check: if the frame reading is right, the advantage of `mr16_base` over `mr33_siteT10` in outside share is no larger at stations with |station - terrain| over 200 m than under 50 m, because the old spread is random and does not follow the pad.
