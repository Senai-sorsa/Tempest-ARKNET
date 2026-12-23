# The training truth above 34 km holds an instrument pattern, and one height curve takes it out (2026-12-22)

(m) measured here, (r) reasoned. CPU, minutes. Fits on 2021 or earlier. Scripts and logs: `scripts_wind_referee/`.

## What was found
1. SABER minus MLS temperature is nearly the same at every latitude and is a wiggle in height, up to 5 K (m, `zm.log`).
2. MLS data entered MERRA-2 above 5 hPa in August 2004. At that date MERRA-2 minus SABER jumps by the MLS minus SABER curve: correlation .90, slope .67 (m, `brk.log`).
   Its rms distance from SABER went from 0.97 K to 2.38 K.
3. Ground lidar, which does not lean on SABER, sees the same jump at 3 of 3 sites: correlation .90, slope .93 (m, `brk_lidar.log`; rule was .6 and 2 of 3).
4. F1a learned it. Its T was trained on 2005 and later only, so it holds the MLS-era pattern, not a mix of two climates. F1a's mean error by height is 0.68 x the SABER minus MLS curve, correlation .98 at 36-64 km (m, `curve.log`).
   It is about 2-3 K too warm at 46-50 km and 3-4 K too cold at 54-58 km.
5. Rocket winds, a third witness, side with SABER on the latitude part below 1 hPa and are undecided above (m, `ref.log`).
   They cannot see an error that is equal at all latitudes, which is most of this one.

## The repair and its score
One number per level, SABER minus F1a on 2016-21, zero up to 44 km, half at 46 km, full from 48 km (`curve_fit.npz`).
Rule set before: at least 5 % better on SABER DEV and on lidar 2000-2021 (sites equal), CIs below 0, 3 of 4 sites, no band worse by over 1 % on lidar.

| T CRPS 36-70 km | SABER DEV | lidar 2000-2021 | lidar before Aug 2004 | MLS DEV |
|---|---|---|---|---|
| curve, all levels | -7.9 % | -10.8 %, but 36-46 km +1.7 %: FAIL | -12.5 % | +22 % |
| **curve from 46 km up (the one repair)** | **-7.6 % [-8.6, -6.7]** | **-11.0 % [-12.7, -9.2], 5 of 5 sites, worst band +0.8 %: PASS** | -12.7 % | +21 % |
| the same + one sd factor per level (reported) | -9.1 % | -13.8 % | -15.8 % | +18 % |
| old 30-term correction by latitude and season | -10.4 % | -8.8 %, 36-46 km +2.8 % | -10.0 % | +23 % |

- The plain curve beats the 30-term correction on lidar and loses to it on SABER, so part of the latitude and season terms copies SABER's own errors (r).
- ln rho rms on SABER, bands 36-46 / 48-56 / 58-66 / 68-76 km: 1.95 / 3.00 / 4.59 / 7.06 % to 1.93 / 2.86 / 4.56 / 6.79 % (m). Small.
- A shift equal at all latitudes makes no thermal wind, so winds stay as they are (r).

## Limits
- The repair was chosen after seeing the 36-46 km lidar miss, on the same lidar nights.
- Lidar: five sites, four of them 19-48 N and one in the south with 8 nights. All at night. Above about 65 km lidar leans on its own start value.
- MLS gets 21 % worse by construction. Whoever judges with MLS or MERRA-2 after 2004 will see a loss: those two judges are not independent of each other.
- It assumes SABER itself did not step in August 2004.

## What follows
- s1.177: serve the curve and the sd factor, opt-in. Replaces s1.169 and s1.170.
- s1.178: take the pattern out of the training truth, one curve per era, and retrain F1a. Also removes a false jump in time that F1a now has to treat as weather.
- Every earlier verdict above 45 km that used MERRA-2 or MLS temperature as the only judge deserves a second look.

## Correction, 2026-12-23: a lidar site was missing
The position of Hohenpeissenberg was missing in the lidar cache, so its nights were dropped. Rerun with it (`scripts_yesterday/redo_curve_rep_nopath.log`): lidar 2000-2021 -10.8 % [-12.3, -9.1] (was -11.0), with the sd factor -13.4 % (was -13.8), Hohenpeissenberg alone -7.6 %. Verdict unchanged.
