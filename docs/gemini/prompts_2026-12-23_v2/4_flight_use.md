# Problem file 4: from members to flight risk

Attach with `STATE.md`. Date: 2026-12-23. Climatology mode unless said. Codes are sections of `docs/results/report-2026-12-23.md`.

## What users do with the tool

They ask for landing areas, odds over a campaign or launch window, weather along a long flight path, rare design loads, and on launch day a correction from what they can measure. A good profile is not enough if the step from members to the answer is wrong. Code: `tempest_arknet/{api,corridor,rocketry,certify,subgrid,gram_output}.py`, `tempest_weather_v2/obs.py`.

## Luck shared wrongly across time and place (P10, F2)

- A fixed default seed: member i at one place is .98-1.00 alike 14 days apart, .56-.82 (u) at two far places. Odds such as "three good launches out of four" are wrong. No campaign call links days as real weather does. A run of 200 is not the first part of a run of 2000.
- Runs at different hours are by default not one evolving day; the 6 h landing test of the memory option failed, 12 and 24 h passed.

## Corridors and rare loads (F9, F10)

- The corridor ignores pad height by default (at a 1825 m pad: 759 against 817 hPa, wind at 3 km 15.6 against 20.4 m/s). Rows every 250 m from sea level leave the pad value 5-7 hPa and .3-1.0 m/s off. `Corridor.at()` answers for any point on Earth with the nearest track point and no flag.
- Above 18 km members at 22 km are .70 / .86 / .89 alike (u / v / T) after 10 days; balloons .16 / .03 / .20. Tropical u really is .72.
- The rare-load tool uses a frozen copy of the model: the load passed 1.0 % by the sampler is passed .8-3.1 % by the copy, and it moves with the reference draw. It draws a straight line beyond 96 reference members. It assumes one fixed ascent, mean wind only.

## Trajectories and landing (F1, F3, F4, F6, F8)

- Landing point bias: east +.6 km, north -.4 to -.85 km in test flights.
- Descent speed is the same at every height by default, so drift is 25-39 % too long from 10 km and 44-209 % from 30 km (a density-scaled option passed).
- Fine wind detail: peaks 1.2-1.6 times too strong at 2-10 km unless an option is set; none above 18 km (500 m steps failed). Fine T detail has one size for the whole world. The size is set over the whole batch, so one run depends on the others and single runs are never calm or rough. u and v detail are drawn apart, so no real turning layers. Needs steps of 50 m or less and nothing says so.
- No vertical wind outside the boxes; inside it is 1.5-2 times too strong over complex terrain.
- Ellipses hold 46-48 of 50 % and 88-89 of 90 %.

## Launch day (P8)

- The same-day correction from airport reports works at nine US stations only, and makes a good forecast worse: with a 3 h old report T error is 1.61 times that of no correction. Its strengths were fitted for climatology, it compares the report with the forecast at the pad instead of the airport, uses reports up to 6 h old as current, skips calm reports, and can create an impossible 16.7 K/km layer. Best achievable refit: .97-.98 of error for T, .98-1.00 for wind.
- Old forecasts are reused if a download fails, and the run age is never stated. A launch-day balloon updates mainly below 18 km.

## Plain faults and missing things (P7, P13)

Dates before 1980 crash; `--mode ai` errors outside the boxes. Not done at all: rain, icing, lightning, visibility, real cloud; weather that changes during a flight outside the corridor tool.

## Judging (T11, T12, T14, T15, T16)

No test compares two places or two functions for the same place; flight helpers are tested for running, not against a physical reference; tests feed them made-up samples; scores are taken at model heights, never on the table a user gets; exported files are checked for format only. We hold no real flight or landing data.

## Already in work (do not hand these back to us)

Seed tied to site and date; corridor noise pattern and launch-window memory; launch-day balloon update; extra rows near the ground; diagnosis of the frozen copy.
