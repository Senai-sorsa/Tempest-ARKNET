# A surrounding weather map as an input to the 36-76 km net

Date: 2026-12-23. Offline, CPU only. Live and forecast modes only: an any-date draw has no map. Fit on 2019 or earlier, stop on 2020-21, 2022-23 is a look only.

## Idea
F1a sees one column. Large waves tilt with height, so the neighbours at 18-34 km could tell what the column cannot. The map is given as waves 0-3 of T, U, V and pressure at 18-34 km, at the own latitude and 10 and 20 degrees north and south.

## Rule (before the run)
Map net against a column net of the same size, same rows, two seeds each: at least 5 % lower rms on MERRA-2 36-70 km and at least 3 % on SABER.

## Result: real but too small
Rms change against the column net, 95 % range:

| input | MERRA-2 | SABER | SABER, winter poleward of 40 deg |
|---|---|---|---|
| whole map, 650 numbers | -2.1 [-3.1, -1.2] | -0.9 [-1.8, -0.0] | -1.4 [-3.1, +0.3] |
| own latitude, waves 1-2 | -2.5 [-3.5, -1.4] | -1.3 [-2.2, -0.4] | -2.3 [-4.1, -0.3] |
| 40 main patterns | -1.3 [-2.2, -0.5] | -0.1 [-0.9, +0.8] | -0.5 [-2.0, +1.2] |

- The gain sits below 46 km (winter -6 %), where a GFS forecast already gives -35 % (row s1.173). Above 56 km: nothing.
- The whole map overfits: training loss .35 against .66 on held-out years. Only about 1,000 independent days exist in the files.
- The column net alone is no better than the shipped F1a.

## Three slips found on the way (earlier runs are marked invalid)
1. Nets fitted on what F1a leaves on its own training rows learn nothing.
2. MERRA-2 T before August 2004 is 13-15 K off at 70 km.
3. Columns with a missing top were dropped, which removed most cold polar columns.

## Verdict
FAIL by the rule at 18-34 km.

## Second try: map and own column up to 46-48 km (`m6_high.py`)
A GFS forecast is good up to about 46 km, so the net was given more height. Against the own column up to 48 km: own latitude -1.0 % on MERRA-2, -0.8 % on SABER; with 10 and 20 degrees north and south -2.9 % [-3.9, -1.7] and -1.0 %. The rule asked for 5 % and 3 %. **FAIL: a surrounding map is a dead end for T.** Winds were not tested.
What does help is the own column itself: knowing it up to 48 km instead of 34 km is worth 13 % on MERRA-2 and 6.5 % on SABER. That supports row s1.173 (GFS above 34 km).
Scripts and logs: `scripts_map_in/` (`m3_scratch.log`; files with `invalid` or `biasedrows` in the name are not results).
