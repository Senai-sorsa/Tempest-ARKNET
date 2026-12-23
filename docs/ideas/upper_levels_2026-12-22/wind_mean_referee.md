# Can the average wind above 36 km be improved? No (2026-12-22 night)

Judge: rocketsondes 1969-88 (another era than the training data). Scripts and logs: `scripts_wind_referee/`. Offline, CPU, no gate, no product change.

| idea | result (u CRPS) | verdict |
|---|---|---|
| Add the SABER minus MLS wind pattern (`du.py`) | 36-70 km +2.1 % [+1.5, +2.9], 0 of 10 stations better | FAIL. On the balance wind alone it was -0.8 %, under the 2 % rule |
| Fade F1a out between 60 and 68 km (`fade.py`) | 60-76 km, 15-45 deg: +0.6 % (1969-78), +2.2 % (1979-88) | FAIL |
| Repair: F1a daily departures on the balance-wind mean (`fade2.py`) | -0.5 % and +0.3 %, ranges cross 0 | FAIL, closed |

What was learned
- The served 0.5 blend is close to the best fixed mix. Weights fitted on 1969-78 gain nothing on 1979-88 at 60-76 km, 15-45 deg.
- The two halves have opposite mean errors at 15-45 deg above 66 km: F1a is 9-15 m/s too easterly except in March-April, the balance wind is nearer except in March-April (9-17 m/s too westerly). F1a still helps because it carries day-to-day information.
- The rockets are not spoiled near the top of the sounding (`top.py`): offset in the first 2 km is +0.8 m/s (44-58 km) and +1.7 m/s (60-70 km), under the 3 m/s rule. This cannot be tested poleward of 45 deg above 66 km, because no sounding there goes 8 km higher.
- Open: poleward of 45 deg at 68-70 km rockets are about 10-23 m/s more westerly than the model in summer and in winter alike. Few launches (47 and 26 at 70 km). Same sign in opposite seasons may mean a judge fault; not shown.
- The MERRA-2 daily tide does not explain the summer gap at 15-45 deg (6.8 m/s at 70 km becomes 9.1).

Slip, fixed: `month` in the rocket file runs 0-11. The first runs of `top`, `sumu` and `fade` read it as 1-12, so their seasons were one month off (`*_wrongmonth.log`, do not use). No verdict changed. `du.py` was right from the start.
Limit: the fade shape was picked after looking at mean errors from all years, so a pass would not have been blind.
