# Tempest-ARKNET: state on 2026-12-23

This is the short form of `RESEARCH_BRIEF.md` (rewritten the same day) with more numbers per problem. Both win over the older documents where they disagree. For verdicts, the newest row in `docs/plans/V3_SPRINT_PLAN.md` wins. Changes are in % or shares. CRPS: lower is better.

## A. The tool

It draws ensembles of atmosphere profiles (u, v, T, humidity, pressure, density) for rocket flights, for any place, date and hour. Two uses: climatology (no weather known) and day of launch (a forecast and a pad measurement come in). Parts, from the ground up:

| Height | Part |
| --- | --- |
| 0-10 m | wind held constant at the 10 m value |
| 10-50 m | straight line (model heights start 10 m, 50 m) |
| 0-18 km | generator: 4 MLP blocks x 512, about 2.8 M weights, 44 heights, 32 random numbers fed in through layer-norm scaling, fair CRPS plus energy, shear and variogram terms. Trained on ERA5, then short fine-tune on balloons up to 2021. Post steps reorder and rescale members |
| 18-34 km | regression chain on the member's own top values, with its own noise |
| 34-80 km | second chain (36-76 km), then MSIS |
| fine detail | added turbulence below the model's height spacing |

Key code: `tempest/generator/{model,train}.py`, `tempest_arknet/{api,subgrid}.py`, `tempest/output/{strat_ext,upper_f1a,global_atmosphere,v3_post,rank_repair,soft_cap}.py`, `scripts/global/v3_post_stack_snap.py`.

## B. Goal of the rebuild

One continuous 0-80 km prediction from one call and one setting; at least 5 % better than Earth-GRAM on most flight measures and worse on none; very accurate and honest winds, T, humidity and pressure at 2, 10 and 30 m.

## C. Limits

- One laptop: GPU with 12 GB, one training at a time (hours, not days), at most 16 CPU threads. A profile call has to stay fast on a normal PC.
- Fit on data up to 2021, choose on 2019-21 with a fit up to 2018, judge once on 2022-23. Nothing from 2024 on, no held-out station.
- No station id and no raw latitude and longitude as network input for places without records.
- Every new part is an option first; off means unchanged output, bit for bit.
- A new download has to be named, with licence and size.

## D. Problem 1: the parts do not fully act as one

- No visible step at the joins (18, 34, 36, 70, 76 km). Pressure and T agree within .06 % below 70 km, but differ by 1.1 % at 70-80 km.
- **Members are too smooth across 13-20 km.** Correlation of levels 3 km apart, tool / balloons:

| Belt, variable | 14-17 km | 16-19 km | 17-20 km |
| --- | --- | --- | --- |
| 30-60 deg u | .91 / .71 | .86 / .70 | .84 / .63 |
| 30-60 deg v | | .85 / .69 | |
| 30-60 deg T | .87 / .65 | | |
| 15-30 deg v | .82 / .50 | | |
| 0-15 deg u | .61 / .06 | | |
| 0-15 deg v | .61 / -.14 | | |
| 0-15 deg T | .12 / -.37 | | |

- Upper and lower part of a member are almost independent: T 1-5 km against 12-18 km is -.07 in members, -.44 in balloons.
- The error of the 18 km top is carried up: at 19-22 km the CRPS is 36-44 % worse than with the balloon's own top. Most of that gap is day-to-day weather.
- One single 0-80 km net was tested in emulation: within .5 % of the chain in every band, but **worse right at 18 km** (wind step 16-20 km +5 to +13 %). The links lose at most about 3 points of variance. So the chain stays. Real residual columns as noise, shared across the links, gave u and v at 30-48 km up to 3 % better. Not tested: training the 0-18 km generator together with the upper levels, and large generative nets.
- 18-34 km: the main fault is an error that many stations share for weeks (polar warmings, QBO). Tropics too smooth, polar regions and 24-34 km too rough (1.2-1.4 times).
- 34-80 km: spread of v 3-10 times too small (a repair gives CRPS -15 to -18 % on rocketsondes). 1/2 to 2/3 of the 4 km waves missing. Jumps at month edges up to 12 K and 32 m/s. T, pressure and density disagree by 1-9 % at 70-85 km.

## E. Problem 2: the lowest 100 ft (0-30 m)

- Below 10 m the wind is constant, 10-50 m a straight line. In neutral air with roughness .03 m the 2 m wind should be about .72 of the 10 m wind.
- 10 m wind and T are only level with the station's own climatology. Calm winds are too rare at 23-50 deg.
- Ground inversions: T rise above 2 K from 10 to 300 m in 16.4 % of balloons poleward of 23.5 deg, 9.9 % in members. Repair built and queued (s1.208; offline CRPS of the rise -2.4 % on 2019-21), no verdict yet.
- Blending in the site's own past values (s1.209, built and queued, no verdict yet): offline 10 m speed -6.3 %, T -4.4 % on balloon truth, but on airport truth the 90 % coverage fell from .84 to .79. Balloon and airport instruments differ.
- 58 % of the training balloons are from before 2010. Many of those hold no wind between the ground and 300 m, and the archive filled it with a straight line.
- At hand: airport reports 2016-21 at 19 sites; Tall Tower data for two European masts (non-commercial licence, checking only); ARM and Cloudnet lidar sites. No table yet at 2 m and 30 m.

- The 10 m wind has almost no daily cycle: at 23 airports the real mean goes from 3.2 to 5.0 m/s over the day, the served model stays at 4.4-4.55 (G0 in the issue report, s1.217, not built). Temperature has about three quarters of its real daily cycle (G8).
- The fault reaches about 1 km. The cycle changes sign with height: the real peak near the ground is around noon, at 80-100 m in the evening, and the model keeps its upper-level rhythm down to 10 m. Over the Great Plains the night jet at 300 m has .40 (July) and .21 (January) of its real swing. About 95 % of the test cases are at 00 or 12 UTC, so the scores could not see this (T9).
- Ground T, humidity and density ranges are too narrow (G7): at 136 balloon sites the served 5-95 % range holds 79 %, 74 % and 81 % of the values where 87 % would be honest, and each site has a fixed offset (sd 1.8 K, 8.8 humidity points, .84 % density).

## F. Problem 3: members too smooth or not physical

- Tropical 12-18 km: about 40 % of the squared 1 km wind steps were lost in a rank reordering step. A repair brings them from .59 to .93 of the balloons (shear score -14.4 %), but the low part of the repair did not pass.
- Very steep T layers at 8-12 km: 79 per 1000 in members, 7 in balloons; a soft limit gives 9.
- Turbulent layers (Richardson number below .25) at 8-12 km: 94 per 1000 against 10.5, because wind and T columns are paired almost at random. Re-pairing gives about 8, but disturbs wind-T links near the ground.
- Wind-temperature tie: correlation of v and T in the lowest km .10 in base members, .32 in the training targets, .29 in balloons. **The generator does not learn a tie that its targets contain.**
- Unstable layers at 500-750 m: 9 % against .5 %.
- Southern members turn the wrong way with height in the lowest km (-.08 against +.28); this starts in the ERA5 stage.
- Warm extremes at 5-12 km too cautious.
- CRPS against the station's own climatology (1.00 = level), bands 0-1, 1-5, 5-12, 12-18 km: u 1.01, 1.00, .98, .95; v .99, 1.00, 1.00, 1.01; T .98, .95, .93, .92.

## G. Clean failures (do not propose again without a new reason)

Low-rank noise per height in place of the present noise; more width, depth, steps or learning-rate sweeps; loss changes without a new signal (strong-wind weight, shear energy score, lapse hinge); 8 samples per row; blends with climatology in the training stage; monthly vortex and annular-mode inputs; localised pad updating with one length; balloon targets for T at all heights; donor balloons from other stations for pad winds. More: `TRIED.md`, `docs/plans/V3_CLOSED_IDEAS.md`, `docs/ideas/ideas.jsonl`.

## H. Running or queued now (do not propose the same)

Repairs: soft lapse limit, wind-T re-pairing with a near-ground term, high part of the rank repair, peaks of fine detail, site's own past near the ground, ground inversions, launch-day update from one earlier balloon, wider T above 34 km, learned height links 19-34 km, pad wind from the station's own balloons.
Cheap screens of bold ideas: a height axis measured from the tropopause; two-stage noise (weather type first, detail second); one net that fills in any partial profile; time series of profiles over a season; several places at once; scoring by flight outcome; one net trained on balloons and ERA5 together with an instrument input. **Variants and better forms of these are welcome.**
Decided on 2026-12-22 and 12-23, all as switches that are off by default: s1.196 PASS (repair of the default model's re-ordering, shear -16.6 / -12.5 %); s1.197 PASS for 0-18 km only (20 flights that stand in for 100; the 0-80 km part was missed); s1.198 PASS (memory per wind pattern over a launch window, -5.8 to -8.0 %); s1.199 FAIL, near miss (corridor noise pattern: 100-300 km -12.7 %, but landing up to 1.5 % worse; variants queued as s1.199v2); s1.219 PASS (parachute falls faster in thin air; the old landing rule is 25-39 % too long from 10 km).
Rules set, not run: log and stability curve below 50 m; the single 0-80 km setting with a whole-profile check.

## I. Newest issue ids

They are in `docs/ideas/issues.jsonl` with the older ones: `iss.21` = the lowest 30 m (section E); `iss.22` = the 0-80 km parts do not act as one draw (section D).

## J. Newer than the text above (issue report rounds 4-8, same day)

- s1.230: design limits at 20-30 km, 1076 balloons of 2022-23: share above the 95 / 99 % limit (should be 5 / 1) is 4.9 / 0.9 for wind, 6.2 / 2.4 for north-south wind, 10.4 / 3.3 on the cold side. Cause: the served 0-18 km top is too warm (-.8 K needed at 16 km, -1.5 K at 18 km) and feeds the layer above. A test with the recipe top is ruled, not run.
- s1.228: members above 18 km are nearly the same across launch hours (link .70 / .86 / .89 for u / v / T after 10 days at 22 km; balloons .16 / .03 / .20 at 23-50 deg). s1.222: a fixed default seed also links members across dates.
- s1.221: the any-site rocketry helper takes its air above 18 km from a simpler shape than the main call. s1.223: the default 250 m output table draws a straight line through the lowest 250 m.
- s1.226: the boundary-layer depth is capped at 1500 m; desert summer afternoons have 2.5-3 km.
- Done since: s1.220 (crash in the rocketry helper), s1.225 (command-line note), s1.227 (corridor pad height and date line).
