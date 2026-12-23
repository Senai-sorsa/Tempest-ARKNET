# Waves steered by each member's own wind: does it work above 34 km?

Offline tests, 2 CPU threads, no gate, nothing trained. Folder `scripts_steered_waves/`; rules are at the top of the scripts, ideas in `ideas_before_tests.txt`. (m) measured, (d) derived, (g) guess.
Years: rockets 1969-88 (the draw: fit 1969-78, score 1979-88 at unseen stations), SABER temperature with MERRA-2 wind 2002-21 (fit 2002-14, judge 2015-21), 2022-23 looked at only.
Brackets are 95 % ranges from resampling station-months (rockets) or days (SABER).

## Bottom line

1. **No. Steering the waves by each member's own wind does not improve the draw.** The fixed-size SABER map stays the best form. The bar was 5 % better; the result is 0.0-0.1 % worse on
   2 and 4 km wind change, and the log score is worse by .19 [.10, .28] per column (m).
2. **The physical link is real but small.** On SABER the own wind and stability profile explains 7.0 % [6.3, 7.7] of the wave-size differences left after place, month and hour; that is own profile
   minus another column's profile from the same band and month. About 33 % is reachable at all, so the wind tells about a fifth of it (m). It is strongest poleward of 40 deg (9.6 %).
3. **Direction and vertical wavelength do not follow the own wind** to any useful degree (m). Those two lines are stopped.
4. **The heavy tail is not touched.** Largest shear per column, 99 % point: rockets 20.1, fixed map 15.4, steered 15.5 m/s per km (m).
5. **Better predictors of size cannot rescue these scores.** Even if every column's regional wave size were known perfectly, 2 km CRPS would fall by only 0.2 % and the 99 % shear would go from
   15.1 to 16.2 (d, simulation). This closes the line on these scores, not just this version of it.

## 1. Does the own wind set the wave size?

Wave size = log energy of 3 km second differences, 40-60 km. "Gain" = share of the leftover squared error removed out of sample, own profile minus another column's profile.

| Test | Rows | Gain | Rule | Log |
|---|---|---|---|---|
| Rockets, own wind up to 35 km | 9,531 | .020 [.011, .029] | | s1_ownwind |
| Rockets, own wind 40-60 km too | 9,531 | .051 [.041, .063] | met on paper, **leak** | s1_ownwind |
| Rockets, leak repaired, below only | 10,934 | .013 [.007, .020] | | s1b_served |
| Rockets, leak repaired, whole column | 10,934 | .018 [.010, .027] | **FAIL** (needs .02) | s1b_served |
| Same, poleward of 40 deg (4 stations) | 2,488 | .047 [.022, .075] | look | s1b_served |
| SABER T with MERRA-2 wind, below only | 65,494 | .033 [.028, .039] | | s2_saber2 |
| **SABER T with MERRA-2 wind, whole column** | 65,494 | **.070 [.063, .077]** | **PASS** (needs .05) | s2_saber2 |
| Same, below 15 / 15-40 / above 40 deg | | .033 / .048 / .096 | look | s2_saber2 |
| Same, 2022-23 | 18,720 | .083 [.067, .101] | look | s2_saber2 |

- **The leak:** when the wind that predicts comes from the same rocket as the waves, a simulation with random wave size and no true link gives .092 [.078, .106], more than the real .051.
  The repair uses only balloon-like wind at 18-34 km and the served smooth column; its simulation gives -.004.
- SABER has no such leak: temperature waves from one instrument, wind from another source.
- By height on SABER: 30-40 km .057, 60-74 km .025. Best single terms: wind speed at 32 km (.028), 40 km (.021), 25 km (.021).
- **Wave size lasts for days.** Launches 0.5-3.5 days apart agree in size with correlation .34-.36 after station and season are removed (m), far more than the wind explains (d).
  So a regional wave size exists; the wind profile is a poor way to know it.

## 2. Direction and wavelength

| Test | Own minus other | Reachable | Verdict | Log |
|---|---|---|---|---|
| Vertical wavelength, SABER, whole column | .014 [.011, .018] | .27 | stop | s3_wave_shape |
| Vertical wavelength, SABER, below only | .002 [.000, .003] | .27 | stop | s3_wave_shape |
| Wave direction along own balloon wind, rockets | -.006 [-.014, +.001] | | stop | s3b_direction |
| Wave direction along own served wind, rockets | -.005 [-.010, +.000] | | stop | s3b_direction |

The wavelength shifts the way theory says (poleward of 40 deg), but by a tiny amount. Direction shows only a weak fixed elongation, the same whichever wind is used.

## 3. The draw: 2,636 unseen rocket columns, 1979-88, 36-60 km

Wave variance = fixed SABER map times exp(k x size rule from SABER). The one allowed repair fits k on the 1969-78 half: it came out 1.5 at one half and 0.0 at the other, so it is not stable.
All in `s4_draw.log` unless said. CRPS is % change against the fixed map; positive is worse.

| Score | Fixed map | Own, k = 1 | Own, k fitted | Other column, k = 1 | Five numbers |
|---|---|---|---|---|---|
| CRPS 2 km change, u / v | 0 | +.05 / +.08 | +.04 / +.07 | +.06 / +.08 | +1.5 / +4.8 |
| CRPS 4 km change, u / v | 0 | +.02 / +.06 | +.03 / +.06 | +.05 / +.06 | +1.0 / +4.1 |
| Log score per column | 0 | -.185 [-.279, -.097] | -.200 [-.289, -.123] | -.245 [-.347, -.151] | -22.98 [-24.76, -21.31] |
| 90 % range u, 40-46 to 68-70 km | .87-.92 | .87-.92 | | | .71-.89 |
| 90 % range v, 40-46 to 68-70 km | .91-.93 | .91-.93 | | | .68-.87 |
| Largest shear 50 / 90 / 99 % (rockets 8.6 / 13.7 / 20.1) | 8.5 / 11.7 / 15.4 | 8.4 / 11.7 / 15.5 | 8.4 / 11.7 / 15.4 | | 6.1 / 9.3 / 13.0 |
| Rockets above members' 95 % point (should be 5 %) | 15.3 % | 16.3 % | 16.1 % | | 43.2 % |
| CRPS of the largest shear | 0 | +1.25 [.40, 2.08] | +1.39 [.61, 2.25] | +1.38 | +42.4 |
| Layers past -9.8 K/km (SABER .070 %) | .038 % | .036 % | .038 % | | |

- Own against other column, log score: +.059 [-.037, +.161]. The draw cannot tell a member's own weather from someone else's.
- Layer row: temperature waves with 1 K noise added, SABER 2020. Without noise there are none.
- **Join at 34-38 km: not solved, and not rerun.** The size factor averages .99 there, so the roughness ratios stay those of the fixed map (d): against rockets' 0.94-1.09, the fresh start gives
  u 1.40 / .95 and v 1.09 / .86 at 34 / 36 km (from `s5c_repair.log`). Linking the waves through the wind below would need the size or direction link that failed above.

## 4. Why it fails (`s5_why.log`, written after the draw was seen, no pass rule)

| If the truth were ... | Log score gain | CRPS 2 km u | Largest shear 99 % |
|---|---|---|---|
| exactly the own-wind rule, k = 1 | +.057 | -.04 % | 15.4 to 15.4 |
| twice as strong, k = 2 | +.192 | -.15 % | 15.4 to 15.7 |
| SABER's full regional size spread, known perfectly | +.285 | -.21 % | 15.1 to 16.2 |

- The rule moves wave variance by only about 16 % (one sd), so there was almost nothing to win.
- It does not carry over from SABER to rockets at 15-40 deg: slope .23 [.11, .36] where 1 is right, and none below 15 deg (-.16 [-.31, .00]). Poleward of 40 deg it does:
  slope .98 [.80, 1.17], correlation .18 [.15, .22]. The draw there: log score +.106 [-.256, +.480] on 379 columns, not resolved, and still capped by the table above.
- The missing tail is therefore not a matter of regional size. It must come from within a column: short bursts, breaking layers or rocket errors (g).

## 5. What a user gets

Nothing new to serve. One fact worth keeping: poleward of 40 deg a member's wave size depends slightly on its own wind speed at 25-40 km (the logs give strength, not direction of the effect).

## 6. Proposed row

**None. s1.176 stays free.** Nothing here passed its rule in the draw. The fixed-size SABER map (s1.175) is unchanged as the candidate, and should not get a wind-dependent size.
If someone returns to this, the open target is bursts inside a column (non-Gaussian waves), not a better predictor of the size of the whole column (g).

## 7. Killed

Size from own wind (true, too small). Size with fitted strength (unstable). Wavelength from own wind. Direction from own wind. Longitude pattern of planetary waves as a size predictor (.002).
Rocket wind 40-60 km as predictor of the same rocket's waves (leak).

## 8. Not checked, and limits

- The join was derived, not rerun with the varying size.
- MERRA-2 wind was used for SABER, not the served members; served members' own winds are smoother and less exact, so the link would be weaker there (g).
- MERRA-2's top level is often missing (76 km 55 %, 74 km 3.6 % of profiles) and was filled from the level below.
- Rocket size tests 1969-88 left out two-year blocks, not stations; only the draw used unseen stations. Rockets poleward of 40 deg are 4 stations. Rocket noise estimates come from the earlier wave work.
- SABER sees waves longer than a few km and few short horizontal ones; a link for the unseen waves could differ (g).
- Mountains, jets and storms as wave sources; wave size from recent observations; the served code itself.
- Published lidar work reports wind control of wave energy at 30-50 km at high latitude, in line with the result above 40 deg. Only search summaries were read, not the papers.
