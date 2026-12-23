# Problem file 1: the lowest 200 m

Attach with `STATE.md`. Date: 2026-12-23. Numbers: climatology mode, fits up to 2021, truth 2022-23 unless said. A * marks a number measured on an earlier net and not re-run. Codes (G0, P11 ...) are sections of `docs/results/report-2026-12-23.md`.

## What this layer is for

A Monte Carlo flight simulation draws many members and flies each one. From this layer it reads: wind at the launch rail and just after it (rail exit, weathercocking, pitch and yaw), shear and gusts, air density at the pad (thrust-to-weight, early drag), calm or not, inversions, launch wind limits, and the last part of the descent under parachute. It needs each member to be a believable profile in height AND the spread across members to give honest odds, at any place on Earth, mostly places with no weather record.

## How it is made today

| Height | What happens |
| --- | --- |
| 0-10 m | wind held at the 10 m value |
| 10-50 m | straight line |
| 10, 50, 100, 150, 200 m and up | values from the generator (44 heights to 18 km, 32 random numbers per member, one step). Trained on ERA5, then a short fine-tune on balloons |
| after the model | member rescaling and reordering; a blend toward a smooth climatology table, weight up to .7 at the ground |
| output table | one row every 250 m by default, so the model's 50-200 m values are dropped |

Code: `tempest/generator/{model,train}.py`, `tempest_arknet/{api,subgrid}.py`, `tempest/output/`.

## What is wrong

**Time of day (G0, G8, F5, T9)**
- 10 m wind at 23 airports: real mean 3.2 m/s at 06 h solar, 5.0 at 15 h. Model*: 4.4-4.55 all day. Night wind 1.1 m/s too strong.
- Share of wind above 8 m/s: real 5 % at night, 13 % afternoon; model* 11 % always. Calm (< 1 m/s): real 15 to 4 %; model* 8 to 6.5 %.
- Share of the real daily cycle held (1 = perfect): ERA5 .19, model .25. The regional model in the Texas box, trained on hourly station data, has .84.
- The blend toward climatology removes much of what is left: share .25 without it, .09 with it (land sites).*
- About 91 % of training balloons and 95 % of test cases are at 00 or 12 UTC.
- The fault reaches about 1 km and changes sign with height. Oklahoma Doppler lidar, share of the real cycle in the model*:

| Month | 100 m | 300 m | 500 m | 1000 m |
| --- | --- | --- | --- | --- |
| July | .83 | .40 | .45 | .62 |
| January | .29 | .21 | .24 | |

- A European mast shows the real peak near noon at 10-40 m and late evening near 100 m; the model keeps the upper rhythm down to 10 m.
- 2 m temperature holds .76 of its cycle with right timing (only .45 where the real range is under 3 K, and .35 in the tropics). So the model does get the hour.
- The best launch hour cannot be chosen: hours differ in T but hardly in ground wind.

**Shape in height (G1, P11)**
- Below 50 m there is no real model: real wind follows a curve, near zero at the ground, and at night 30 m can blow while 2 m is calm.
- The default 250 m table is up to 23 % low at 100 m against the model's own fine table, keeps only 27-46 % of the strongest wind change in the lowest 250 m, and can be 3.2 K off in a shallow night inversion. On a real mast it reads too weak at 40-98 m.

**Place (G2, T10)**
- At 10 m we beat both Earth-GRAM versions, but only tie the site's own past climatology, and lose speed to it by 5.5 % on balloon truth.
- Fixed offset between sites: mean wind error sd .7 m/s, worst +2.0; this alone is 38 % of the squared error of hourly means. T: 1.2 K.
- The inputs describe a place only at grid scale. Balloon improvements vanish at stations left out of training.

**Members and ranges (G3, G4, G5, G7)**
- Too few calm hours at 23-50 deg. Balloons report calm with an inversion in 10 % of cases, members 2-3 %.
- Inversions over 2 K between 10 and 300 m, poleward of 23.5 deg: balloons 16 %, members 10 %. ERA5 already has too few.
- Turning of wind from 10 m to 1 km: members +5.6 deg, balloons +20.9 (north); -6.7 against -13.5 (south). The mean turns correctly and ERA5 is right (+20.1). In the lowest km the southern members turn the wrong way (-.08 against +.28).
- Ground ranges at 136 balloon sites (honest 5-95 % would hold 87 %):

| Value | Held | Spread sd | Offset between sites sd |
| --- | --- | --- | --- |
| T | 79 % | 3.3 K (rms error 4.3) | 1.8 K (worst +6.0 / -4.8) |
| Humidity | 74 % | 10.7 (rms 15.5) | 8.8 points (worst +42 / -31) |
| Density | 81 % | 1.4 % (rms 1.9) | .84 % |


**What the user receives (P12, F7)**
- The OpenRocket file puts day-to-day spread (32-62 % of the mean wind) in the column OpenRocket reads as gust strength; for a single member it writes 0.
- Boundary-layer depth is capped at 1500 m; desert summer afternoons have 2.5-3 km.

**Truth and judges (G6, D1)**
- No standing score table exists at 2 or 30 m. The gust module was fitted at two US sites.
- 41 % of 1991-2000 soundings (12 % in 2022-23) have straight-line filled wind in the lowest 300 m.
- Balloon, airport and mast instruments read differently at the same place.
- At hand: airport reports 2016-21 (19 sites), balloons, ERA5, two European masts (non-commercial: judge only), ARM and Cloudnet lidar.

## Already in work (do not hand these back to us)

A repair of ground inversions; blending in a site's own past record; a stability-dependent curve between 2 and 50 m; a correction table by solar hour, height, month and latitude belt.

Related ids in `docs/ideas/issues.jsonl`: iss.06, iss.17, iss.21.
