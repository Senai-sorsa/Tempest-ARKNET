# One model for 0-80 km, or a chain?

Marks: (m) measured here, (d) derived, (g) guessed. Minus % = better. Brackets: 95 % day-bootstrap interval. "Chain" = 9-18 km, then 20-34, then 36-74.

## 1. Bottom line
1. **Do not build one 0-80 km model for the climatology product.** With the same 9-18 km members and the same rows, a joint model of the whole column
   scores within 0.5 % of a well-made chain in every height band, every shear and every layer thickness (m). The pass rule asked for 2 % or 5 %.
2. **The links lose little.** The whole column below, instead of only 16-18 km or 18-34 km, explains at most about 3 more points of variance (m).
   SABER and MLS agree: adding 9-17 km cuts the error variance of T at 36-74 km by only 0.2-1.8 % (m).
3. **The old reason for the split is gone, but the split is still right.** It was partly chosen because the ERA5 levels would take about 100 days to fetch.
   They are now on disk. The reason that holds today is points 1 and 2.
4. **What survives:** (a) real error columns as noise in both links (1-3 % on wind and shear near 34-48 km); (b) extra inputs from 9-15 km when the
   lower column is really known (forecast or balloon): about -5 % on 9-70 km thickness, little else; (c) filling downward from an observed 20-22 km level.
5. No breakthrough here. A better 12-18 km mean near the poles (`carry_over.md`) and honest spread above 34 km (`upper_34_80.md`) are worth more.

## 2. Why the split was chosen (plan and code)
| Reason in the plan | Still true? |
|---|---|
| s1.30: ERA5 model levels came from tape at 7-11 h per month of data | **No.** 1991-2023 is on disk |
| s1.46 / s1.47: 18-80 km scores did not move with other heads or features; one model parked | Yes, and this report gives the cause: little is left to pass on |
| s1.53: QBO + solar for 18-80 km has no headroom | Yes for solar and above 36 km. QBO matters at 18-34 km and is already an input there |
| s1.112: a model top costs 42-44 % CRPS at 19-22 km against the balloon's own top | Yes, but that is the value of the day's weather. One model does not know the weather either |
| sec. 2.9: keep the split, make the upper layers accurate (user direction) | Supported by the evidence below |

Links as served: `strat_ext` sees u, v, T at 16, 17, 18 km, place, season and QBO, with one noise matrix for the world. F1a sees all of 18-34 km (not only
the 34 km point), with 6 km smooth noise and T, u, v drawn independently. Seeing all of 18-34 matters: from 34 km alone, T at 36-48 km would drop from 42 to 30 % explained (m).

## 3. Whole-column data on disk
| Source | Heights | Rows |
|---|---|---|
| `era5_ml` levels 1-62 | **about 16 to 80 km; 0-16 km is missing** (level 62 = 109 hPa) (d) | 158 times a year x 33 years x 16,380 points = 85 M columns, 31 GB (d) |
| `era5_global` | 13 levels, 1000-50 hPa (0-20 km) | 7,483 points, one time a day, 11 GB |
| `merra2_d6` | about 7-9 to 76 km, one source, no seam | 1,188 days x 2 times x 13,104 points = 31 M columns, 20 GB (d) |
| Balloons (`strat_rows`) | 0-34 km, real air | 7.1 M rows |
| SABER / MLS / lidar | T only; SABER 15-110 km, MLS 55 pressure levels (2021 files opened) | 36 days a year each; one day is about 1,400 / 3,500 profiles before quality checks; one lidar table |

- ERA5-only 0-80 km columns at the same time and place: only 6 times a year match (checked for 2005 and 2021, m), so about 1.5 M columns (d).
- MERRA-2 below 16 km joined to `era5_ml` above: 2,376 shared times, up to 31 M columns from about 7 km up (d); the join mixes two reanalyses.
- A true ground-to-80 km table is therefore 1.5 M coarse ERA5 columns. Neighbouring columns of one day are near copies; the real sample is about 200 times.
- 1,000 columns per `era5_ml` time would give a 5.2 M row table of about 1.3 GB (d). That is enough for any upper link.

## 4. What one model could gain (measured before building)
MERRA-2 columns, 9-74 km. Fit 2005-2021 (122,400 columns), looked at on 2022-23 (14,400 columns, 72 days). Linear in 20 latitude x season classes.

**Share of all variance from place, season and hour:** T 60-89 %, u 60-81 %, v 2-27 %. The rest of this section is about what remains.

| Height | known below: near levels | all levels below | gain in points |
|---|---|---|---|
| 20-26 km T / u / v | 50.5 / 38.8 / 73.9 (from 16-18) | 51.5 / 37.8 / 74.3 (from 9-18) | +1.0 / -1.0 / +0.4 |
| 28-34 km | 9.6 / 22.8 / 40.6 | 12.3 / 23.7 / 40.9 | +2.7 / +0.9 / +0.3 |
| 36-48 km | 42.3 / 57.4 / 54.4 (from 20-34) | 42.9 / 57.5 / 54.2 (from 9-34) | +0.6 / +0.1 / -0.2 |
| 50-60 km | 17.5 / 23.2 / 16.4 | 20.6 / 23.0 / 16.1 | +3.1 / -0.2 / -0.3 |
| 62-74 km | 12.1 / 7.7 / 5.0 | 14.2 / 8.4 / 6.1 | +2.1 / +0.7 / +1.1 |

- **Slow state** (share of the remainder, DEV): QBO u 20-26 km +37 [34, 39], u 28-34 +12 [7, 16], T 20-34 +4 to +5; about 0-2 above 36 km. ENSO at most +1.8,
  mostly negative; solar negative everywhere. Same-day vortex state T 20-26 +7 [3, 11], others +3 to +7. All together overfit above 28 km (T -5 to -12).
- **From above to below:** 20-74 km explains 19 / 25 / 31 % (T / u / v) at 9-12 km, 35 / 30 / 39 % at 13-15 and 61 / 53 / 66 % at 16-18. Almost all of it sits at
  20-22 km. It is only useful if something up there is observed; a climatology draw observes nothing.
- **By place:** winter north pole u 20-26 km 87 % explained from below; tropics nearly nothing (u at most 13 %).
- **Patterns:** effective number 17 for the whole column (5.4 at 9-18, 5.8 at 20-34, 10 at 36-74). 90 % of the variance needs 24 patterns, 99 % needs 59.
- **Gaussian?** Mildly not: excess kurtosis T 0.6-1.0, u 0.7-0.9, v 1.1-1.9; error sd on the most disturbed fifth of days is 1.21-1.26 x the calmest fifth.

**Satellites instead of reanalysis as truth** (fit 2016-21, DEV 2022-23, 9-17 km added to 18-34 km inputs): SABER T 36-48 / 50-60 / 62-74 km error variance
-1.2 / -1.5 / -0.3 %; MLS -1.5 / -1.8 / -0.2 %. Thickness 36-70 km: SABER -4.9 [-6.6, -3.1], MLS -6.2 [-8.3, -4.2]. My rule wanted 5 % on both: FAIL by a hair.
That is about 2.5-3 % in error size (d). The thickness gain also holds in MERRA-2 for 2005-09 and 2015-19 (-4.5 and -5.2 %), so it is real but small.

## 5. Prototypes: chain against one model, same rows
CRPS, 50 members, 7,200 DEV columns. Rule set before running: at least 2 % in a band or 5 % on a joint measure, interval below 0, nothing worse by over 1 %.
**Mode C** = climatology: all forms get the same drawn 9-18 km members. **Mode O** = the true 9-18 km column is given (best case for a forecast).

| Form | Mode C against chain | Mode O against chain | Verdict |
|---|---|---|---|
| Joint Gaussian (every level sees all below) | all within -0.5 to +0.1 % | T -0.5 to -1.8, wind 0 to -1.0; thickness 9-70 km -8.0 [-9.5, -6.5] | C FAIL, O PASS (thickness only) |
| Joint Gaussian + ENSO, solar everywhere | T 28-34 +4.9, thickness 9-70 +16 | T +0.4 to +3.9, u above 36 up to +4.4, thickness 9-70 +9.9 | dead |
| 20 whole-column patterns (low rank) | energy score +1.2, u 20-26 +19 (had no QBO: unfair) | energy +6.0 | dead |
| Middle-out (36+ sees only 28-34) | like chain; u 36-48 -0.5 | thickness 9-70 -6.5, T 50-60 +0.9 | no gain in C |
| Whole real columns, near QBO (analogues) | u jump 34-36 -3.3 [-5.0, -1.5], u 30-40 shear -4.2 [-6.4, -2.0], T 28-34 -1.5; T 14-24 +1.7 | v 20-34 -3.5, thickness -9; u 20-26 +30 (no QBO in its mean) | FAIL as is; gave the noise idea |
| Copula re-ordering of the present pieces | 0 to +1.2 | energy +0.3 | dead |
| Balanced / hydrostatic variables | identical to the joint Gaussian by algebra, so not run | same | not a separate form |

Neural nets, mode O only (fit 2005-19, stopping point chosen on 2020-21; seed 0 / seed 1):

| Form | Energy score 20-74 km | Thickness 9-70 km | Worst |
|---|---|---|---|
| Chain + skip inputs (9-15 km too) | -0.3 / -0.4 (both below 0) | -4.8 / -5.2 (both below 0) | T 16-20 step +2.1 / +1.3 (not clear), u 24-60 shear +0.7 / +2.3 |
| One net, whole column at once | -0.1 / 0.0 | -4.3 / -3.4 | u 16-20 step +5.1 / +4.4 |
| One net with height as input | +0.7 / +0.7 | -3.4 / -5.3 | u 16-20 step +8 / +13 |
| One generative net (24 random numbers) | +0.9 / +0.8 | -5.5 / -5.3 | u 16-20 step +7 / +8, v 20-26 +3 |

**All four miss the rule.** Every single-net form is worse right at 18 km, the join it was meant to heal. The skip inputs are the least harmful change, but u 24-60 shear got clearly worse on seed 1.
The 9-70 km thickness gain is about 0.1-0.2 % of pressure at 70 km (d): invisible to most users.

**Real error columns as noise, link means unchanged** (against the served kind of noise, mode C):

| Noise | v 36-48 | u jump 34-36 | u 30-40 shear | Variogram across links |
|---|---|---|---|---|
| Full covariance per class (Gaussian) | -1.1 | -1.7 | -1.9 | -0.7 |
| Real columns, both links from the same row | -2.1 [-2.8, -1.3] | -2.0 | -1.7 | -1.1 |
| Real columns, links from different rows | -1.7 [-2.5, -1.0] | -1.7 | -2.1 | -1.0 |
| Real columns from similar states | -2.0 [-2.9, -1.2] | -3.0 [-3.9, -2.1] | -2.9 [-3.8, -1.9] | -1.2 |

Same-row and similar-state noise just PASS (v 36-48 km), nothing worse. Same row against different rows makes no real difference: **no hidden tie across 34 km is lost.**
Caution: the served v above 34 km does not come from F1a, so the v gain is for the emulated wiring only.

## 6. Recommended design: keep the chain, improve its links
- **0-18 km:** generator untouched and frozen. Nothing above feeds back, so it cannot get worse.
- **18-34 km:** `strat_ext` as now (balloons are the truth, QBO stays). Noise = real balloon error columns from the same latitude band and season (already PASS on
  tropical pressure in `carry_over.md`). For forecasts only: coarse 9-15 km T, u, v as extra inputs, starting at zero weight so the present net is the start.
- **34-76 km:** F1a mean. Noise = real residual columns of T, u, v together, picked from similar 18-34 km states, scaled to the spread fixes of `upper_34_80.md`.
- **Data mix:** residual columns for winds from MERRA-2 or `era5_ml`; for T widen with SABER, as reanalysis lacks the short waves.
- **Cost (g):** residual library half a day of CPU work, no GPU. Forecast skip inputs: one small GPU training, under 2 hours, 3 seeds.

| Rank | Plan row | Pass rule | Kill rule |
|---|---|---|---|
| 1 | Residual-column noise in F1a, on the real served chain | T/u/v 36-48 km or 30-40 km shear at least 2 % better, CI below 0; no band worse by over 1 %; balance-wind and SABER checks not worse | T, u and v all under 1 % after 2 variants (class, similar state) |
| 2 | 9-15 km skip inputs, forecast mode only | balloons 19-34 km: T or u at least 2 % better on 3 seeds, CI below 0; 16-20 km step not worse | under 1 % on balloons. Expect a tie: `carry_over.md` got u -1.8 [-3.3, -0.5], T -0.8 [-2.5, +0.3] with a real lower column |
| 3 | New ability: complete a column downward from an observed 20-30 km level | 16-18 km error at least 20 % lower than climatology on balloons | no user need for it |

Reopen the one-model question only if inputs appear that see 30-80 km directly (for example assimilated satellite data at launch time). Then a joint model has something to pass down.

## 7. Killed
One 0-80 km net or generator for climatology; low rank; copula glue; middle-out; height as input; ENSO and solar as inputs above 18 km; more memory across 34 km.

## 8. Not checked
- **The served chain was not run.** The chain here is an emulation with the same inputs; the 9-18 km members were Gaussian draws, not generator members.
- 0-9 km: MERRA-2 on disk starts at 7-9 km. That it adds nothing above 18 km is a guess. `era5_ml` was opened and counted, but not used in a fit.
- Whether training the 0-18 km generator together with upper levels would help or hurt it (needs GPU).
- Nets were small (256 wide, 2 layers), mode O only. A much larger generative model could do better; the variance numbers in section 4 limit how much.
- Low rank and mode-O analogues lacked QBO, so their u scores at 20-34 km are unfair. Forecast errors in the lower column would shrink every mode O gain.
- Winds above 34 km rest on reanalysis only. DEV was read for many forms, so small wins there are slightly optimistic.

Scripts, rules and logs: `scripts_one_model/` (`m1` variance, `m2` Gaussian, `p2` forms, `p3` nets, `p4` noise, `i1` satellites). `p3_s0.out` is a cut-off first run; use `p3_nets.out`.
