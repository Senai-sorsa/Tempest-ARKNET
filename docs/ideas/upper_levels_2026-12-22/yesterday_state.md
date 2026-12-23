# The sky of a few hours ago, above 34 km

Date: 2026-12-23. Offline, CPU only, no gate. **Now-cast mode only** (satellite data of the same day). Not the any-date climatology and not a forecast score. Fit on 2021 or earlier; 2022-23 are a look only.

## Why
59-75 % of the temperature error above 34 km is large waves of that day (`ozone_and_budget.md`). The column below cannot tell where they are. A satellite pass a few hours old can.

## How long does the error last? (`y1_memory_2sites.log`, two lidar sites)
The error of one night is still there the next night (correlation about .5 to .6 in winter) and is gone after about ten days. That is why the ten-day-old map failed earlier. Last night's lidar profile gives -10.0 % at 36-46 km and -4.6 % [-7.8, -1.1] rms at 50-70 km: just under the 5 % limit, so a near miss.

## Same-day passes (`m2_lag{1,4,8}.log`)
MLS minus F1a, with the fixed MLS pattern removed (10 deg latitude x season), smoothed in latitude, longitude and age, one factor per height. Judge: SABER, another instrument. Base: true column with the s1.177 curve. 5,849 profiles. Rule set before: at least 5 % at 50-70 km, range below 0, no band worse.

| age of the passes | 36-46 km | 48-56 km | 58-66 km | 68-76 km | 50-70 km |
|---|---|---|---|---|---|
| 1 h or more | -15.0 | -11.0 | -11.7 | -9.8 | **-11.0** [-12.6, -9.6] |
| 4 h or more | -11.4 | -8.0 | -9.1 | -6.7 | **-8.1** [-9.6, -6.8] |
| 8 h or more | | | | | -4.8 [-6.2, -3.6] |
| control: about 10 days | -0.2 | -0.5 | -0.4 | -0.7 | -0.5 |

**PASS up to 4 h, just under the limit at 8 h.** Tropics gain little (-2.2 %), 25-50 deg most (-11.0 %), winter pole -12.1 %.

## Does it add to a GFS forecast? Yes (`m3fix_lag{1,4}.log`, 24 dates 2019-21, 8,549 SABER profiles)
On top of the 24 h GFS chain at 50-70 km: -10.9 % [-12.6, -9.1] with passes 1 h old, -7.7 % [-9.1, -6.2] at 4 h; on top of the GFS blend -10.5 and -7.5 %. GFS fixes the layer below 50 km, the passes the layer above. `m3_lag{1,4}.log` were run on faulty GFS rows and do not count (see `gfs_24dates.md`).

## Limits
- MLS was used in its final version. The near-real-time version is less accurate and was not tested.
- Aura is near the end of its life. The method needs some limb sounder; none other was tested as the source.
- Passes come from the same UTC day only, so only hours after 09 UTC were scored.
- Temperature only.

Plan row: s1.180.
