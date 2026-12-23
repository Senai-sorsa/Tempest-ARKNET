# Wind at 36-72 km against rocketsondes, 2026-12-22

First check of the served wind above 34 km against real wind measurements. CPU only, no training, no gate. Script `scripts_main/rocket_wind.py` (pass rules written in it before the run), valid log `scripts_main/rocket_wind2.log`.

**Data.** NCAR d855000 (CC BY 4.0): 20,048 soundings, 1969-88, 38 S to 77 N; 12 stations with 200 or more soundings carry the station count. CRPS over 36-70 km. "Table A" = one spread per height, latitude and season fitted on MERRA-2.

| wind | change against served | CRPS | stations better | verdict |
| --- | --- | --- | --- | --- |
| v, \|lat\| >= 15 | table A spread, mean as served | -14.7 % [-14.9, -14.4] | 12/12 | **PASS** (rule 1) |
| v, \|lat\| >= 15 | table A + F1a mean at weight 0.25 | -18.3 % (-4.3 % [-4.5, -4.0] against table A alone) | 12/12 | **PASS** (rule 2) |
| v | F1a weight 0.5 / 0.75 / 1 + table A | -20.7 / -21.7 / -21.4 % | | reported only, not a chosen setting |
| u | table A constant, F1a weight 0.5 (as served now) | -4.6 % [-4.8, -4.4] | 12/12 | **PASS** |
| u | same, weight 0.75 | -4.4 % | 12/12 | PASS |
| u | same, weight 0.25 | -1.7 % | 9/12 (75 %, rule 80 %) | FAIL |

Share of soundings inside the 90 % range, at 40-46 / 48-56 / 58-66 / 66-72 km:

| | served | with table A |
| --- | --- | --- |
| v | .60 / .35 / .22 / .12 | .87 / .88 / .84 / .79 |
| u | .71 / .60 / .51 / .38 | .87 / .87 / .83 / .70 |

**Meaning**
- The served v spread is 1.7-4.8 m/s where the real misses are 10-20 m/s. This is the largest single fault above 34 km.
- The u result disagrees with two earlier FAILs of u spread tables on MERRA-2 and on balance wind. Those two are smoother than the real wind; a rocket also sees waves and tides. So the u spread must be judged on more than one reference.
- A spread fitted on the 1969-78 rockets gives .91-.93 for v in 1979-88: the real spread is somewhat wider than table A at the top.
- Tropics: plain station climatology of v is the best of all (-32.0 %), so there is a mean part we miss, perhaps the noon tide. Untested.
- u poleward of 40 deg is 17.6 m/s too low at 66-72 km, for the served wind and for F1a.

**Limits.** Launches near noon, 1-3 m/s sensor noise, decades outside the fit period, only 3-5 tropical stations. The members were rebuilt offline, not drawn from the served chain.

**First run is invalid for F1a.** `rocket_wind.log` gave F1a the pressure in hPa instead of Pa; its F1a winds are wrong by 20-54 m/s. All F1a and u rows there are void. The script now stops if the pressure is out of range.
