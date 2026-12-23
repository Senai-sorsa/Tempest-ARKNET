# GFS forecast sent up through the chain: 24 dates (s1.173)

Date: 2026-12-22. Offline, CPU only. Forecast mode, not the any-date climatology. Data: 24 dates 2019-21, 12 UTC, leads 24 h and 120 h; nothing from 2022 on. The rule was written in the header of `scripts_gfs_24dates/g2_score.py` before the first scores. Logs: `scripts_gfs_24dates/g2b_score_{24,120}.log` (`g2_score.log` is the faulty first run, kept).

## Question
The 18 km error travels upward. If the GFS forecast replaces our own 18-34 km layer and feeds F1a, how much of the error up to 70 km goes away?

- **chain**: GFS at 16-18 km, then our 19-34 km model, then F1a (what forecast mode does today).
- **gfs34**: GFS at 18-34 km, then F1a. No blend weights.
- **blend**: gfs34, with a fitted mix of raw GFS and F1a up to 50 km.
Bias, spread and weights come from the other dates only.

## Correction, 2026-12-23
The first scores (`g2_score.log`, -52 / -34 % at 34-50 km) were wrong in size. The GFS files of these 24 dates were cut at 70 hPa (17-19 km), so:
- gfs34 had no input at 18 km over most of the globe and gave "missing" above 34 km. The score dropped those rows without a word; what was left above 34 km was almost only cold polar columns.
- The chain it was compared with got its 16-18 km values held constant from the 70 hPa level, which made it worse than it is.

Repair (`g1b_rows.py`): 150, 100 and 85 hPa are filled from MERRA-2 at the same date and hour. Every row is now present at all latitudes (`scripts_yesterday/m3c_nan_fixed.log`). The filled levels are an analysis, not a forecast, and all arms get them; the size of that effect is not known. The rule and the scoring code are unchanged. The earlier 3-date test used full files and is not affected.

## Result: both rules still pass at both leads, with smaller gains
CRPS change against the chain (negative is better), 95 % range over dates. Logs: `g2b_score_24.log`, `g2b_score_120.log`.

| what | height | 24 h blend | 24 h gfs34 | 120 h blend | 120 h gfs34 |
|---|---|---|---|---|---|
| T, MLS | 34-50 km | -34.5 [-36.9, -31.9] | -24.4 | -20.6 [-23.3, -18.0] | -17.5 |
| T, MLS | 50-60 km | -6.2 | -8.2 | -4.6 | -8.0 |
| T, MLS | 60-70 km | -5.8 | -6.9 | -5.6 | -7.3 |
| T, SABER | 34-50 km | -32.7 | -20.6 | -22.9 | -15.7 |
| T, SABER | 50-60 km | -13.0 | -6.0 | -12.3 | -5.6 |
| T, SABER | 60-70 km | -6.1 | -4.5 | -6.3 | -4.8 |
| T, balloons | 20-34 km | -41.3 | -41.6 | -33.3 | -32.8 |
| T, winter pole, MLS | 36-70 km | -29.9 | -24.6 | -18.9 | -19.5 |
| u, balloons | 20-34 km | -46.5 | -46.1 | -38.5 | -37.5 |
| v, balloons | 20-34 km | -31.5 | -31.1 | -24.7 | -23.7 |
| u, balance wind | 34-50 km | -50.7 | -36.4 | -40.6 | -33.3 |
| v, balance wind | 34-50 km | -28.1 | -18.4 | -24.2 | -15.8 |

- Rule A (T at 34-50 km at least 5 % better, on 80 % of dates, balloons not worse): PASS. The blend is better on every date at both leads.
- Rule B (winter pole, 36-70 km): PASS. Pole-only weights change little (-1.5 to +0.4 points).

## Is it believable?
The repaired blend agrees with the earlier 3-date test (-34.5 / -20.6 % now, -31 / -23 % then). The first scores did not, and that gap was the sign of the fault.

## What to build
0. Keep the GFS levels from 200 hPa up, not from 70 hPa. The served path must not run without a value at 16-18 km.
1. gfs34 first. It has no blend weights.
2. The blend as a second arm, only up to about 46 km. It is worth 3-12 more points for T at 34-50 km and more for winds, so it matters more than the first run suggested.

## Limits
- Raw GFS T at 50 km jumps between 2021-03-01 (about 5 K too cold) and 2021-04-21 (3 K too warm), and only the later files reach 60 km. This is probably a GFS version change (not confirmed). Raw GFS above about 46 km needs its own correction per version.
- The range is too narrow in places: gfs34 on SABER covers .79 at 50-60 km (chain .79) and .85 at 60-70 km; winter pole 20-34 km on SABER .73-.79 (chain .65). Aim: .90.
- No lidar rows. In the earlier DEV look the lidar at 20-34 km got worse (7 nights).
- MERRA-2 and balance winds are not independent wind observations, and there are no rockets in 2019-21. Winds above 34 km are therefore less certain than T.
- Leads beyond 120 h are untested.
