# Real-looking waves above 34 km: drawing single members with height structure

Offline tests, 2 CPU threads, no gate. Folder `scripts_smooth_waves/`; every log has its rule at the top of the script. (m) measured, (d) derived, (g) guess.
Years: rockets 1969-88 (fit 1969-78 at half the stations, score 1979-88 at the other half, both ways), SABER 2016-21, MERRA-2 2016-21 for the smooth spread,
balloons 1991-2021 for the join, 2022-23 looked at only for cost. Wind waves are scored at 15-77 deg (4,220 soundings, 13 stations) unless said.

## Bottom line

1. **The missing spread is mostly real air, not rocket noise.** Wind noise is 1.5-1.9 m/s at 36-50 km, about 18 % of the extra variance at 40 km and under 10 % at 60 km.
2. **One wave draw passes every spread and shear-score rule, and it holds no wave number taken from rockets:** wave size, growth and length come from SABER temperature
   2016-21 and turn into wind by wave theory. At unseen stations three decades earlier its 90 % range holds .87-.93 at 40-70 km for u and v.
3. **Against today's members** the CRPS of 2 km wind change falls 5.1 % (u) and 9.5 % (v), 4 km 5.4 % and 12.8 % (d); for v part of that is a better mean, not the waves.
   **Against the five-number spread already proposed** it falls only 1.5 % and 4.6 % (2 km). That is below the 5 % bar I wrote before the run: **not a breakthrough**.
4. **The largest shear in a column is where it helps:** CRPS 52 % better than today, 24 % better than a smooth honest spread. But the rare tail is still 15-24 % too light.
5. **The join at 34-38 km is not solved.** The drop in roughness that today's members show at 36 km goes away, but no form passed the full rule, and none connects the waves.
6. **Do not use it for scoring against MERRA-2 or balance wind:** those hold no such waves, and the CRPS of 2 km differences gets 11-83 % worse there. Opt-in only.

## Issues

| # | Issue | Size | Evidence | Known? |
|---|---|---|---|---|
| 1 | Today's members too narrow | 90 % range holds u .71 .63 .55 .42, v .59 .42 .34 .30 (40-49, 50-59, 60-66, 68-70 km) (m) | s3_wind | known, now by height |
| 2 | Today's members too smooth | largest 2 km wind change, median 4.8 against 8.6 m/s per km; 76 % of rockets lie above their members' 95 % point (should be 5) (m) | s4b_extremes | new |
| 3 | An honest smooth spread does not fix it | five numbers, 6 km shape: 45 % above the 95 % point (m) | s4b_extremes | new |
| 4 | Independent noise per level is unsafe | 1.83 % of 2 km layers steeper than -9.8 K/km, SABER .07 % (m) | s4b_extremes | new |
| 5 | Roughness falls off a cliff at 36 km | second difference of wind over 2 km steps: 10-12 m/s at 32 km, 2.3 (u) and 1.5 (v) at 36 km; rockets 4.4-4.8 and 5.5-6.2 (m) | s5_join | new |
| 6 | Rockets are a smooth reference below 34 km | at 28-32 km, 25-45 deg, same quantity 4.2-5.8 (rockets 1979-88) against 7.6-9.9 m/s (balloons 2010-21) (m). Different years and stations; cause not found | s5c_repair | new, matters |
| 7 | Rocket T unusable above ~55 km | +7 to +42 K at 60-70 km (m) | s2b_shape | known in part |

Issue 6 means rocket-based wave sizes are more likely too small than too large (d).

## 1. What the rockets show

**Noise** (1,264 pairs within 60 min on 1,054 station-days, s1b_noise; ranges are 95 %):

| km | 36 | 40 | 50 | 60 | 70 |
|---|---|---|---|---|---|
| u noise, m/s | 1.5 [1.2, 1.8] | 1.6 [1.2, 1.8] | 1.9 [1.3, 2.4] | 2.3 [.9, 3.1] | 3.2 [0, 5.6] |
| share of total u error variance | .02 | .01 | .01 | .01 | .02 [-.01, .05] |
| v noise, m/s | 1.4 | 1.5 | 1.9 | 2.5 | 4.5 [2.2, 5.9] |
| share of total v error variance | .04 | .03 | .03 | .03 | .06 [.01, .10] |
| T noise, K | 3.6 | 3.7 | 3.3 | 3.9 | not usable |
| share of total T error variance | .75 [.50, 1.05] | .40 [.24, .58] | .29 [.17, .44] | .23 [.15, .32] | - |

- By wavelength (u, 36-52 km): noise is 3 % at 17 km, 7 % at 8.5, 29 % at 4.2, 49 % at 3.4, 82 % at 2.4 km. Waves longer than about 4.5 km are at least 70 % real.
- Noise does not carry between levels beyond 2 km. An error shared by both rockets of a pair cannot be seen this way, so these are lower limits.

**Shape** (s2b_shape): the residual has a short part and a long tail. u at 15-35 deg correlates .89 .77 .68 .61 .49 .30 at 2 4 6 8 12 20 km, v .73 .50 .41 .38 .33 .20;
the served noise gives .95 .80 .61 .41 .14 .00. Power is about 15-30 % of the saturated-wave law at 8.5 km and 30-70 % at 4.2 km. Winter power is 2-3 times summer poleward of 55 deg.

**Turning with height: shown.** North of 15 deg the clockwise surplus at 4.2-8.5 km wavelength is .27 [.25, .29] in winter and .49 [.47, .51] in summer (36-52 km),
.37 and .51 at 54-70 km: waves going up. About 0 in the tropics; too few southern soundings to say.

**u-T link: weak.** Quarter-phase over in-phase 1.14 [1.12, 1.16] against .98 for a shuffled control up to 62 km; 1.03 [.97, 1.10] above, not shown.

## 2. Generators

CRPS change in % against "smooth 6 km" (the G7 level-by-level spread with today's 6 km noise shape); negative is better. s3_wind, s3b_repair, s4_dev.

| Draw | Numbers | u level / 2 km / 4 km | v level / 2 km / 4 km | 90 % range at 68-70 km, u v | Verdict |
|---|---|---|---|---|---|
| Today | - | +6.5 / +4.5 / +5.2 | +24.5 / +6.8 / +12.4 | .42 .30 | FAIL |
| Five-number spread | 5 | +.3 / +.7 / +.5 | +.8 / +1.3 / +2.0 | .71 .68 | FAIL |
| Independent level noise | 2 | 0 / +3.6 / +1.1 | 0 / -2.3 / -2.0 | .84 .86 | FAIL (u, layers) |
| Autoregressive | 3 | -.0 / -.75 / -.44 | -.0 / -3.4 / -2.0 | .85 .87 | narrow FAIL (u top) |
| Random gravity waves | 2 | / -.64 / -.32 | / -3.3 / -1.9 | .81 .85 | FAIL top |
| same, free wavelength (repair) | 3 | / -.73 / -.48 | / -3.4 / -2.1 | .82 .85 | FAIL top |
| Full matrix (ceiling) | 231 | / -.30 / -.05 | / -3.1 / -1.8 | u .90 | little left to gain |
| **SABER wave map** | 3, none from rockets | -.01 / -.85 [-1.01, -.70] / -.49 | +.25 / -3.32 [-3.54, -3.08] / -2.00 | .87 .92 | **PASS** |

- **SABER wave map** (the bold idea; random draw and seed in d0_draw.log, ideas in ideas_before_tests.txt). Wave T of 2.2 / 3.2 / 4.7 / 6.9 K at 40/50/60/70 km becomes wind waves of
  3.6 / 6.2 / 10.0 / 16.1 m/s (kinetic to potential energy 5/3), 6.1 km length. Rocket noise is added only for scoring. The first fit FAILED (wavelength ran to 54 km and
  took long features already in the smooth spread); this is the one repair. The repair was made after seeing that score, so the pass is a little less clean than a first-try pass.
- **Whole column** (36-60 km, 2,636 columns, s3_wind). Energy score: autoregressive -.23 [-.59, .18], resampled columns +.39: ties; today +12.6.
  Variogram score: autoregressive -7.1 [-7.6, -6.5], gravity waves -7.3, resampled columns -7.4; today +18.9. The SABER map was not run on these two scores.
- **Log score of the column** (s4_dev): SABER map +20.9 [19.3, 22.6], autoregressive +21.6, matrix +23.6. Adding turning (one number, the only one fitted on rockets) +.64 [.57, .72]: small, kept.
- **Resampled real columns** tie the simple draws and bring rocket noise along: no reason to prefer them.
- **Tropics** (3 stations, never fitted): SABER map u 2 km -.85 %, v -3.9 %, but u 4 km +.6 % and the v range is too wide (.95-.96).

## 3. Extremes, layers, cost

Largest 2 km vector wind change per column, 36-60 km, m/s per km (s4b_extremes):

| | 50 % | 90 % | 99 % | rockets above members' 95 % point |
|---|---|---|---|---|
| Rockets | 8.6 | 13.7 | 20.1 | 5 wanted |
| Today | 4.8 | 6.8 | 9.2 | 76 % |
| Five-number spread | 6.1 | 9.2 | 12.9 | 45 % |
| SABER map with rocket noise | 8.5 | 11.7 | 15.3 | 14.7 % |
| SABER map as a user would get it | 7.7 | 10.8 | 14.1 | - |

- My rule (all three points within 10 %, 3-7 % above) FAILS for every draw. Repair tried: a random wave size per column with its spread from SABER (s4c_heartbeat).
  **FAIL, much worse:** median 6.3, 99 % point 27, CRPS +28 % [24, 33]. The fitted spread also hit the end of its search range. Dropped.
- **Layers** (2,789 SABER columns, 2020): the map gives .032 % of 2 km layers steeper than -9.8 K/km with 1 K of noise and 0 without; SABER .070 %. PASS.
- **Cost on smooth references, 2022-23, against the five-number spread** (level / 2 km, s4_dev): MERRA-2 u +1.3 / +10.9 %, v +4.4 / +17 %; balance wind u +2.1 / +30 %, v +8.8 / +83 %.

## 4. The join at 34-38 km

600 balloon tops x 30 members of `strat_v2_fit2021` sent through F1a. Ozone and the 34 km pressure are approximations. Second difference of wind (s5_join, s5c_repair):

| | u: 34 and 36 km over mean of 30 and 40 | v | u, v link 32-38 km |
|---|---|---|---|
| Rockets | .97 1.08 | .94 1.09 | .03 .06 |
| Balloons to 32 km, rockets from 38 km | 1.18 1.01 | 1.15 1.05 | - |
| Today | 1.20 **.40** | 1.34 **.29** | -.31 .01 |
| SABER map started fresh at 36 km | 1.40 .95 | 1.09 .86 | -.15 -.08 |
| Drawn given the member's own departure below 34 km | 1.17 .89 | .98 .70 | -.17 -.42 |
| Same, only the wave part carried (repair) | 1.23 1.05 | .94 .96 | -.13 -.06 |

- Size: the cliff at 36 km goes. **Strict rule (15 %, u and v, one reference) FAILS for all.** The repair passes v against rockets and u against the balloon form, not both on either.
- Phase: **FAILS.** Rockets show almost no link between 32 and 36-38 km (-.07 to .06), while the repaired form gives -.44 (u) and -.51 (v) at 32-36 km. A fresh start at 36 km is nearer.
- So the 18-34 km waves match in size only, and only roughly. The members below 34 km are 1.0-1.2 times balloon roughness at 15-70 deg (s5b_check), so the fault is in the joining.

## 5. What a user gets

- **Ascent and re-entry loads:** a typical member has a typical largest wind change (7.7 against 4.8 m/s per km today; rockets 8.6 with noise). For a design limit the
  99 % value is still too low (14-15 against 20), so it must not be sold as a worst-case tool.
- **Single-member realism:** right range at each height, stable layers, waves that turn the right way. Not a forecast of where a wave is.
- **New ability:** wind waves above 34 km from satellite temperature alone, so the size can be mapped where no rocket flew. Shown at 13 stations poleward of 15 deg, not for the globe.
- **Nothing for the mean or for scores against reanalysis.**

## 6. Proposed row (next free id; s1.175 when written)

**Opt-in wave draw above 34 km.** Five-number smooth spread plus the SABER wave map (fit 2021 or earlier) plus turning, started fresh at 36 km, off by default bit for bit.
- Smallest test: implement in the export path and repeat s3b, s4b and s5 with the served code; add the energy and variogram scores for the map. CPU, no training.
- PASS: 90 % range .87-.93 at 40-70 km for u and v at unseen stations; 2 km shear CRPS at least 4 % (u) and 8 % (v) below today's; layers past -9.8 K/km at most .1 %;
  roughness at 34 and 36 km within 20 % of the balloon-to-rocket line.
- KILL: energy score worse than the five-number spread (CI above 0), or the join still out of range after one more form.
- Risk: users score it against reanalysis and see it "worse"; v too wide in the tropics (keep it off, or halve it, below 15 deg: untested).

## 7. Killed

Independent level noise; resampled rocket columns; random wave size per column; winter term in the wave size (no gain); first SABER fit; carrying the smooth part of the 34 km departure twice.

## 8. Not checked

Why rockets are smoother than balloons at 28-32 km (data filtering, fall speed, stations and years are all open). Southern hemisphere. Waves in time or between sites.
A T draw linked to the wind draw. SABER's own height smoothing, which would make the map too small. Map values by place and season: only one global set was tested. The served code itself above 34 km (all emulation).
