# The mean of T, u and v near the winter poles, 36-76 km (2026-12-22)

CPU only, offline copy of the chain, no gate, no commit. Scripts and logs: `scripts_winter_pole/`. (m) = measured here, (d) = derived, (g) = guess.
Unless said otherwise: fit on winters 2006-21, judged on winters left out of the fit (17 north, 16 south, 574 dates about 10 days apart, 55,790 pole rows),
|lat| >= 50 in local winter. Numbers are CRPS change at 36-70 km, minus = better, [95 % interval over winters].
Base = F1a net plus a linear corrector on the site's own 18-34 km column, season and latitude. The net was fed a **perfect** 18-34 km column
(MERRA-2), not the members a user gets. DEV = 2022-23, 5 winters, looked at only.

## Bottom line
1. **The missing information is the state of the air above 34 km on the same day.** ERA5 of the day at the site and round the pole cuts T by 19 % (MLS) and
   16 % (SABER), u by 26 % and v by 29 % (MLS balance wind) (m, `p3_ceiling.log`). ERA5 does not use MLS T, so this is an independent check.
2. **It goes stale fast.** ERA5 five days old gives 1 to 2 %, ten days old under 1 % (m). Between: about 25 % at 1 day, 12 % at 2, 5 % at 4 for T,
   and 16, 9, 1 % for u. That curve is one analysis against itself at two sites, so an upper limit (m, `p8_gap.log`).
3. **So for "any date, no live data" I found no fix.** Nothing I tested in that mode passed. A now-cast or a short forecast can gain a lot.
4. A tempting side result (10 % better wind by correcting the planned blend) **did not hold on rocketsondes** and is killed.

## Which source is allowed in which product mode
| Source | Any date, no live data | Now-cast | Forecast | Verdict |
|---|---|---|---|---|
| Analysis of the same day (fresh, operational) | no | yes | replaced by a forecast field | PASS as a ceiling, far over 5 % |
| Late ERA5, about 5 days behind (g, from memory) | no | yes | no | KILL, 1-2 % |
| MLS or SABER pass of the same day | no | yes, if delivered in hours | no | large for T; tiny for wind |
| MLS or SABER pass 10-30 days old | no | yes | yes | KILL, 1 % or less |
| Days since the last wind reversal | past dates only | yes | yes | KILL, 0.0 % (north only) |
| Net's own recent misses | no | yes | yes | useful to about 3-4 days for T, 2-3 days for wind (upper limit) |
| Two-state (in / out of vortex) draw | yes | yes | yes | KILL, slightly worse |

For a **past** date an archive analysis is available; that is a fourth use (looking up history) and must not be scored as a climatology.

## Ceiling by source and age (T1, `p3_ceiling.log`, m)
| Added to the base | T, MLS | T, SABER | u, balance | v, balance |
|---|---|---|---|---|
| ERA5 waves 1-3 + zonal mean at 10 hPa, 0 d | -0.5 | -0.5 | -3.1 | -6.9 |
| same, 5 d | -0.2 | -0.2 | -0.7 | -0.9 |
| same at 1 hPa, 0 d | -8.5 | -6.6 | -10.9 | -18.6 |
| same, 5 d | -0.8 | -0.6 | -0.8 | -0.9 |
| ERA5 at the site, 0 d | -17.5 | -14.2 | -20.2 | -16.9 |
| all ERA5 + clock, 0 d | **-19.1** [-20.7, -17.4] | **-15.8** [-17.7, -13.7] | **-26.0** [-28.1, -23.7] | **-29.0** [-31.6, -26.3] |
| all ERA5 + clock, 5 d | -1.4 | -1.1 | -1.9 [-2.8, -0.9] | -1.7 (DEV +1.1) |
| all ERA5 + clock, 10 d | -0.3 | -0.4 | -0.5 | -0.6 |
| MLS field, 0 d | (same instrument) | -28.8 [-31.2, -26.4] | -3.3 | -2.1 |
| MLS field, 10 d | -0.4 | -0.8 | -0.2 | -0.1 |
| SABER field, 0 d | -31.9 | (same instrument) | -2.5 | -2.3 |
| SABER field, 10 d | -0.7 | -1.1 | ~0 | ~0 |

Share of the error variance explained by all ERA5 of the day, at 36-46 / 48-56 / 58-66 / 68-76 km: T on MLS 50 / 39 / 17 / 24 %, T on SABER 44 / 33 / 15 / 17 %,
u 46 / 50 / 38 / 22 %, v 50 / 53 / 43 / 24 %. MLS explains about 48 % of the SABER error at all heights: the best practical ceiling for T.
On MERRA-2 wind: u -23.7 %, v -20.2 % at 0 d; -0.3 and -0.4 % at 5 d. DEV agrees in sign and size at 0 d.
Satellite files on disk are about 10 days apart, so satellite ages of 1, 3, 7 and 14 days **could not be tested**.

**Hours matter for T** (`p8_gap.log` A): ERA5 at the site 0 h old against 12 h old gives T -29.5 against -14.6 % (MLS) and -23.8 against -11.9 % (SABER).
u goes from -23.1 to -19.3 %, v from -15.2 to -17.5 % (a daily-mean-like truth). Part of the T loss may be the daily tide; not separated.

**The gap between 1 and 14 days** (`p8_gap.log` C). MERRA-2 minus net, k days earlier, as predictor of today's: 44 and 48 N, October-March, 3 fit winters,
interval over 10-day blocks. Base here = net plus a constant per level. This is also the test of "how long do the net's own misses live".

| Age | 6 h | 1 d | 2 d | 3 d | 4 d | 5 d | 7 d | 10 d |
|---|---|---|---|---|---|---|---|---|
| T | -46 | -25 [-31, -19] | -12 [-16, -7] | -9 [-12, -5] | -5 [-9, -1] | -3 | -1 | -1 |
| u | -34 | -16 [-21, -10] | -9 [-13, -3] | -2 | -1 | -3 | -1 | 0 |
| v | -25 | -17 [-24, -11] | -7 [-12, -1] | -5 [-10, -1] | -4 [-7, -1] | -3 | +3 | -1 |

At 36-46 km the T gain is gone after 2-3 days; at 58-76 km it lasts 3-4 days.

## Faults
| # | Fault | Size (m) | Who notices | Cause | Fixable? |
|---|---|---|---|---|---|
| 1 | Mean T | rms 7-9 K on MLS, 7-11 K on SABER | density above 40 km | wave phase and vortex strength above 34 km not in the inputs | only with data of the day |
| 2 | Mean u, v | rms 13-18 m/s (net), 13-19 (served) on balance wind | wind users 40-76 km | same | same |
| 3 | u too low at 68-76 km | rockets +20.8 m/s, 1969-88, few reach this height | entry corridors | other decades or real; not separated | open |
| 4 | v at 68-76 km | rockets +15.2 m/s, same limits | same | perhaps the tide (launch hours differ by station) | known, tide PASS in `physics_instr.md` |

## Experiments (rules in each script before its run)
| Test | Judge | Result (m) | Verdict |
|---|---|---|---|
| T1 sources by age | MLS, SABER, balance wind | above | same day PASS; 5 d and older KILL |
| T1b B: gap on lidar | lidar | only 1-4 matching days | **not answered** |
| T2 late data on lidar, 44-48 N | lidar, 139 nights, 3 winters | ERA5 5 d + clock -2.2 [-3.9, -0.5]; SABER last pass -2.1 [-3.4, -0.8]; MLS last pass -1.0 | FAIL (rule 5 %), small but steady; DEV -3.2 for ERA5 |
| T3 warming's trace travels down | MLS, SABER | level above beats same level by 0.2 / 0.1 % at 10 d | KILL |
| T4 balance wind 10-30 d old, u and v | balance, MERRA-2 | -0.4 to +0.4 % | KILL |
| T4 v turned by the day's 10 hPa wave phase | balance / MERRA-2 | v -7.9 [-9.2, -6.7] / -1.2; u -3.4 / -0.9 | not a pass: MERRA-2 hardly agrees; 5 d old -0.7 |
| T5 two-state mixture, any date | MLS, SABER, MERRA-2 | T +0.10 and +0.15, u +0.4 to +0.6, joint +0.1 to +0.4 | KILL; the own column tells the state only 11 % of the way |
| T6 linear corrector on the planned wind blend, any date | rockets, cross-check | below | KILL |

**T6, a warning worth keeping** (`p9_cross.log`). Against its own kind of truth the corrector looks like a breakthrough: u -10.8 % and v -7.4 % on balance wind,
u -9.6 % and v -13.5 % on MERRA-2, winters left out. On 1,514 winter rocketsondes poleward of 50 N (6 stations, 62 station-winters, nobody fitted on them)
the average of both correctors gives u -1.6 % [-3.8, +0.3] and v +0.1 % [-1.9, +2.0]. Fitted on MERRA-2 and judged on balance wind, v is -0.6 % [-3.6, +2.4].
Most of the gain was a habit of one data set. Best variant (new weights only, u, fitted on balance wind): -2.3 % [-4.2, -0.5], 3 of 6 stations. Not worth shipping.
Limits: rockets are from 1969-88 and got a noisy input column, so a small real gain could be hidden.

**Void first runs, logs kept:** `p5_v_void.log`, `p6_mix_void.log`, `p8_gap_void.log` (B and C). All lost rows where MERRA-2 ends below 76 km. Code repaired, rules unchanged.

## How this fits with other reports
- `wild_waves.md`: T from MLS 5 days old helps below 50 km (-12.5 % at the poles). Its base sees only the column up to 18 km. With a perfect 18-34 km column,
  as here, most of that gain is gone. For a real user the truth lies between; **not measured**.
- `wild_waves.md`: rocket wind 4-6 days earlier cut u by 16.6 % (34-50 km) at all latitudes and seasons, against station climatology. Not in conflict: weaker base, no winter-pole selection.
- `wild_waves.md`: GFS T at 34-50 km is -31 % at 24 h and -23 % at 120 h on MLS, 3 satellite dates. A forecast of today is worth more than an analysis of 5 days ago.

## Proposals, ranked
1. **Analysis or forecast field at the site as a second estimate above 34 km** (now-cast and forecast modes only; new ability there).
   Why: the only source that moved the mean. Weights per height fitted against satellites, never against the analysis itself, so model drift above 60 km is damped.
   Smallest next test: past GFS dates in winter, leads 0, 24, 72, 120 h, |lat| >= 50, base = the served chain with its real members.
   Pass, for each lead apart: >= 5 % at 36-70 km on T of MLS and of SABER and on u or v of the balance wind, interval over winters below 0, no band worse by 1 %.
   Kill a lead: < 2 %, or worse on either satellite. Cost: CPU, days. Risk: model top and model changes; ERA5 numbers are not GFS numbers.
2. **For a now-cast without a fresh analysis: carry the net's own miss forward,** faded, for at most 3 days (T) or 2 days (wind).
   Test on lidar nights in a row or daily satellite files. Pass: >= 5 % at the real delay on a non-MERRA-2 judge. Kill: < 2 % at 2 days.
   Only worth doing if proposal 1 is not possible: it needs a recent analysis or profile anyway.
3. **Rule for the project: no wind corrector or weight above 34 km is accepted on MERRA-2 or balance wind alone.** Rockets must agree. T6 is the reason. Cost: none.
4. **Any date:** leave the mean, keep an honest spread (already planned, five-number spread). Do not spend more on correctors that use only the own column.

## Killed
Late data of 5 days and older; warming clock; downward travel; old balance wind; two-state mixture; own-column corrector on the planned wind.
Nineteen ideas with their ranking are in `ideas_before_tests.md`; the draw (seed 20261223) is in `p0_draw.log`.

## Not checked
- The whole-hemisphere inverse problem from many stations' 18-34 km columns (idea 7) was **not run**. An indirect hint against it for T: perfect waves 0-3 at 10 hPa
  (about 31 km) of the day give only 0.5 %; for u 3 % and v 7 %. A full 18-34 km field could hold more.
- Analog dates (4), heat-flux build-up (9), thresholds (3, 12), vortex-edge coordinate (13): not run. They reuse the same 10 hPa state, but non-linear use of it is untested.
- Reversal clock in the south: the cache has no southern reversal. Warmings are few, so a gain limited to the weeks after one could hide in the average.
- Members in place of a perfect 18-34 km column; delivery delays of ERA5, MLS and SABER; whether MLS still runs (from memory it is near its end).

## Data that would decide something
- GFS forecast files for winter dates that match satellite days: open, no login (as noted in `wild_waves.md`); size not measured. Decides proposal 1.
- Daily MLS or SABER T for a few winters: needs a login for MLS (g); size not measured. Decides ages 1-7 days on an independent judge.
