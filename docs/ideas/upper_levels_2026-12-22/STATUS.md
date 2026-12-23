# Upper-level run, 18-80 km: state

Started 2026-12-22 13:30 CST, ends about 2026-12-23 09:30 CST. Checkup every 30 minutes. Brief and rules: `CHARTER.md`.

## Goal
The 18-80 km part highly accurate; at least one breakthrough (5 % better on a score that matters, or a new ability). Test one 0-80 km model against the chain (0-18 km members -> strat_ext -> F1a).

## Limits
C: keeps at least 15 GB free (44 GB free at the start). Downloads go through the queue session: no logins, no user help, no 2024+ data. GPU and training go to the queue as plan rows with rules set beforehand. Forecast-mode search is paused.

## Running
| agent | question | state |
| --- | --- | --- |
| carry_over | how 12-18 km errors travel up, and fixes | finished, `carry_over.md` |
| strat_18_34 | faults of the 18-34 km layer, varied models | finished, `strat_18_34.md` |
| upper_34_80 | 34-80 km against MLS, SABER, lidar | finished, `upper_34_80.md` |
| missed_issues | audit of the served path to 80 km, open checks | finished, `missed_issues.md` |
| one_model | a single 0-80 km model: feasibility and small prototypes | finished: no, keep the chain; `one_model.md` |
| wild_waves | ideas from waves, signals, dynamical systems, inverse problems | finished 18:20, checked against logs |
| geometry_stats | ideas from geometry, transport, statistics | finished, `geometry_stats.md` |
| physics_instr | ideas from middle-atmosphere physics, chemistry, instruments; rocketsondes | finished, `physics_instr.md` |
| winter_pole | mean near the winter poles from outside information | done 19:14, `winter_pole.md` |
| smooth_waves | waves for single members, drawn smooth in height | finished 18:41, `smooth_waves.md` |
| last_week_state | last week's state on the real chain (s1.172) | launched 18:30 |
| qbo_levels | seven QBO levels, tropics only (s1.174) | finished 19:20, `qbo_levels.md` |
| shared_state | errors shared by many stations | launched 18:05; its filter fits are running, five more scripts follow |
| steered_waves | waves above 34 km shaped by each member's own wind; aims at the 36 km join and the weak rare shears | finished 19:20, `steered_waves.md` |
| other_fields | analogies from other fields | finished, `other_fields.md` |
| main | served wind above 34 km against rocketsondes (`scripts_main/rocket_wind.py`, pass rule in the script) | finished: v spread PASS, v F1a weight PASS, u spread PASS, `rocket_wind.md` |
| main | real IFS 50 hPa forecasts as input above 18 km (`scripts_main/fc50_*.py`, pass rule in the script) | finished: PASS at 19-22 km outside the tropics, `forecast_50hpa.md` |

## Facts found
- `era5_ml` covers 1991-2023 (every 5th day, 00/12 UTC, global, u v T, model levels 1-62), so a whole-column model needs no download (headers checked for 2010-01 and 2021-01).

- JAWARA (reanalysis from the ground to about 110 km, Sep 2004 to Dec 2023, assimilates MLS, SABER and SSMIS): its download page says an approved login is required. Parked: needs an account from the user. Six-hourly T, u and v are 0.94 GB each per month (netCDF), so one month in each of 12 seasons/years is about 34 GB; a trial would have to be a few months.

## Results
50 hPa forecasts as input (`forecast_50hpa.md`): u -5 to -7 %, T -7 to -8 % CRPS at 19-22 km outside the tropics up to 5 days; nothing above 27 km in the north.

Audit (`missed_issues.md`, 13 issues). Checked in the code by the main session: the QBO table stops at 2026-01-01 on purpose (2026 lock), so it stays; F1a uses whole-month steps. The rest is the audit's own measurement, not rechecked yet:
- later dates get a guessed QBO: tropical u CRPS at 23-26 km +39 % at 3 months, +104 % at 12 (2 stations); dates before 1980 crash;
- forecasts pass nothing above 18 km to the upper layers, although IFS has 50 hPa;
- jumps at month edges up to 12 K and 32 m/s at 36-80 km;
- pressure, density and temperature disagree by 1-9 % at 70-85 km;
- wrong F1a inputs at high ground; relative humidity held constant above 18 km.

34-80 km (`upper_34_80.md`; offline emulation, not the served chain; main session checked the v numbers in the log): v spread above 34 km is far too small (honest spread CRPS -6.6 % on balance wind, with F1a weight 0.25 -10.3 %); no spread and 4.5-6.5 % too much density above 85 km; F1a copied a MERRA-2 temperature bias; members lack 1/2 to 2/3 of the 4 km waves.

Rocketsondes 1969-88 decoded (`scripts_main/rocket_parse.py`): 22,933 soundings, 23 stations 38 S to 77 N, wind to 60-80 km. First independent wind reference above 34 km, tropics included.

Queue result s1.138 (reported by the queue session, not rechecked here): three noise matrices at 24-34 km PASS on stack a, TIE on b and c; 2 km step CRPS -1.6 to -3.6 %; opt-in; refit for the final strat bundle (MASTER_PLAN 0wt).

One 0-80 km model (`one_model.md`): within 0.5 % of the chain, FAIL; not worth building for climatology.

Served wind against rocketsondes (`rocket_wind.md`): v spread is 3 to 10 times too small above 34 km; an honest spread gives v CRPS -14.7 %, with F1a at weight 0.25 -18.3 %; u -4.6 % with a wider spread. Offline copy of the chain. Trap: `LNP` in the rocket file is ln(hPa), F1a needs ln(Pa).

18-34 km (`strat_18_34.md`; main numbers checked against the logs): the main fault is an error shared by many stations for weeks (warmings, QBO phases). Recent misses of other stations: u -3.3 % (tropics -10.8 %), needs live balloons. A shared monthly error makes ranges of monthly means honest. Eight noise matrices beat three, but not at 35-55 degrees in the joint score.

Plan: Lane E, s1.158-s1.169, written 14:30.

## Agreed with the queue session (13:33)
- It messages results (id, PASS/FAIL/TIE, numbers, evidence path) once the upper-level lane is in the plan.
- It starts a download only if free space minus the expected size leaves at least 15 GB on C: (user rule); upper-level downloads count against the same space, and warns before a 20 GB RAM job.
- Idea method: `idea_methods.md`.

## Update 18:10
- 14:30-18:00: no work, usage limit. Interrupted agents were resumed from their saved files; their scripts were scanned first (no 2024+ reads, no network use, no deletions).
- Committed: 18-34 km report, rocket winds, Lane E, `other_fields.md`. Queue session told about Lane E.
- Other fields (`other_fields.md`; main table checked against the log): no breakthrough. SABER is nearer to the lidar than MLS above 48 km. Correcting T only where both satellites agree passes, small (lidar -2.2 %, SABER -3.8 %, MLS tie).
- Interim, not reviewed: a daily tide for v seems to add to the F1a weight on rockets (even years: v -8.5 % at 15 degrees and poleward with weight 0.5 + tide; tropics -16 % with weight 1). This may change the weight in s1.158.

## Update 18:15
- Geometry and statistics finished (`geometry_stats.md`; numbers checked against its logs; offline copy of the chain, not served members).
  - Five numbers per variable replace the 336-number spread table and are slightly better (DEV u -0.6 %, v -2.1 % on MERRA-2; rockets only -0.1 to -0.4 %).
  - v with F1a at weight .5: rockets -3.0 % against weight .25 with the table, balance wind -1.1 % [-1.8, -0.3]. The weight was picked after seeing the rockets, so only the balance wind is a clean check.
  - Wave term: 90 % range holds .87-.92 of real rocket winds at stations and years not used (today .38-.72 for u, .12-.61 for v). It costs 1-6 % against the smooth references, and part of it is rocket sensor noise. Option, not a default: the user decides.
  - Failed: rocket climatology for the tropical mean, wind-frame corrector (no help at the winter pole), error ellipse, heavy tails as a score, u weight by distance.
- s1.158 and s1.159 will be changed once, after the physics agent's tide and weight answer.
- Launched: winter-pole mean from outside information, and the wave term drawn as smooth waves in height.

## Update 18:20
- Physics and instruments finished (`physics_instr.md`; the tide and weight numbers were checked against `t5_ship.log`; offline copy of the chain).
  - Daily tide in v: PASS. Rockets -4.7 % on top of the spread table, 12/12 stations; a ground radiometer of 2017-18 shows the same tide. Table + tide + F1a weight .25: -20.9 % against today.
  - Weight: rockets alone would choose .5 to 1, the MLS balance wind does not accept .75. Plan: .25 first, .5 only if better on both.
  - Failed: SABER + MERRA-2 table for tropical u; the bias it fixes belongs to the layer without F1a. MSIS year trend: 2 %, held.
  - New gap: a 12 h tide our tables cannot hold (s1.171).
- Plan: s1.158 and s1.159 changed before any run; s1.170 and s1.171 added. s1.172-s1.174 added 18:30. s1.175 added 18:44. Next free id s1.176.

## Update 18:30: wild_waves
- The upper air remembers its state for 5-10 days and the chain does not use it. Linear offline tests only: T on MLS -13 / -10 % (18-34 / 34-50 km), rocket u -16.6 / -12.2 % (34-50 / 50-65 km). Live mode only, nothing for a date months ahead.
- ERA5 used above 50 km is a false win (+9 to +36 % on MLS).
- GFS at 18-50 km looks strong but has 3 satellite dates. Seven QBO levels help tropical u, harm 20-55 degrees by 1.3 %.
- Rows s1.172-s1.174. Next here: last week's state on the real chain, and the QBO refit with a latitude fade.

## Update 18:50: smooth waves, first Lane E results
- Smooth waves (`smooth_waves.md`; main numbers checked against its logs; offline copy of the chain): the spread missing above 34 km is mostly real air, not rocket noise. A wave draw sized from SABER temperature alone holds .87-.93 of rocket winds at stations not used. Against the five-number spread it gains only 1.5 % (u) and 4.6 % (v) on 2 km changes: no breakthrough, an option for loads and realism.
- Never add independent noise per level: 1.8 % of layers become unstable (SABER .07 %). Today's members lose 60-70 % of their roughness at 36 km; the join is not solved.
- Rockets are about 40 % smoother than balloons at 28-32 km, cause unknown, so wave sizes are more likely too small than too large.
- Queue session: s1.158 (a) v TIE (rockets -13.6 %, balance wind -1.7 % with the range reaching 0), s1.159 u table PASS (rockets -6.2 %). GFS dates for s1.173 downloading, then the tide subset for s1.171.
- Row s1.175 (wave draw) added.
- Queue session, 0ww (v numbers and u rocket numbers checked against its json): the five-number spread wins for u (rockets -6.8 % against served). For v it beats the table (rockets -0.7 %, balance wind -1.5 %) but covers .793 of rocket winds, under the .80 floor, so the table stays. Advice sent: do not scale to .80 on MERRA-2 rows, where coverage is probably already higher (.855 on DEV); go on to the tide arm. v at 68-76 km is still 6-7 % worse than served on balance wind.

## Update 19:20: winter pole
- The missing mean above 34 km near the winter poles is the state of the air on the same day (ERA5 of the day: T -16 to -19 %, u -26 %, v -29 %). It is worth 1-2 % after 5 days. No fix for the any-date mode; a now-cast or short forecast can gain a lot. Main numbers checked against the logs.
- Warning: a wind corrector that gains 7-14 % on its own truth (MERRA-2 or balance wind) gave -1.6 % (interval reaches 0) and +0.1 % on 1,514 winter rockets. Proposed rule, not adopted: no wind corrector above 34 km without agreement from rockets.
- All 48 GFS files for s1.173 are on disk (24 dates, 24 and 120 h). The test is being run here.

## Update 19:30: QBO net passes, steered waves fail
- QBO levels (`qbo_levels.md`; checked against its logs): a second net for the tropics with seven QBO levels, faded into the shipped net at 15-25 degrees, makes tropical u at 27-34 km 19.9 % better and changes nothing else. Works with a known QBO or a forecast up to 6 months ahead; for later dates no gain and no harm. Row s1.174 now holds this form.
- It does not clearly reach 36-46 km. A perfect 18-34 km layer would be worth 17-20 % there, so the 18-34 km error does travel up.
- Steered waves (`steered_waves.md`; checked): the own wind sets only about a fifth of the reachable wave size, and even a perfectly known size would gain 0.2 %. Closed.
- GFS test s1.173: rows for 24 dates being built, `scripts_gfs_24dates/`, rule written before the first score.

## Update 23:10: GFS, last week's state and balloon filter pass offline
- GFS at 18-34 km into F1a (s1.173, 24 dates): T at 34-50 km -34.5 / -20.6 % at 24 / 120 h (corrected 2026-12-23). `gfs_24dates.md`.
- Last week's state (s1.172): T -12.7 / -8.4 / -4.4 % at 18-34 / 34-50 / 50-65 km, rockets u about -9 %. `last_week_state.md`.
- Balloon filter (new row s1.176): u 23-34 km -11.9 % at 1 day on 45 unseen stations. `shared_state.md`. Failed above 36 km: a MERRA-2 T gain of 12 % is 1 % on SABER.
- s1.164 (one offset per station and month) confirmed again: the 90 % range of a monthly mean holds .50-.61 today, .90 with it.
- All of these but s1.164 are live or forecast modes. The any-date output gains only from s1.174 (QBO) and Lane E.
- The two agents were stopped by the usage limit; the main session read their logs and wrote the reports. Since 23:00: few or no agents, on the user's request.

## Update 23:15: 12 h tide closed
- s1.171 step 1 FAIL: the MERRA-2 12 h table removes under 10 % of the radiometer's 12 h swing at both sites. `halfday_tide.md`. The daily tide table stays.
- An old MLS temperature map was already tested across instruments (`scripts_last_week_state/l7_move_and_mls.log`): 10 days old it gives about -2 % on SABER at 50-76 km. Not worth a row.

## Update 2026-12-23 00:45: any-date draws and smoothness (`any_date.md`)
- Map up to 46-48 km as input: -1 % on SABER against a 3 % rule. A surrounding map is closed as a dead end for T.
- New fault: members above 34 km hold only 4-34 % of the real 2 km T step variance (winds 4-44 %). Bad for loads and vehicle runs.
- Learned T shape: 2 km steps -7 to -8 % on SABER, -6.9 % on rockets, +2 to +4 % worse on lidar. Row s1.179, opt-in, after s1.177. The rocket judge was added after the lidar failure.
- Any-date ranges are too narrow (.78 of 90 %); extra spread fixes winds of the raw net, T narrowly misses the rule on lidar.
- T and u of short waves go together in the tropics (+.21 to +.30, 2 km apart); too small to matter much.

## Update 2026-12-23 00:55: a fault in the GFS test, and same-day satellite passes
- **Fault, mine:** the GFS files of the 24-date test start at 70 hPa, so most columns had no value above 34 km and were dropped silently. Repaired: T at 34-50 km -34.5 / -20.6 % (was -52 / -34 %). Still a PASS; it now agrees with the 3-date test. The build of s1.173 needs GFS levels from 200 hPa up.
- Satellite passes of the same day, 4 h old: T at 50-70 km -8.1 % on SABER, -7.7 % on top of GFS. PASS, now-cast only, row s1.180. `yesterday_state.md`.
- Lidar reruns with both sites instead of one: no verdict changed.

## Next
1. Queue session: build s1.174, s1.173, s1.172, s1.176, s1.164; report results.
2. Here: new ideas and new faults, any-date mode first.

## Update 23:45: the training truth holds an instrument pattern
- MERRA-2 T above 34 km jumped in August 2004 by the MLS height curve; SABER and ground lidar both see it. F1a (T trained on 2005+ only) learned about two thirds of the MLS-era curve.
- One number per level takes it out: T CRPS 36-70 km -7.6 % on SABER, **-11.0 % on independent lidar, 5 of 5 sites**. PASS after one repair (nothing below 45 km).
- Rows s1.177 (serve it) and s1.178 (retrain without it); s1.169 and s1.170 replaced. Report: `instrument_pattern.md`.

## Update 23:35 (winds)
- Average wind above 36 km: three ideas FAIL on rockets (SABER pattern, fading F1a out, F1a departures on the balance mean). The served half blend stays. No plan row. See `wind_mean_referee.md`.
- Rocket winds are not spoiled near the sounding top equatorward of 45 deg; poleward of 45 deg above 66 km the judge is doubtful.

## Update 23:55: ozone closed, error budget
- The 2004 ozone step is real but worth under 0.2 % in T. Closed.
- What is left of the T error above 34 km: 59-75 % large waves of that day, 14-28 % small-scale and noise, 4-11 % fixed seasonal mistakes (14-28 % in summer poleward of 50 deg). `ozone_and_budget.md`.

## Update 2026-12-23 00:10: season map and weather map
- A season x latitude T map on top of the height curve: SABER -2.8 / -3.1 %, lidar +2.8 / +2.0 % worse; with daily-cycle terms the same picture. The instruments disagree on the seasonal pattern. Closed.
- A surrounding weather map at 18-34 km (live modes only) helps for real, but little: -2.5 % on MERRA-2, -1.3 % on SABER; the rule asked for 5 and 3 %. `map_in.md`. Open: the same map at 34-48 km.
- Running: the any-date mode end to end above 34 km (drawn columns instead of true ones), never scored before.

## Update 2026-12-23 01:10
- **s1.177 (T height curve): FAIL (0x3) by its preset rule**, yet T CRPS at 36-70 km is 5.5-6.8 % better on SABER and 10.7-12.7 % better on lidar, all 5 lidar sites. The two rules it failed cannot be met by a perfect forecast: 24 perfect members cover .831 of the truth with the 5-95 % range (rule .85), and .24-.29 % of the real 2 km layers are steeper than 9.8 K/km (rule 0). Row s1.181 proposes a re-check with a corrected rule; the user decides whether it counts. `scripts_short_waves/v0_rule_check.py`.
- Other verdicts that used a coverage rule were checked: none changes.
- Density spread above 34 km: closed, the ranges hold. Search for more silently dropped values in the saved rows: no new fault.
- **New gap: nothing finer than the model levels exists above 18 km.** Rockets show 1 km wind steps growing from about 2.5 m/s at 22 km to 3.3 (30 km), 5.5-6 (50 km) and 8 (62 km). Reported rocket levels are 0.4-0.6 km apart up to 46 km and about 1 km above 55 km, so 1 km steps are real there and finer ones are not. Test with balloons at 18-32 km in progress (`scripts_short_waves/w1_extract.py` holds the rule).

## Update 2026-12-23 01:25: detail layer above 34 km
**WITHDRAWN (01:40): the CRPS, range and step-size numbers of this section are wrong.** w6/w7 read the second saved array of `rocket_served2.npz` as a spread; it is the F1a mean wind. Corrected numbers and the reversed verdict are in the next section.
- Idea: keep the 2 km levels as they are, add a random part at the heights between them, sized by rockets (belt x season, patchy sizes), tested on rocket stations left out of the fit (`scripts_short_waves/w5_mid.py`, `w6_detail.py`, `w7_detail_season.py`; rule in the docstrings).
- **Verdict: the preset rule is not met** (R1 asked for 5 % on both winds). 40-64 km, 1 km wind step CRPS: u -2.7 % [-3.3, -1.9], v -12.9 % [-13.4, -12.5]. Wind at the in-between heights: u -0.7 %, v -4.0 %. The other three rules are met; drawn sizes match unseen stations within 6 % at the 50 / 90 / 99 % points. The second form is the one allowed repair.
- Why u gains less: its 1 km step range ends at .84, and 24 perfect members give .831, so there is little left to win. The v range ends at .66: the served v spread between levels is still too small.
- **For flights it is a new ability:** the size of the 1 km wind vector step at 50-64 km goes from .56 / .75 / .77 (50 / 90 / 99 %) of what rockets saw to .92 / .96 / .91; at 40-50 km from .65 / .91 / .99 to .95 / 1.09 / 1.10. At 36-40 km it is somewhat too strong (1.03 / 1.19 / 1.24).
- Balloons (first months read) say rocket wind sensors report only about .6-.9 of the 1 km wind change at 20-32 km, so the rocket-based sizes are more likely too small than too large.

## Update 2026-12-23 01:40: one joint wind draw above 34 km (replaces three patches); detail layer corrected
- Test bed: 9,000 rocket flights 1969-88, scored only at stations left out of the fit; every arm gets the same 24 members with the same realistic input error at 28-34 km. Rocket winds only, 93 % northern half.
- **Joint draw** (`w9_fair.py`): the whole 36-64 km wind profile, u and v together, 1 km steps, drawn from rocket covariances given the member's own 28-34 km wind. Against the present best option (five-number spread, s1.158 a2), 40-64 km, u and v together: wind -1.5 % [-2.1, -0.8], 1 km step -8.8 %, 2 km step -7.1 % [-7.6, -6.6], 5 km step -2.6 % [-3.0, -2.2], profile energy score -1.6 % [-2.1, -0.9]. Ranges of wind and of every step .83-.85 (five: steps .41-.71; perfect 24 members: .831).
- **It repairs the join at 36 km:** profile roughness there drawn / seen .99 (u) and .95 (v); served now .27 and .03, five .60 and .44. The drawn link between the wind change below and above 34 km matches the rockets within .07.
- **Verdict: the preset rule is not met in one point** (5 % was also asked for the 5 km step). P1, P3, P4, P5 are met. The part of the wind above 40 km that the wind below 34 km can tell is small (4-13 % of the variance), so the gain is in shape and spread, not in the mean.
- An earlier run (`w8_joint.py`) showed -12.5 % on u. It does not count: its joint arm got better inputs than the others.
- Border-free form (`joint_wind.py`, `w11_blend.py`, bundle `joint_wind.npz`): no jumps at latitude or season borders, equal or up to .4 % better than the cell form; its own rule is met.
- **Detail layer, corrected (`w10_detail_fair.py`): its preset rule is met.** 1 km step u -6.5 % [-6.8, -6.2], v -9.1 % [-9.5, -8.7], in-between heights not worse, sizes within 6 %. The size of the 1 km wind vector step still stays at .68-.76 of the rockets, because the 2 km levels under it are too smooth. The joint draw is better on each line and gives 1.10-1.19 / 1.04-1.12 / .98-1.07 (50 / 90 / 99 %), .83-.86 at 99.9 %, so it goes to the plan (s1.182) and the detail layer does not.
- Limits: no rockets after 1988 and few in the south; above 64 km the old spread stays; needs the check on real served members.

## Update 2026-12-23 01:55: 19-34 km members had the wrong roughness by place; learned links repair it
- **Fault (new part):** the 19-34 km sampler uses one height-to-height correlation matrix for the whole globe. Whole-globe averages look fair, but by belt the 2 km steps are .76-.87 of the balloons in the tropics (v, T: too smooth) and 1.16-1.76 poleward of 50 deg (too rough). The three-matrix opt-in (s1.138) mends mid-latitudes, leaves the tropics at .70-.91 and T near the poles at 1.22-1.40, and its whole-profile log score in the tropics is worse than the default (-.45 to -.73 per profile).
- **Test 1, tables by belt x spread (`x2_links.py`): rule missed** in two points (u 30-34 km no better than s1.138; T poleward of 50 deg 1.13-1.21).
- **Repair, one: a learned smooth mix of six matrices (`x3_mix.py`), rule met.** Fit 2012-19 on even stations, judged on odd stations. 2 km step CRPS against the default: 24-30 km -2.7 / -2.8 / -2.8 %, 30-34 km -4.4 / -4.2 / -3.9 % (u, v, T); against s1.138 -1.1 to -1.3 and -.9 to -1.6 %. Step sizes .92-1.08 in all 27 cells. Log score +2.9 / +3.1 / +4.9 per profile by belt.
- On 2022-23, which the sampler never saw: -2.4 to -2.9 and -3.9 to -4.6 %; sizes .92-1.09, except T poleward of 50 deg at 1.09-1.14.
- 3 or 12 matrices give the same picture (3: u at 30-34 km only level with s1.138).
- **Second instrument:** draws started from 2,403 high-resolution balloons (2017-18): 2 km steps .90-1.20, T near the poles 1.17 / 1.12 / 1.03 (default 1.24 / 1.22 / 1.09), tropical v .96-1.00 (default .78-.91). Tropical u gets a little too large there (1.07-1.20, default 1.02-1.12; only 1,247 profiles of all belts reach 30 km).
- Limit: gains are in the shape of each member; per-height ranges and means do not change by construction. To the plan as s1.183.

## Update 2026-12-23 02:45: above 18 km a corridor flight sees the same random weather everywhere
- **Fault (new):** `corridor.py` gives every anchor and launch hour the same seed above 18 km. Members then differ between two places only through their means and spreads: .07-.35 of the seen difference at 19-34 km (balloon pairs), .06-.31 at 36-76 km (T, two SABER scans of one day). Matters for long tracks and for launch windows of hours to days, little for a near-vertical ascent.
- **19-34 km** (`c1`-`c4`; fit 2016-19, judged 2020-21): learned fields with a reach that depends on place, season and predicted spread, plus planetary waves. Difference CRPS 100-1000 km -23.5 to -25.7 % against one seed. **Preset rule missed:** 14 size cells outside .90-1.10 (all .86-1.15), and not 5 % below independent draws at 20-24 km for all variables; the seen link there is too weak for that. 2022-23: -23.5 to -25.8 %, sizes .88-1.23.
- **Above 34 km** (`u1`, fit 2005-17): T at 40, 50, 60, 70 km -24.3 / -24.6 / -25.2 / -26.1 % against one seed, -7.9 / -9.0 / -8.7 / -7.0 % against independent draws, sizes .92-1.06. **Rule met**, 2022-23 the same.
- **Hours** (`u2`, lidar nights, Nov-Mar): link after 24 h .75 / .70 / .50 / .64 at 40 / 50 / 60 / 70 km, after 48 h .44 / .29 / .49 / .53: near the 57 h the corridor already uses. Outside winter 40-50 km holds longer (.83 / .59 at 24 h).
- **Is a plain kernel enough?** Above 34 km yes (`u3`: .6-1.4 % worse, sizes .92-1.27). At 19-34 km no (`k1`, rule missed: sizes to 1.76 at 30 km, up to 3.5 % worse).
- `corridor_noise.py`: reference code. Its own checks: first anchor bit for bit the served draw, each column keeps unit spread and no false links between heights, links between anchors as asked, all within sampling error. Not yet run through the product. To the plan as s1.184.
- **Also checked:** learned mix of height links for T above 34 km (`l1`): rule missed, .5 % at the 2 km step, closed. Join at 34 km (`l2`) and at 18 km (`l3`) is healthy: step sizes drawn / seen .92-1.10.

## Update 2026-12-23 02:30: rare extremes come too often in the real air, 19-76 km
- **19-34 km (new):** with the true 16-18 km given, balloons leave the drawn 99.8 % range .45-1.31 % of the time for wind (right: .20 %), worst poleward of 50 deg. Two causes: wind spread 5-10 % small in every year, fit years too (`t2`), and mild heavy tails that the whole column and u, v share: calm and stormy days (`t3`).
- **Repair:** one extra random number per member scales its whole departure (`heavy_tails.py`). First rule (45 single cells) missed, 29 of 45; one repair with pooled groups met: tail loss -9.9 % [-11.8, -8.0], CRPS -.06 %, shares .12-.45 %. 2022-23: -9.0 %. To the plan as s1.185.
- **What it cannot mend (`t4`):** 2022-23 tropical u (mean .5 spreads off, 1.0 % beyond) and T (-.3 spreads). Probably the wind oscillation phase and the cooling after the January 2022 eruption; not tested.
- **Above 34 km (`t6`, SABER 2020-21):** the served T spread is 1.1-2.9 times too small, and SABER leaves the 99.8 % range .5-33 % of the time (right: .2 %). With the s1.177 curve and spread factor: .0-2.5 %, sizes .82-1.27. This is a safety argument for s1.177 / s1.181 that its rule does not count. SABER's own error is part of the seen spread; true 34 km input given.
- Slip caught: the first run of `t1` read the wrong two of the three outputs of the F1a helper; all other scripts were checked and use the right ones.

## Update 2026-12-23 02:40: rare winds and shears above 34 km, against rockets
- `w12_extremes.py`, same 9,000 flights, same noisy inputs, 24 members each as `w9_fair.py`. Levels drawn per cell (belt x season) over all members and flights, so a well-made draw is passed 1.0 % and .20 % of the time. A look, no rule set.
- **Served:** the 1 km wind shear of a rocket passes the drawn 99 % level 48-62 % of the time, the 5 km shear 18-33 %, wind speed at 52-64 km 6.0 %. Largest wind speed of a column at 36-55 km is .80-.84 of the seen one, largest 1 km shear .20-.23.
- **Wider spread (s1.158):** speed 2.0 % at 52-64 km, 5 km shear 5.5-10 %, 1 km shear still 27-38 %.
- **Joint draw (s1.182):** speed .3-.7 %, 5 km shear .8-.9 %, 1 km shear 1.3-1.4 % (99.8 % level: .42-.52 %). Largest speed .99-1.05, largest 1 km shear .91-1.04. No extra repair needed; 1 km shears beyond the 99.8 % level still come about twice too often.
- Limits: rockets 1969-88, their measuring noise is part of the seen 1 km shear; only columns complete at 36-55 km (7,852) in the largest-value numbers.

## Update 2026-12-23 02:35: the tropical wind miss of 2022-23 is the wind oscillation; three stations with impossible T
- `t8_qbo_dev.py` (small net copies fitted to 2014, <= 20 deg, 3 seeds): the seven-level tropical net (s1.174) takes the mean u miss of 2022-23 from +.37 / +.23 / +.17 to +.11 / -.08 / -.07 spreads at 24 / 28 / 30 km and the share beyond the 99.8 % range from .57 / .71 / .53 to .51 / .28 / .16 %. So the remainder of the rare-extremes item for tropical u is the oscillation phase, and s1.174 is its fix. At 34 km the share rises (.15 to .97 %, few values). T is not helped (-.42 spreads at 28 km); the eruption stays the likely cause, untested.
- **Bad truth (`t9`, `t10`):** stations 713 and 714 (14-15 N, 14-17 W, Sep 2020 - Oct 2021) report T at 32-34 km 28-37 K too cold in every balloon, station 881 (24 N, 16 W, spring 2018) at 34 km about 16 K. About 70-80 balloons of 641,000, so no effect on past results worth a rerun; but they alone gave 4.2 % of the tropical 34 km T values of 2020-21 beyond the 99.8 % range. Suggested filter: drop T at 32-34 km for these station-periods. Other flagged station-quarters are single heights, few balloons, or real (Antarctic warming of 2019).

## Update 2026-12-23 02:55: a real detail layer for 18-34 km (s1.186)
- **Fault:** between 18 and 34 km the product is a straight line between served heights. It holds .04-.11 (wind) and .20-.24 (T) of the 100 m step variance of raw 1-2 s balloons and no cell with Ri < .25 (real air: 3 %).
- **Growth law tried first (`w4`):** short waves scaled by stability alone narrowly missed its rule (1 km waves .69-.84 at 28-32 km); waves growing with thinning air are wrong by a factor 2.5-4. Short waves are close to saturated from 18 to 34 km: about 1.3 m/s and .45 K at 100 m.
- **Version 1 (`y1`)** normal wiggles: sizes right, rare wind steps 2.7-2.9 times too many, rare T steps nearly absent. FAIL.
- **Version 2 (`y2`)** draw local shear and stability with their real distributions: rare steps and Ri share right, 30-34 km up to 20 % small, because the height links came from 1 km layers and the layers there are 2 km. FAIL.
- **Versions 3, 4 (`y3`, `y4`)** links apart for the two thicknesses, size factor 1.00-1.04 from the fit years; each year judged on a fit from the other two: PASS 2017, PASS 2018, 2019 missed on T (.89-.91, limit .90). Wind in range everywhere. That T miss is in every sensor type, so it is a real difference between the years (or their months), not bad stations.
- **Caution:** four versions were tried on the same three years; the later rules are honest across years but not on untouched data. Tropics at 30-34 km rest on 27-95 balloons a year and are off by up to a factor 2.
- Reference code `detail_18_34.py`; self-check: served heights exact, no unstable cell, pressure moves .10 % rms. Not run on served members yet.

## Update 2026-12-23 02:52: pressure and density at 24-34 km

New fault, hidden in the global average. Pressure at 24-34 km follows from the whole T column, so it tests how the heights hang together; no per-height T score sees it.
Seen size / drawn size (1.00 is right; over 1 = drawn too narrow), pressure at 24 / 30 / 34 km:

| place | served 2020-21 | served 2022-23 | learned links 2022-23 |
|---|---|---|---|
| all places | .95-1.02 | 1.02-1.03 | 1.06-1.09 |
| tropics (<25) | .72 / .66 / .66 | .83 / .76 / .76 | 1.05 / 1.05 / 1.06 |
| >50 winter | 1.17 / 1.32 / 1.27 | 1.12 / 1.22 / 1.26 | .95 / .99 / .99 |

Cause: one correlation matrix for the whole globe. The learned links (s1.183) repair it without any refit; they were trained on T, u, v only, so this is an independent check. Pressure CRPS in the tropics -3.6 to -5.1 % (2020-21), -1.1 to -2.6 % (2022-23).
Left over: polar-winter density .83-.93 (served .62-.74), so still somewhat wide. The 16-18 km inputs were the true ones, so this is the 19-34 km step alone. Files: `scripts_density/p1_pressure.{py,log}`, `p1_pressure_dev.log`.

## Update 2026-12-23 04:02: density and T above 34 km, mean and spread judged apart

- **Corrects "Density spread above 34 km: closed, the ranges hold".** That holds against MLS only. Against SABER the served density spread is too small (seen / drawn 1.56 at 46 km, 2.22 there in the tropics, 1.22-1.29 at 56-74 km; 2-9 % of profiles beyond the 99.8 % range). The s1.179 matrices bring it to 1.01-1.03. The s1.177 sd factor alone makes pressure 13-30 % too wide.
- **The height curve (s1.177) depends on the instrument.** Full curve, T CRPS 2019-21 / 2022-23: SABER -10.8 / -9.1, lidar -8.3 / -6.5, MLS +12.0 / +13.6 %. In served members the other session's judge finds the same (MLS +11 to +15 %). F1a learned from MLS-like data, so MLS is not a neutral judge either.
- **Spread without the curve helps on all three** (SABER -4.0 / -3.6, lidar -2.7 / -2.6, MLS -1.2 / -1.2 %). My rule asked for 3 % on lidar: MISSED. New row s1.187, with a rule written after these numbers, so it needs fresh cases.
- Each member drawing its own share of the curve: MLS +3.2 / +4.0 %. Not safe, same as a fixed half curve.
- **Winter pressure bias, undecided.** Winter minus summer error at 66-74 km, 25-50 N: SABER -3.6 / -4.6 %, MLS -2.5 / -3.4 %, lidar +2.1 / +1.9 % (2019-21 only; the others 2016-21). I had written that all three must agree for the model to be at fault; they do not. No seasonal change.
- s1.179 and s1.181 judges: both FAIL by their rules (s1.181 by one lidar band, 36-46 km, +1.7 % in one seed). Nothing here changes that.

## Update 2026-12-23 04:20: hard borders in time and place

- **New fault in the default set-up: every member jumps when the month changes.** Whole tool, one seed, one hour across a month end against the same hour at mid-month (`b4_whole_tool.py`, 8 places, 2019): u 2.5 / .5 m/s at 28 km, 11.5 / .6 at 50 km, 12.4 / .9 at 70 km; T 3.0 / .4 K at 50 km. 0-18 km is clean. Causes: the QBO index (19-34 km), the MLS wind table and the same table inside F1a (above).
- **Lines between mid-months, no refit.** QBO: tropical u CRPS 19-34 km -1.35 % (2016-21), -1.1 % (2022-23), near month ends -2.7 / -2.2 %; the leftover step (.37-.85 m/s over two hours) is the ordinary change of the hour, so my "at most a tenth" was missed on paper. Wind table: rockets 40-64 km u -2.4 %, inside F1a too -2.8 %, near ends -5 to -6 %.
- **Not met:** T above 34 km gains nothing (SABER +.2 to +.5, MLS -.5 to 0, lidar -.1 %) and its step falls to .14-.24, not a tenth. Row s1.188.
- **Correction:** the script name `b1_default_borders` and its text call the tropics table (month and 06/18 UTC steps up to 20 m/s) a default. It is an opt-in (`UPPER_WIND_EQ = False`).
- **Two borders in my own opt-ins, repaired at no cost in score.** Joint wind draw (s1.182): season flip at the equator 7.5 to .38 m/s per .2 deg (`joint_wind_v2.py`). T matrices (s1.179, s1.187): belt / season borders 3.0-4.6 K to .03-.04 K (`p5_smooth_cells.py`).
- **Vertical wind measured** from balloon rise rates (1,606 flights): .2-.35 m/s rms over 500 m at 0-34 km, over 2 m/s in at most .15 % of levels; an upper limit, since balloons move by themselves. Too small to matter for a rocket. The GX22 note "no truth on disk" is wrong.

## Update 2026-12-23 04:27: joint wind draw to the top (s1.182 v3)

- Served runs v1 and v2 FAIL on one point: at 66 km the wind is 3-4 times too smooth (.34 / .29), because the draw faded out at 64-68 km. Every accuracy part passed.
- **v3 carries the draw to 77 km** (`w13_top.py`, `joint_wind_v3.py`): 64-70 km wind -2.1 %, 70-76 km -2.7 % (stations left out), 90 % range .82 instead of .69; roughness at 66 km 1.19 / 1.14. Leaving single spikes out of the fit also brings 40-62 km from .96-1.40 to .94-1.15 of the rockets, belt by belt (`w15_belts.py`).
- **Missed:** my own wider roughness rule above 66 km (u 1.28 at 68 km, about 2 at 74 km), and the package check's "within 10 % of v2" poleward of 45 deg (.79-.90; there v2 was the one too rough). Above 66 km poleward of 50 deg there are too few rockets to verify anything.

## Update 2026-12-23 04:45: flight tests, and a fault in the default 0-18 km model

- **The default 0-18 km model (bundle_v3) has about half the real wind shear.** 913 balloons, 44 stations, 2022-23: largest 1 km wind change 7.7 against 14.8 (m/s per km); the balloon lies above the runs' 95 % level in 45-66 % of cases. The V3 recipe is right (4-6 %). It is not wired into the tool until after Grace (s1.106).
- **Interim repair without a refit** (`f4_default_repair.py`): re-order the default's members after real balloons of 2019-21. Shear scores -32 to -54 %, load index -3.8 %, landing +.2 to +.4 %. My rule asked for <= 8 % above the range; got 10-14 %: MISSED. Taking only the short waves from balloons is weaker.
- **V3 recipe landing ellipses hold** (.88-.91 for 90 %), so the old "ellipse too narrow" weakness is gone.
- **Against Earth-GRAM** the recipe is better on all nine peak-load measures (2016 version; the 2026 version ties on the height of the top wind). Landing from 5 km is a tie, from 3-12 km only 1-2.5 %.
- **All 19-34 km repairs together** cut the error of the largest wind change by a third and do not hurt landing (`f2_column.py`).
- Weak points left for flight use: mean u 19-30 km 1.4 m/s too easterly in 2022-23 (s1.174), landing bias .4-.9 km north-south from 18-24 km. Row s1.189.

## Update 2026-12-23 05:00: old rockets settle the temperature curve above 34 km

- **Rocket temperatures of 1969-88 have the same bend as SABER and lidar, not MLS** (`r1_rocket_T.py`, rule first). Bend at 48 km against 40 and 56 km, instrument minus MLS: SABER -4.9, rockets -5.8 / -6.2, night rockets -4.6 / -4.6 K; MLS is 0 by definition. Holds for both main sensors, 3 periods, 3 belts, all correction codes.
- So the pattern F1a learned is an MLS fault, up to 60 km. s1.177 stays FAIL by its rules; new row s1.190 proposes the curve plus the wider T with MLS reported only. Needs the user's yes.
- Not judged: the level of T (decades of cooling) and anything above 60 km (rockets run warm there).

## Update 2026-12-23 05:00 (b): what is left at 0-18 km, and a repair that passes (s1.191)

- **How the room was found:** score the station's own past balloons against the V3 recipe (`f5_ceiling.py`, `f6_room_left.py`). Landing: a tie, so any-date landing is at its limit. Single heights from 1 km up: recipe equal or better. The past balloons still win on T shape: 10-50 m step -23 %, steepest lapse 5-18 km -34 %, T roughness -21 %, lapse 0-3 km -26 %, inversion 0-3 km -8 %.
- **Where the faults enter** (`f7_t_shape_steps.py`): the net is far too narrow in the lowest 50 m (.40 against .70 K inside a case); the T re-order step makes false steep steps that the cap only partly removes.
- **Member snap** (`s1_member_snap.py`): keep the mean and each member's large-scale part, take only the fine part from its own nearest real balloon. Chosen on 2019-21, one DEV run: steepest lapse -25 %, roughness -17 %, 10-50 m step -7 %, pattern score -1.2 %, single heights unchanged. PASS by the rule set before; row s1.191.
- Not repaired: strongest inversion 0-3 km (tie), and the mean of the night step in the lowest 50 m.
- **s1.182 v3 (joint wind draw 36-77 km) PASSED the served judge** on 9,000 rocket flights: wind 40-64 km -1.9 %, 1 km step -9.3 %, ranges .54/.38 to .83/.82. Roughness at 74-75 km is still 2 to 2.6 times too large (reported, not judged).

## Update 2026-12-23 05:08: a station's own past balloons against the 19-34 km sampler

- **Test** (`scripts_flight/u1_own_past_19_34.py`): 859 balloons of 2022-23 at 208 stations; the past balloons (to 2021) of the same station and season are the rival, and the sampler starts from those balloons' 16-18 km values.
- **Single heights are healthy:** the sampler ties or beats the past balloons for T and v, and beats them by 3-15 % for u (it knows the wind oscillation).
- **The served height links are not:** largest 1 km wind change 22 % worse than the past balloons, steepest lapse 24 %, strongest inversion 9 %, T roughness 19 %, u roughness 18 %; poleward of 55 deg 34-48 %.
- **The queued repairs remove this** (s1.183 learned links with s1.185 calm/stormy factor): +8.6, -.7, +1.4, -1.6, +4.1 % (plus = better than the past balloons), ranges .83-.88. Independent support at stations the repairs were not chosen on for this measure.
- Small faults that stay with the repairs, 15-35 deg: pressure drop 19-30 km -6 % (range .80), top speed -6 %, T roughness -8 %. The 32 and 34 km lines of the log are not usable (past balloons often stop below).

## Update 2026-12-23 05:16: the daily tide passes once the joint draw carries the range (s1.192)

- **How it was found:** rocket stations' own past flights against the tool (`w16_own_past.py`, 4,471 cases). They win on v above 44 km even against the joint draw (-7 to -9 %): the real mean v there is 4-5 m/s, the drawn one .7. Most launches are in the local morning, so this is the daily tide.
- **Result** (`w17_tide_joint.py`, `w18_bundle.py`, 9,000 flights, stations left out): tide + F1a v at weight .25 under the refit joint draw: v 36-70 km -7.4 % [-8.1, -6.7], 17 of 17 stations, night -9.2 %, range .835, u unchanged. PASS by the rule set before. The full tide under the F1a weight is worse (-6.8 %), so F1a v does hold its share of the tide.
- **Fault in the tide table:** its top level (77 km, top of the MERRA-2 model) moves 12 m/s within 2 deg of latitude. Left out; 75 km value faded to 0 at 85 km.
- **Limit of the 1 km scale** (`w20`, `w21`): the size of 1 km bends is right on average, but the seen contrast between flights (2.5-10.4 m/s) is wider than drawn (3.6-9.2). Two thirds of that contrast goes with station, sensor and year, so it is data processing and not weather: rockets cannot judge the draw below about 2 km. Nothing to model.
- Caveat of w16: the noisy low-level input is as large in summer as in winter, which likely causes part of the v deficit at 36-44 km in summer and the tropics. Still open: tropical mean u at 44-60 km (drawn 3-4 m/s too westerly at 44-52 km, 6 m/s too low at 60 km).

## Update 2026-12-23 05:20: the last month step was the ozone input (s1.193); tropical mean wind closed

- **s1.188 (c) failed for two reasons, both now explained.** Steps of 1.2-1.7 were left because F1a also reads its ozone by calendar month: with ozone slid too the month end is 1.00-1.12 times an ordinary hour, 34-76 km, no refit (`scripts_density/b6_ozone_step.py`). The +1.2 % on SABER T came from 300 profiles; on about 32,000 it is +.1 to +.5 % (`b7_ozone_T.py`), inside the .5 % limit but only narrowly. A refit (about 20 min CPU) is not needed for continuity.
- **Tropical mean u, 36-70 km, closed again** (`scripts_short_waves/w22_tropic_u.py`): the miss by month learned at the other tropical rocket stations changes the score by +.5 / -1.2 / -.7 / +1.5 % (36-44 / 44-52 / 52-60 / 60-70 km). At 62 km the mean miss is +13 m/s at 8 S but -12, -4 and +4 m/s at the three stations near 9 N, so no shift carries over; same verdict as the earlier rocket climatology.

## Update 2026-12-23 05:43: the step near 37 deg is repaired (s1.194); surface pressure is healthy

- **Step of the joint wind draw** (`scripts_short_waves/w23_cell_blend.py`): it came from mixing covariances before inverting. Blending each belt's answer instead: .85 to .35 m/s per .2 deg, scores equal (u +.2 %, v -.1 %). All five rules met on the second run (8 draws averaged); the first run with one draw missed the u rule. s1.192 as written is expected to miss its own step rule; s1.194 is the repair.
- **Pressure and density, 0-18 km default model, DEV 627 cases, 44 stations** (`scripts_flight/g1`-`g3`): surface pressure bias +.08 %, spread right. A first run showed a false +-.26 % bias by latitude, because the truth used latitude gravity while stored heights use constant gravity; that log is kept as `_latgravity` and its pressure numbers are void. Density is somewhat too narrow at 5 km (error / spread 1.27); dealing the surface pressure anew gives -.6 % [-1.7, +.5], no gain. No row.
- **s1.189 passed** (other session): re-ordered members of the default model, shear scores -32 to -54 %, sorted values unchanged, landing +.2 to +.4 %. Making it the default is the user's choice.

## Update 2026-12-23 05:54: focus check, weak-spot map against Earth-GRAM, and what a site's own past can add

- **Focus check (05:48).** 18-80 km: faults found so far each have a repair that is judged, queued or proposed (links s1.183, tails s1.185, detail s1.186, joint wind draw s1.182/s1.194, daily tide s1.192, month change s1.188/s1.193, T spread s1.187, member snap s1.191). Closed after several variants: surrounding map for T, analogs, one 0-80 km model, tropical mean-u shifts, 12 h tide, solar cycle, steered waves. Still open there: tropical mean u 44-60 km, roughness of the joint draw at 64-75 km, 15-35 deg pressure drop 19-30 km. This is not the end of all possible ideas; the weight now moves to weak spots against Earth-GRAM and in flight use.
- **Map** (`scripts_flight/h1_weak_cells.py`, recipe, DEV 2022-23, ratios only): better than Earth-GRAM 2016 and 2026 in u, T, speed, 1 km T change and shear in every height band; north-south wind ties above 5 km (2016) and above 1 km (2026). The station's own past balloons do no better on wind, so that tie looks like the limit of any-date climatology. They do beat the recipe on the 1 km T change (0-1 km +7.5 %, 1-5 km +2.8 %) and on tropical T at 0-1 km (+9.5 %).
- **Site memory** (`h2_site_past.py`): moving the mean and spread to the site's own past: T 0-1 km -2.4 %, 1 km T change -5.1 % [-6.6, -3.6] (10 years; -5.2 % with 30). Just past surface temperature: -1.1 and -1.6 %, so a weather-station archive is not worth a download.
- **Site library** (`h3_site_library.py`): each member takes its lowest 2.5 km from a real past balloon of the site that looked like it aloft. DEV: 1 km T change 0-1 km -7.2 % [-10.1, -4.7], u -2.1 %, T -2.2 %, shear -1.4 %, no band worse. **FAIL by the rule set before** (T had to reach -5 % too). Useful only as an optional extra for a launch site that has its own balloons.
- **Neighbour's library** (`h4_neighbour_library.py`): 200-400 km away T +9.5 %, T change +7.8 %; 400-800 km +14.2 and +12.8 %: harmful. Under 200 km only 3 stations, undecided. Closed for sites without their own balloons.
- **s1.191 member snap:** FAIL stands. All five quality rules pass on the unseen seeds b and c; the miss is the copy check (1.10 points against .3). Six random draws of the offline script give -3.0 to -4.5 % for that very measure (`s1_seed_spread.log`), so a .3 limit is narrower than chance. My rule was badly set; whether to accept the row is the user's choice.

## Update 2026-12-23 06:10: air density on a climb and rare-case limits (flight use)

- **Air density and loads on a climb** (`scripts_flight/i1_climb_density.py`, DEV 2022-23, 689 cases, the same surface pressure for every model, ratios only). Earth-GRAM 2016 is worse than the recipe on density (2-15 km, +5.6 to +13.8 %), drag sum (+10.9 %), peak pressure (+7.4 %; with wind +3.5 to +3.9 %) and side load (+4.9 %). Earth-GRAM 2026: +4.4 to +12.2, +10.8, +3.1 [-.4, +6.7] (tie), +3.2 to +4.0 and +3.7 %. The height of peak pressure ties with both. The recipe shows no clear bias; it is slightly narrow for density at 5 km (.165 outside 5-95 %; about .12 is expected with 100 members) and peak pressure (.157).
- **Rare cases** (`i2_rare_tails.py`, 18 measures: top speed, warmest, coldest, top 1 km shear per band, side load, top wind). How often a balloon falls outside all 100 members: recipe seeds a, b, c .4 to 1.5 times the honest rate, no fault flagged. The default 0-18 km net does so 10 times as often as the recipe on average (shear up to 49 times the honest rate), Earth-GRAM 2016 and 2026 6.4 and 5.2 times as often. The 99 % limit is worse than the recipe's by +23 to +193 % for Earth-GRAM, one of 36 comparisons not significant (2026, coldest 12-18 km, [-4, +56]). Possible small fault: warm extremes at 5-12 km are too cautious (.1 to .3 times the honest rate on all three seeds).
- **Correction to the 05:54 note on s1.191:** two of the three copy-check measures lie inside the range of six random draws. The third (lapse 0-3 km, -6.63 %) lies just outside it (-5.4 to -6.1), by .5 points.

## Update 2026-12-23 06:35: the recipe's wind re-ordering weakens tropical shear; cause and repair (s1.195)

- **Lost cells against Earth-GRAM** (`scripts_flight/i4_lost_cells.py`): of four, three are weather of the years (the 2019-21 balloons do not show them). One is a fault: the largest 1 km wind change at 12-18 km below 23 deg, March-May, too small in 2019-21 and in 2022-23.
- **Cause** (`i5`, `i6`): the rank-order step at 10-18 km cuts the squared 1 km steps at 12-15 km from .90 to .60 of the balloons'. Members spread less than the template balloons, so a deal by rank shrinks each step. More or random templates do not help (`j2`, `rnd`: .70); nearest-profile templates make steps 2-5 times too strong.
- **Repair** (`j2_rank_templates.py`): shrink only the 6 leading height patterns of the templates to the members' spread, keep the fine structure. Tropical steps .61 to .81-.82, no wind, landing or top-wind score worse. By its first rule FAIL (8-18 km shear over all latitudes -.6 to -.9 %, ranges include 0).
- **With the low-level wind snap** (`low_rc6t`): largest 500 m change 0-5 km -3.4 / -3.6 / -4.0 % (ranges below 0 on all three seeds). Tropical 1 km change 12-18 km -4.5 / -3.7 / -3.1 %, ranges include 0 (6 stations): **FAIL by its preset rule on that part**. Dev was used several times on the way.
- **Against Earth-GRAM** (`j3_lost_cell.py`, ratios): the March-May loss (+4 to +11 %) becomes a tie (-1.5 to -6.6 %, ranges include 0); over all months -8.2 to -8.6 % against 2016 and -5.9 to -6.3 % against 2026, ranges below 0 on all seeds. This cell was chosen because it was lost, so it needs new stations.
- **New stations:** 169 stations below 23 deg have 2022-23 balloons to 18 km, are in no bench file and are not locked (`j4_new_stations.py`). s1.195 judges the repair on 40 of them, rule set now.
- **Density at 5 km** (`i3_density_spread.py`): too narrow because T at 4-7 km follows the pressure of the layer below too closely. Widening T by 15 % there gives density CRPS -.35 to -.38 %, range includes 0: FAIL by rule. The member snap (s1.191) removes part of it.
- **s1.192** (other session): v at 36-70 km -7.4 % [-8.2, -6.7] on 9,000 rocket flights, all stations better; FAIL only on the step rule (.89 against .5), which s1.194 is meant to repair.

## Update 2026-12-23 06:41: the same shrinking fault in the default model's re-order, and its repair (s1.196)

- **Fault and repair** (`scripts_flight/k1_default_reorder.py`, 689 cases, 44 stations): the opt-in re-order of s1.189b also deals by rank from templates wider than the members. With the templates' 6 leading height patterns shrunk to the members' spread, held-back odd stations: 1 km wind change 0-18 km -6.6 [-9.6, -3.3] %, 500 m change 0-5 km -6.3 [-9.8, -3.1], temperature step -1.9 [-2.5, -1.3], strongest wind -.7, landing -.1. **PASS by its rule.** Dev had been looked at before for other questions.
- **Weak spot left:** temperature steps poleward of 50 deg at 9-18 km too strong (variance 1.45-1.77 of the balloons').
- **Not for the recipe's temperature** (`k2_recipe_T.py`): strongest 1 km fall +26 to +27 % worse on three seeds, temperature step +.4 %. **FAIL**; dealing u, v and T together at all heights FAILS too (shear +3.5 %). The recipe's own lapse steps are better.

## Update 2026-12-23 06:54: 20 picked members do the work of about 38 random ones (s1.197)

- **New ability** (`scripts_flight/l1`, `l2`, `l3`): pick n of the 100 members so that the small set matches the whole set on values at each height, 1 km steps and flight extremes. Members are not altered and count equally. n = 20, seeds a, b, c: 59 % of the loss of a random pick is gone on u, v, T, 34 to 67 % on every held-back quantity (speed, landing, density, load index, 500 m shear). Balloons agree: -2.1 to -2.2 % on u, v, T, -2.4 to -2.8 % on the 18 km landing. **PASS by its preset rule on all three seeds.**
- **Worth:** 20 picked are as good as 28-47 random members (38 on u, v, T); 10 as 16-28 (25 on u, v, T). The balloon falls outside the lowest-highest range about as often as it should.
- **What failed on the way:** picking on u, v, T alone leaves low-level shear worse than random (+3.5 to +4.1 %); picking from 300 members of three nets made the largest shear worse (+2.0 %); moving the values to exact quantiles spoils the strongest temperature changes (+1.6 to +1.9 %).
- Limit: it brings a small set closer to the 100, it cannot beat the 100.

## Update 2026-12-23 09:09: launch windows keep small wind features alive too long; repair (s1.198)

- **Fault, confirmed in the real tool** (`scripts_flight/m7_tool_window.py`): one 57 h memory drives everything. Between two launch hours the changes of 1 km wind steps are .30-.34 of the balloons', and the 90 % range of the largest change holds in 0-4 % of cases.
- **Balloons up to 2021** (`m1`): large patterns remember .77-.87 after 12 h; pattern 8 about .1-.16, pattern 15 about 0.
- **Repair** (`m3`, `m5`): memory by belt and pattern (law, short lags) or pattern-to-pattern matrix (12, 24, 48 h). Each hour keeps its own values, only their order changes. No training.
- **Real tool:** 12 h -6.7 %, 24 h -6.1 % on the mean of nine change scores, none worse: PASS. 6 h: -7.1 %, but landing change from 5 km +7.7 % on 9 stations: **FAIL**.
- **Members with real shear** (`m4`, `m5_matrix_judge`): -10 to -15 % at 3-12 h. Strict FAIL at 3, 6 and 12 h with the law (landing change 5 km +1.0 to +3.3 %); the matrix has none worse at 12 and 24 h.
- **Earlier forms that failed:** `m2` (first table) by its rule. `m3` and `m6` were judged wrongly: two sets of 100 members differ by chance in their mean by .14 spreads, against a real 3 h change of about .25. `m4` and `m7` replace them.
- **Other session:** s1.193 FAIL (month-end step gone, rockets -2.8 %, but SABER T +.4 to +.5 %). s1.194 FAIL (one-member step .53 against .5; rocket v +.31 [-.01, +.63] %). s1.183 judged FAIL 09:08.

## Update 2026-12-23 09:27: the same fault over distance in the corridor (s1.199)

- **Fault** (`scripts_flight/n1`, `n2`): the corridor ties its columns with one 985 km kernel. Real small patterns lose their likeness within 100-300 km (pattern 8 .29-.68, pattern 15 .12-.28, kernel .94-.98). In the tool the 90 % range of the largest difference in a 1 km step holds in 1-3 % of cases.
- **Repair in the real tool:** 100-300 km -11.3 %, none worse: PASS. 300-600 km -5.7 %, but T difference +.7 [+.3, +1.1] %: strict **FAIL**. The plan row allows T 1 %; that limit was set after seeing this.
- **Coupling check** (`n3`): different laws for u, v and T could loosen their link inside one column. It stays closer to the tool's than another seed's; shaping the fresh part keeps it slightly better (wind-T slope .93 / .75 against .91 / .70). Dealing wind only is not advised (.45 at 300-600 km).
- **Watch when serving:** between anchors the finished profiles are averaged. Once small patterns differ between anchors, that would smooth the profile half way, so interpolation has to be per pattern.
- **Other session:** s1.183 FAIL on step size only (T 1.18-1.19, v 1.12-1.13 poleward of 50 deg); 2 km steps -2.7 to -3.7 % with ranges below 0. s1.185 queued as t15.

## Update 2026-12-23 09:41: launch-day update from the last balloon (s1.200); the corridor repair works for whole tracks

- **Fault in the drafted launch-day update (dr.31):** one shrink factor per layer. With a 12 h old balloon the 90 % range of the largest 1 km shear holds in .71 of cases. A fresh part per pattern brings it to .88, with the storm size to .90.
- **Verdicts by the preset rules:** pattern form (`o1`) FAIL (-4.0 % on the mean at 12 h, 5 % needed). Storm size (`o2`): 12 h -4.97 %, narrow miss, FAIL; 24 h -2.5 %, PASS; 48 h no use. The mean leans on the largest-shear quantity.
- **Rough days stay rough:** the unpredicted part grows with the balloon's own small-scale sizes (power .3-.5 for small wind patterns, .1-.3 for the rest).
- **Corridor, whole tracks** (`n4_track.py`, 60 tracks of 6 anchors, real tool, members only): one joint draw per pattern over all anchors follows the likeness law (mean gap .044 / .025 / .032 at 200 / 600 / 1000 km) and keeps the links inside a column closer to the tool's than another seed (.086 against .131). Half way between anchors, averaging finished profiles leaves .887 of the 1 km wind steps; averaging per pattern leaves .997. All four preset rules PASS, so (c), (d) and (e) of s1.199 have a working offline form. Launch hours were not part of this test.
- **Fault, confirmed by the other session:** `Corridor._build` calls the generator directly and never applies `GLOBAL_REORDER`; corridor and launch-window members keep half the real wind shear even with the option on. So (f) of s1.199 needs that wiring first.

## Update 2026-12-23 09:52: Fine detail for flight simulations: sharpest wind changes too big at 2-10 km, repaired (q1, q2; s1.201)

- Question: is shear counted twice when the fine detail goes on members with real shear? No: recipe members + detail match balloons + detail within .91-1.05 on peaks and .98-1.05 on rms (the 99 % peak reaches 1.16 at 500 m with the snap).
- New fault: rms of the detail is right but its largest 100 m wind change at 2-10 km is 23 % too big on average and 40-62 % in the top 5-1 % of flights. The old judges looked at averages only. A vehicle load study in flight mode was too harsh there.
- Repair: smaller, neighbour-linked layer strength; fitted on 2017-18, judged on 2019: 1.03/1.06/1.06. Lesson: judge peaks next to averages for anything a vehicle feels.

## Update 2026-12-23 10:08: Fine temperature detail has the wrong shape; real pieces instead of noise (q3-q8; s1.202)

- New fault (q3): averages right, shape wrong. Coolings over 50-100 m up to about twice too sharp, warmings 25-40 % too weak, 5-9 times too many layers steeper than dry air allows for long.
- Noise tables (q4) and real T with drawn wind (q5) do not repair it: wind and T must come from the same piece of air.
- Real pieces (q6), then pieces joined by what followed them in nature (q7): almost every size, peak and the shear-stability link within about 10 %, 10-18 km included. FAIL by the rules on a rare-layer count (about 1 in 800 layers instead of 1 in 1,700) and one peak at 1.16 against 1.15.
- Checked and rejected cause: old noisy sonde types hold more of these layers, but taking them out of the library barely changes the result (q8). No third 2019 run was made.

## Update 2026-12-23 10:16: Why the corridor noise failed, and a repair of its lower half (s1.203); winds near the pad; peaks at 18-34 km

- s1.184 failed because part of the forecast error above 18 km is shared by a whole region. A regional share fitted on the size of the differences puts all 18 cells at 20-30 km right (.89-1.08) at the same score. Above 34 km it does not work: FAIL as a whole.
- Its -15 % score rule cannot be reached by any share (score flat to about 1 %).
- Peaks of the s1.186 detail at 18-34 km (q9, 730 balloons): healthy, except the sharpest coolings over 250-500 m (.80-.88 of real).
- Pad winds (r1, r2; recipe, 1,056 DEV balloons): speeds 10 m-1 km right on average, ranges near right. Two weak spots: wind gain from 10 to 100 m too small (1.11 against 1.49 m/s; 10.7 % of balloons above the 95 % limit, strongest at a few stations with sheltered masts) and winds under 1 m/s too rare (.067 against .096 at 10 m, .017 against .029 at 1 km).
- Bad truth (r2-r4): one DEV balloon reports 76 m/s at 10 m with 4 m/s above it (SFM00068816, 2022-07-30 00 UTC). It alone raises our mean 10 m error by 2.4 % (u) and 3.0 % (v). Same kind of report: 2,014 of 11.9 million library soundings to 2021. The other DEV balloons show no such fault at any height. Proposal: drop 10 m winds above 25 m/s that are over 2.5 times the strongest wind at 100-300 m, for every model scored.

## Update 2026-12-23 10:25: Root cause of the weak pad winds: straight-line fills in the training balloons (s1.204); own-past pad winds (s1.205)

- **Fault in our training truth:** in 41 % of the 1990s and 20 % of the 2015-21 balloon records the wind at 50-200 m is only a straight line between far-apart reports. The balloons' own 10 to 100 m gain rises from .85 (1990s) to 1.54 m/s (2022-23) at the same 37 stations. The model learned the smooth version.
- **Leaving these rows out** (small net): 5.4 % better on measured balloons, nothing on all rows; FAIL by its rule as written, because the filled rows count as truth there.
- **Refilling them** with the bend of a measured balloon of the same station: PASS, mean and spread of the gain within 5 % of the real ones. Nothing has been trained on it yet.
- **Pad winds from the station's own 2015-21 balloons:** 6-9 % better on the gain, 4-5 % on 10 m speed; one range rule narrowly missed, FAIL by the rules, proposal. The same with other stations' balloons fails.
- Proposal: score winds at 50-200 m on measured rows only, for every model.

## Update 2026-12-23 10:25: s1.205 row added

- Plan row only; see the section above.

## Update 2026-12-23 10:26: s1.204 corrected: the 300 m end is filled too, so mask, not refill (s5, s6)

- The straight line runs past 500 m in about half of the straight rows, so the refill between 10 and 300 m (s4, PASS on measured rows) does not carry over to the real straight rows: 1.16 of 1.73 m/s.
- Repair, refill up to the line's end: 1.38 of 1.73. FAIL by its rule (15 %). The refill arm is dropped; the loss mask now reaches the line's end.

## Update 2026-12-23 10:36: Are the balloon records at 19-34 km also faulty? (t1-t3, offline CPU)

- Straight-line fills at 19-29 km: at most .7 % of levels in any period. No fault there (t1).
- **Real drift found:** at the same stations, wind changes over 1 km in the 1991-96 records are only .71 (20 km) and .68 (26 km) of those in 2019-21, and reach .95-.99 only by 2015-18. Temperature changes show no drift (.93-1.07) (t2).
- **Does our 19-34 km sampler suffer?** Three small refits (1 M balloons each, one seed, tested 2022-23): 2009-2020 only gives winds +.37 %, wind steps -.29 %, T -.56 %; year as an input gives +.45 / -.10 / -.03 %. Both FAIL the rule set before (winds and steps both better, one gain of 1 % or more). Hardly any effect on scores; the links between heights already come from 2021 only. No plan row, second seed not run.
- Side finding: wind spread at these heights is 3-6 % too small in 2022-23 in most arms.
- Warning for later work: never use wind steps from before about 2009 as truth or as a library at 19-34 km.

## Update 2026-12-23 10:45: Low-level wins on measured rows, pressure range at 10-18 km, over-steep layers (v1-v2, w1-w4, offline CPU)

- **Do the low-level wins over Earth-GRAM hold on really measured balloons (v1, 2022-23)?** Yes. Rows with a straight-line fill (11 % for wind, 25 % for T) hardly matter. The only change: wind speed at 300 m against the 2026 version is a tie (-3.1 % [-8.0, +1.2]). Against station climatology: ties, and the wind gain 10 to 50 m is about 5 % worse.
- Straight T rows near the ground are mostly real mixed air; only 2-5 % of night rows look suspicious. No fault (v2).
- **Pressure range at 10-18 km is too wide (w1).** T at single heights is honest, but in our members warm lower layers are not opposed enough by cold upper layers. Spread check at 18 km .76 (2019-21) and .89 (2022-23), tropics .49 and .60; 1 is honest.
- Repair by re-dealing T between heights (w2): chosen on 2019-21, where the base lacks the later recipe steps (mean distance from 1: .198 to .081, pressure score -1.58 %). Judged once on 2022-23: **FAIL**. Distance .164 to .137 (had to halve), pressure -.24 % [-.63, +.12], density at 10 km +.33 % [+.01, +.70]. The recipe's own steps already close part of the gap. The tropical part above 14 km stays open. A fair next variant must be chosen with the recipe's steps applied to the 2019-21 set first.
- **New fault: too many very steep layers (w3).** On 2022-23, 8-12 km, 77 per 1000 member layers are steeper than 9.5 K/km against 7 in balloons; 35 % of members have a layer above 1 km steeper than 9.8, against 6.6 % of balloons. The recipe's hard cap at 9.8 piles members up at the limit. Matters for flight simulations (stability, turbulence); scores do not see it.
- Repair with a limit drawn from real balloons (w4, 2019-21 only): layers steeper than 9.5 fall to the balloon share (8-12 km 61 to 8 per 1000, balloons 7), but T at 12-18 km gets .30 % worse: FAIL by the rule set before. One repair (single-height values kept): T unchanged, but the excess is only partly removed (summed log ratio 10.29 to 6.47, limit 5.15) and density at 12 km is .15 % worse: FAIL. 2022-23 not used. No plan row. Open choice: the first form as a flight-only option, realistic steepness for .2-.3 % on T.

## Update 2026-12-23 10:52: Steep layers repaired; the pressure-range line is closed (w5, w6, w4 on 2022-23, offline CPU)

- **Correction to the section above:** the too-wide pressure range is mostly a fault of the 2019-21 base without the recipe. With the recipe's own T steps applied (w5) the mean distance from 1 falls from .198 to .094 and my re-deal adds only .2-.35 % on any line. Five arms, none meets the rule (1 % on pressure). **Proven dead end; no further work.**
- **Too many steep layers: solved offline.** Fair base (w6): hand-back form alone cuts the excess by 42 % (12.24 to 7.12, more passes do not help); with one last fit 12.24 to 2.67 and no score loss: PASS. Judged once on 2022-23: 11.74 to 2.68, no line worse by more than .06 %: **PASS**. Plan row s1.206.

## Update 2026-12-23 11:03: New fault: far too many turbulent layers, and a re-pairing that repairs most of it (x1-x3, offline CPU)

- **Fault (x1):** in balloons strong wind shear sits where the air is stable (rank link up to +.36). In our members the two are unrelated, hardly better than pairing each wind with another member's temperature. So 32-94 per 1000 layers of 500 m have a Richardson number below .25 (turbulence starts there) against 2-23 in balloons, on both 2019-21 and 2022-23. Matters for flight loads and stability; scores do not see it.
- s1.206 alone lowers the summed log ratio only from 11.63 to 9.13. Moving T alone (x2, six variants) reaches the balloons for Ri < .25 but makes Ri < 1 worse, or costs scores: FAIL.
- **Re-pairing whole wind and T columns inside a case (x3)** changes no single column. With the limits, strong form A: PASS on 2019-21, on 2022-23 10.86 to 1.73 but pressure at 10-18 km +.13 % (limit .10): narrow FAIL. Gentle form B: PASS on 2019-21; 2022-23 left to the judge. Plan row s1.207.
- Limit: a new pairing per case must not be used along a corridor or launch window, where member i has to stay the same weather.
- s1.185 (rare extremes at 19-34 km): judge PASS, checked in its log. Rare-wind loss -5.09 % [-6.43, -3.62], score -.034 %, F1a T -.008 %, u +.142 % (limit .2). Stays opt-in.

## Update 2026-12-23 11:10: Turbulent layers against Earth-GRAM: a new loss, and the re-pairing turns it into a win (x4-x6, offline CPU)

- **New loss found (x4, 2022-23, recipe as it is):** chance of layers with Ri < .25. Earth-GRAM 2016 is better than us at 6-10, 10-14 and 14-18 km (we lose by 25, 78 and 31 %), the 2026 version at 10-14 km (21 %). We win at 1-3 km against both, and for Ri < 1 at all heights. Station climatology beats us everywhere for Ri < .25.
- **With the re-pairing, strong form A (x5):** Ri < .25 becomes a win in all five bands against both versions: -20 to -42 % (2016), -33 to -46 % (2026). Ri < .5 and < 1 are wins in every band as well. Against station climatology the losses of 26 to 116 % become ties, one win (6-10 km).
- Limits: form A is the form that narrowly missed its pressure rule (+.13 %, limit .10), and its one look at 2022-23 was already spent; x5 reads the same members again, nothing was tuned. Seed a only. Much of the gain is that we no longer promise turbulence far too often.
- Form B (queued as s1.207) gains nearly as much on 2019-21: -12 to -64 % for Ri < .25 against the unrepaired recipe, form A -12 to -67 %. Not looked at on 2022-23; the judge of s1.207 will add the Earth-GRAM lines (agreed).
- **One pairing for a whole corridor or launch window (x6, stand-in tracks, 2019-21):** member i has to stay the same weather, so one pairing is chosen on the cost averaged over five points. It keeps about 69.5 % of the gain at a link of .9 between neighbouring points (limit 70: at the line, counted as a narrow miss) and 61 % at .7 (limit 50, met). Choosing it at the first point only keeps 27-44 %. Worth trying on real corridor members; no plan row, since the tracks here are made up from an AR(1) chain.
- s1.197 (representative members) is built and queued by the other session.

## Update 2026-12-23 11:26: Near-ground wind and temperature belong together: fault found and repaired inside the re-pairing (x7-x12, offline CPU)

- **The queued re-pairing had a side effect (x9, 2019-21):** its cost looks above 1 km only, so it wiped out the links between wind and T in the lowest 3 km (mean link error .128 to .175, FAIL in both forms).
- **A fault of the members themselves came out with it:** in balloons at 23-50 deg calm 10 m wind goes with a strong T rise to 300 m (link -.41), in our members hardly (-.06). Poleward of 50 deg the 10 m speed goes with a warm 10 m T (+.29), in our members not (-.03). Matters for pad winds with density and for low jets.
- **Repair (x10):** five near-ground pairs enter the pairing cost, with weights that move the links to the balloons' values. Weights always come from other stations. Link error .128 to **.022**. The turbulence repair stays: form B 11.63 to 5.54, form A to 1.91. No score line worse by > .1 %. Both forms PASS all rules on 2019-21. The first run used a step 50 times too large and never settled (logs kept as *_step_too_big); only the step was changed.
- Final weights from all 2019-21 cases: `x11_weights.json`. s1.207 now needs this part and has a rule for it. 2022-23 not looked at; seed a only.
- **Loads that need wind and density together (x8 without, x12 with the near-ground part, 2019-21):** peak side pressure, its height, climb peaks and mean rho V at 8-14 km change by at most .23 %, all ranges include 0. PASS, both forms. That set has no surface pressure; one fixed value stands in for members and balloons.
- **19-30 km (x7, 2022-23):** no such fault there, balloons themselves show hardly any link of shear and stability (+.03 to +.06). Side finding: poleward of 50 deg the served sampler has 65 per 1000 weakly stable 1 km layers (Ri < 2) against 5 in balloons; the learned links of s1.183 bring this to 9.5. One more argument for s1.183, which failed only on step size.
- s1.186 (detail 18-34 km): judge FAIL, only on the 500 m step size at 24-30 km (.87, limit .9). s1.198 (launch-window memory) is built and queued by the other session.

## Update 2026-12-23 11:36: Calm nights with a strong ground inversion (x13-x15, offline CPU)

- **Joint pad events (x13, 2019-21):** with the near-ground pairing the chances of calm with an inversion, low shear above stable air, and windy with cold get better by 3.50 % on average (Brier), no event clearly worse. PASS (rule: at least 1 %).
- **What is still missing (x14, look only):** the single parts are too rare. At 23-50 deg 10 m wind below 2 m/s: balloons .36, members .23. Poleward of 23.5 deg a T rise of > 2 K to 300 m: about .6 of the real share, > 4 K about half. The tropics are fine.
- **Inversion repair (x15):** first form FAIL (+.23 % on the error of the rise, settings unstable between station halves). One repair, a single setting for both belts: PASS, error of the rise -2.44 % [-4.22, -.54], calm with inversion -4.63 % [-7.49, -1.75], shares nearly right. T at 50-200 m is a tie leaning worse (+.4 to +.8 %). It is the second try on the same years, so 2022-23 has to confirm it. Plan row s1.208.
- **Open:** the 10 m wind itself, too windy at the calm end at 23-50 deg. Related to straight-line filled winds in the training records (s1.204).

## Update 2026-12-23 11:55: Official goal for climatology mode

- Set by the user: no known fixable losses against Earth-GRAM climatology, and significantly more useful for flight simulation and rocketry. Definitions, issue list and owners: plan §1.0.
- This session takes T at 19-22 km, v at 12-18 km, calm 10 m wind and warm extremes. The 0-80 km comparison waits for the user's go.

## Update 2026-12-23 11:59: Goal 3 added: lowest 100 ft

- Set by the user: incredibly accurate at 0 to 100 ft compared to most models. Measure (working definition) and row: plan §1.0.

## Update 2026-12-23 12:08: T at 19-22 km, and the lowest 100 ft

- **T at 19-22 km (y1, y1b).** With the new 0-18 km recipe it beats the station's own climatology by 13.0 % in 2022-23 [-20.0, -7.1] and by 15.8 % in 2019-21 [-25.3, -9.1]. The served old model gives -2.8 % (tie) and is .66 K too warm. At 16-18 km the recipe beats Earth-GRAM 2016 and 2026 by about 10 % (ties at 0-50 deg, wins at 50-90), while the served model loses by about 6 %. So the recipe flip removes the known cause. Limits: no direct Earth-GRAM comparison at 19-22 km was made (waits for the user), and 2019-21 narrowly missed the .3 K bias rule (+.38 K). Left: +.5 to +.65 K at 23.5-50 deg, -.3 to -.8 K at 50-90 deg.
- **10 m now (z1, 2022-23, 572 launches, 25 sites).** The recipe beats both Earth-GRAM versions on speed, u, v and T, on airport and balloon truth, and loses in no belt. Against the site's own climatology it only ties, and loses on speed on balloon truth (+5.5 % [+1.9, +9.7]).
- **Site blend (z2, z3), row s1.209.** On balloon truth the loss becomes a win: speed -2.5 % [-4.1, -.9], T -7.9 % [-12.8, -3.6] against the climatology. On airport truth T wins (-6.0 % [-11.5, -1.6]), wind ties, and the spread of speed gets too narrow (.84 to .79) when the past comes from balloons. The 5 % target is met for T only.
- **New fault, row s1.210.** Below 10 m the tool holds the 10 m wind, and 10-50 m is a straight line. Its size is not measured yet. On paper the 2 m wind would be about 40 % too strong in neutral air over grass.
- **Mast data.** The Tall Tower Dataset has one zip per mast with direct links (no login seen, not tested). Karlsruhe has wind from 2 m up. Licence CC BY-NC: use it to check, and do not ship numbers fitted on it unless the user agrees. Hamburg and Karlsruhe at their own data centre need an account: not used.

## Update 2026-12-23 12:08: Rules set for s1.210

- Rules for the wind curve below 50 m were written before any mast data were opened.

## Update 2026-12-23 12:19: One continuous 0-80 km prediction (user requirement)

- **Already joined (c0).** One call gives 0-80 km, and each member is carried through all layers from its own values. No step stands out at 18, 34, 36, 70 or 76 km.
- **Not yet one tool.** The default top is 30 km, the served 0-18 km model is the old one, the repairs are separate switches, and the corridor skips one of them. Row s1.211 sets this right.
- **New small fault (c0).** At 70-80 km pressure and temperature disagree by up to 1.1 % per 250 m step, where the profile fades to the outside model. Likely cause, not checked: pressure and temperature are faded separately.
- **Likeness (c1, 36 station-months, 2022-23, served tool).** In the tropics members hardly resemble themselves across 18 km. Balloons do the same, so it is no fault. At 14-17 km the members are too smooth in all belts (v in the tropics .61 against about 0). Both ways of centring the balloons agree on wind; T is noisy. Not repeated with the new recipe.
