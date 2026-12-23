# Problem file 2: one 0-80 km profile

Attach with `STATE.md`. Date: 2026-12-23. Numbers: climatology mode, fits up to 2021, truth 2022-23 unless said. A * marks a number measured on an earlier net and not re-run. Codes are sections of `docs/results/report-2026-12-23.md`.

## The goal

One call, one setting, one continuous 0-80 km profile per member (u, v, T, humidity, pressure, density): no visible join, physically consistent, honest spread and limits at every height, members that are one draw from ground to top, and no accuracy lost below. It has never been scored as one product (T1), and there is no Earth-GRAM 2026 comparison above 18 km (T2).

## The chain today

0-18 km neural generator (44 heights, 32 random numbers) -> 18-34 km regression chain on the member's own top values, own noise -> 34-80 km second chain (36-76 km) -> MSIS. Code: `tempest_arknet/api.py` (`_extend_top`, `_strat_ext`, `_msis_columns`), `tempest/output/{strat_ext,upper_f1a,global_atmosphere}.py`.

## A. The product is not one thing (P2-P6, P9, B10, D5, D6)

- Each repair is a separate switch with its own file, off by default, judged alone; they can interfere. Passed work above 34 km was never connected.
- Missing files fall back quietly to a standard atmosphere. The default top is 30 km.
- Different calls give different air for the same place: the corridor, the any-site rocketry helper (it holds 18 km wind and T offset to the top: 13 against 51 m/s at 46 km), the single profile.
- A second regional model serves launch-site boxes: 2.4 K and 1.4 m/s jump at 10 m within 10 km of the edge, 1-2 K and 1-2 m/s aloft.
- With a pad above or below the model ground, T, p and density are read at the right height above sea level but the wind is not (u off 1-4 m/s at 3-8 km for an 800 m pad).
- The 19-34 km model in use was trained on years that include the test years, so its scores are flattered.

## B. The draw does not hang together (B4, iss.19, iss.22)

- Correlation of levels 3 km apart, members / balloons: 30-60 deg u .91/.71, T .87/.65 at 14-17 km; 0-15 deg u .61/.06, v .61/-.14, T .12/-.37.
- T at 1-5 km against 12-18 km: members -.07, balloons -.44. Warm troposphere and cold tropopause layer: -.24 outside tropics and -.62 tropics in balloons, -.06 and +.02 in members. So pressure aloft is spread too widely.
- One single 0-80 km net tested in emulation: within .5 % of the chain per band but worse exactly at 18 km (wind step +5 to +13 %). Real residual columns as shared noise gave up to 3 % better u, v at 30-48 km. Training the lower generator together with upper levels, and large generative nets, are untested.
- Join at the 18 km top: its error is carried up (19-22 km CRPS 36-44 % worse than with the balloon's own top; most is day-to-day weather). The 11-15.5 km splice of two training targets loses variance.

## C. 18-34 km (S1-S9, S11)

- The QBO table ends 2025-12; a year-old guess doubles tropical u error; lower and upper parts draw two different guesses. Even with known QBO, tropical T in the east phase is 10 % worse than station climatology.
- Members 1.2-1.4 times too rough at 30-34 km; T twice too rough poleward of 60 deg, .77 times in the tropics. Arctic January join at 34 km steps in density in 19 % of runs (honest 5).
- Bias: u -.9 to -1.8 m/s, T +.6 to +.8 K at 23-30 km. Humidity held constant above 18 km (5-50 times too much water).
- Errors are shared by regions and seasons: the 90 % range of a station's monthly mean holds the truth about half the time. After sudden warmings u is off -7.8 m/s, T +2.5 K. Two sites at the same time share nothing (real correlation .64-.81 within 700 km).

## D. 34-80 km (U1-U14)

- v has no life: steps .05 m/s at 45-48 km, level likeness 1.00. Waves of a few km missing: strong inversions in 24 % of real columns, 4 % of draws; 4 km T steps real 7.7 K at 54 km and 17 K at 72 km, draws 4-5 K.
- 90 % ranges: v holds 70 to 17 %, u 70 to 52 %, T 83 to 61 %; density spread 3 times too small at 36-44 km. No spread above 85 km; density 4.5-6.5 % high at 78-90 km.
- Mean T copies the reanalysis: +2 K near 46-50 km, -2 to -3 K at 54-58 and 66-70 km against satellite; 56-76 km cold and narrow (1-99 % holds 82 %).
- Mean jumps on the first of a month: up to 12 K and 32 m/s; 10-15 m/s at 45 km within two hours on New Year's night.
- Pressure, density and T disagree by 1-9 % at 70-85 km. Pressure depends on the output step the user asks for (2.3-3.5 % at 5 km steps).
- The daily tide is off by default (v -4.3 m/s at 48-56 km at launch hours); the 12 h tide is in no table. Space weather fixed. At the poles the same wind differs 13-43 m/s between points 11 km apart. High mountain sites feed the upper net wrong inputs (8.6 K, 13 m/s). Polar winter day-to-day is a limit without same-day data.

## E. Judging (T3, T4, T8, T13)

Several coherence checks are only partly run; the QBO rests on two tropical stations and warmings on 3-5 cases; above 34 km each instrument has its own bias, so two must agree. Real balloons stop near 34 km; above that are rocketsondes, lidar and satellite.

## Already in work (do not hand these back to us)

A single 0-80 km setting with a whole-profile check; shared monthly error; time law for the 19-34 km draw over hours; wider T and wind spread above 34 km; learned height links 19-34 km; one net that fills any partial profile; a height axis from the tropopause; two-stage noise.

Related ids in `docs/ideas/issues.jsonl`: iss.07, .08, .15, .18, .19, .22.
