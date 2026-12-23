# Mathematics 4: signals, approximation, sampling, inverse problems

**Bottom line**
1. No breakthrough on a main score. Six CPU tests: the ideas for a better mean or spread from signal theory failed their preset rules.
2. New ability (s5, rule met): a **resolution table**, i.e. the thinnest layer in which the forecast still beats climatology against real balloons, by variable, zone and lead. Chosen on 2021 balloons, it held in 42 of 42 cells in 2022.
3. The same table chosen on ERA5 fails against balloons (20 of 69). Scores on ERA5 overstate thin-layer skill, 2 to 8 times in the layers listed below.
4. Served members are too smooth in thin layers: 90 % ranges for 500 m wind differences hold only 60-70 % of balloons. Giving the balloon-noise part its own correlation (s6) lifts this to 87-90 % and cuts that CRPS 4-7 %, but it **misses the preset rule**, because humidity at 12-18 km gets 1-2 % worse.

Status: written early because the usage limit was reached. Unfinished work is listed at the end. Everything is fitted on 2021 and scored on 2022; intervals are 95 %. "Measured" = in a log in `scripts_math_signals/`. No gate, no training, nothing committed.

## Findings (all measured unless marked)

### s5: resolution table against balloons. Rule met
Explained share = share of the variance around climatology that the forecast explains. A cell promises the thinnest layer with share ≥ .5 in 2021; the promise holds if the share is ≥ .40 in 2022. About 2,320-2,390 soundings.

| Table chosen on | Truth 2022 | Promises kept |
|---|---|---|
| ERA5 2021 (s4) | ERA5 | 69 of 69 |
| ERA5 2021 | balloons | 20 of 69 (**fails**) |
| balloons 2021 | balloons | **42 of 42** (41 with the lower 95 % bound ≥ .40) |

Mean miss is .18 steps of layer thickness, against .41 for a table without zones.

Balloon table, thinnest layer in km for days 1, 2, 3 ... ("none" = not even a 6 km layer, from that day on):

| | Tropics | Middle latitudes | Polar |
|---|---|---|---|
| T | 4 6 6, then none | 1 1 1 2 2 3 4, then none | 1 1 1 2 2 6 6, then none |
| u | 3 4 4 6 6, then none | 2 2 3 3 4, then none | 2 2 3 4, then none |
| v | 4 6, then none | 2 2 3 3 6, then none | 2 2 3 6, then none |
| RH | none | none | none |

Day 1 shares, balloons against ERA5: 500 m layers u middle latitudes .28 / .81, v .24 / .77, T .44 / .92, T tropics .10 / .78; 2 km u .65 / .87; 6 km u .87 / .95.

What could be wrong: balloon noise and time or place mismatch count as forecast error, so the table is strict; climatology comes from ERA5; one test year; the .5 and .4 limits are arbitrary; "none" says nothing about means thicker than 6 km.

### s6: two noises with their own correlations. Rule missed
The served spread is sqrt(net sd² + balloon noise²), and one smooth forecast-error correlation is applied to the total (`tempest/output/global_forecast.py`, `sample()`). Balloon minus ERA5 is much rougher: correlation at 500 m distance is .60-.63 for T, u, v (RH .76), against .88-.98 in the served tables. The repair splits the covariance into two parts. The spread at each single height does not change.

Zone version (Z) against served, 2022 balloons; the range is over the four lead groups:

| Outcome | CRPS change | 90 % coverage, served → repaired |
|---|---|---|
| u, 500 m differences | −6.8 % (day 1) to −4.4 % (days 7-10) | .61-.70 → .87-.89 |
| v, 500 m differences | −7.4 % to −4.6 % | .60-.70 → .88-.90 |
| u, 1 km differences | −4.6 % to −2.9 % | .69-.75 → .86-.89 |
| v, 1 km differences | −4.8 % to −2.9 % | .69-.76 → .87-.90 |
| T, 500 m differences | −2.0 % to −.9 % | .74-.79 → .92-.93 |
| RH, 500 m differences | −1.9 % to +.1 % | .77-.82 → .87-.90 |

Rule, clause by clause:
- ≤ −5 % in at least two variables and two lead groups: **met** (u and v, 500 m, days 1, 2-3 and 4-6; both R and Z).
- No layer mean worse by more than 1 %: **broken**. RH 12-18 km is +2.3, +2.2, +1.7 and +1.1 % (Z; the log does not split R by layer).
- Coverage closer to .90: met for 500 m and 1 km differences, **not** everywhere for layer means (T days 7-10 .90 → .87, RH day 1 .90 → .88).

Verdict: **FAIL as written.** T, u and v alone break no layer-mean limit, but leaving RH out was decided after seeing the result, so it needs a new test.

A dull factor per outcome gets most of the gain. On 500 m wind differences Z beats it by only .4 % (day 1) to 1.8 % (u) and 2.5 % (v) at days 7-10; on T it is .1-.9 % worse. That factor cannot produce members, the split can. Treating the balloon part as independent between heights is clearly worse for thin T and RH layers (+7 to +13 %).

The first s6 run printed wrong percentages (formatting bug). It was fixed and rerun with the same arms and rule; the log holds the rerun.

**Warning for the zone correlation table in the dynamics report:** it gains against ERA5 by making members smoother. Against balloons they are already too smooth in thin layers, so check it with balloons first (inferred; not tested here).

### Killed
| Test | Idea | Result |
|---|---|---|
| s1 | Recover detail between the 13 levels from the profile itself | Wind and T fail: best −1.5 %, rule −2 %. RH 12-18 km formally passes: −4.2 % [−5.2, −3.1] day 1 to −3.3 % [−4.0, −2.6] days 7-10, placebo −.1 to −.3 %. Probably sensor behaviour in cold air (guess); low user value |
| s2 | Wiener filter per vertical wavelength | Best −.9 %; full 36×36 ridge is worse (+.1 to +4.9 %). The net already damps small scales |
| s3 | Damping per scale, scored on layer differences | Best band −1.96 %, all-height values −.6 to −.9 %; rule −2 % |
| s4 A | Forecast given as a few numbers | 8 heights cost up to 34.7 % CRPS, 16 heights up to 19.3 %. At days 7-10, 8 heights cost only 1.2 % (T), .4 % (u), .2 % (v) |
| s4 C | Resolution of each single forecast from the net's sd | 9 of 16 cells, rule two thirds. Works for T and RH, not v |
| s5, first table | Resolution table chosen on ERA5 | 20 of 69 against balloons |

Six scripts, all scored on the same year 2022, so the best numbers are slightly flattering.

## Theorems and methods
The theory column is textbook knowledge, not checked against sources. "Tested" points to a script; the other verdicts are reasoning.

| Method | Object here | Holds? What it gives |
|---|---|---|
| Wiener filter | Error by vertical wavelength | Tested s2: ≤ .9 % |
| Wavelet shrinkage (Donoho-Johnstone) | Same, per scale | Linear version tested s3: fails. Thresholding not tested |
| Nyquist sampling | 13 levels shown at 44 heights | Applies: finer detail is absent from both forecast and ERA5 |
| Gabor limit | Height against wavelength | Applies: a thin layer has no sharp wavelength, so s4-s6 use layers |
| Backus-Gilbert resolution | Thinnest layer the data can resolve | The idea behind s4/s5: **works** |
| Optimal recovery (Micchelli-Rivlin) | Values between levels | Tested s1: fails for wind and T |
| Splines as kriging | Same | Same linear family as s1; no separate test |
| Kolmogorov n-widths | Fewest numbers for a profile | Tested s4 A: fails, except late leads |
| Compressed sensing | Few readings, sparse profile | Does not apply: readings are neighbouring heights (algebra report) |
| Matched filter / registration | Shifted features | Dead: displacement test by others |
| Hilbert phase | Wave timing error | Needs neighbouring leads; valid times are 6 days apart. See spec B |
| Tikhonov, L-curve | Ridge size in s1, s2 | Used as a tool, no gain |
| Radon / tomography | Many paths through one volume | Does not apply: one column, no crossing paths |
| Gauss quadrature | Drift or load integrals over height | Applies, but the grid is already fine; no gain expected (guess) |
| Richardson extrapolation | Runs at several resolutions | Does not apply: one model resolution |
| Aitken acceleration | Older runs for one valid time | Does not apply: they call for averaging, not extrapolation |
| Padé / AAA | Error growth with lead | Only 10 smooth points; a table does the same |
| Multigrid | Coarse and fine parts of a profile | Design idea, spec A |
| Papoulis-Gerchberg, matrix completion | Missing top levels | Applies, but filling is already covered by another report |

## Ranked ideas

1. **Resolution table as an output (changes the task).** Beside each profile, state the thinnest layer worth reading, and offer layer means at that thickness. Mechanism: small scales lose skill first. Evidence: s5. Size: a new ability, no CRPS gain. Cheapest kill test: done, passed. Next: repeat on another allowed year. Cost: one small table, no training. Risk: users may read "none" as "useless"; the 6 km limit must be stated. Closest closed idea: none found in the other reports.
2. **Two-part covariance in `sample()`.** Evidence and size: s6, thin wind layers −4 to −7 % CRPS, coverage from about .65 to .88. Kill test: done, rule missed because of RH aloft. Next, with a new rule set beforehand: T, u, v only, through the real `sample()` with its extra layers and the cross terms between variables, scored on the largest 1 km shear against balloons. Cost: a small code change, no training. May get worse: layer means, RH aloft, scores against ERA5. Closest closed idea: 0ls, which remapped the whole copula toward balloon correlations; this one leaves the forecast-error part alone.
3. **RH correction at 12-18 km** (s1): −3 to −4 % there. Low value; check the sensor explanation first.

## Sideline specs (need training; not run)
- **A. Coarse and fine heads.** One head predicts layer means, one the detail inside layers, with damping that depends on lead. Pass: ≥ 2 % CRPS on 1 km differences against balloons, no single-height score worse by .5 %. Cost: one normal training run. Risk: high chance of no gain, since s2 shows the net already damps by scale.
- **B. Neighbouring leads of the same run as inputs** (E1, open), giving wave phase and tendency. Pass: ≥ 2 % CRPS at days 3-7. Cost: new data, not on disk globally, plus one run. Risk: gain unknown; no cheap test was possible.

## Literature
Search excerpts only; no paper was read in full, one PDF was refused. Houchi et al. 2010: model winds have an effective vertical resolution of about 1.7 km against radiosondes and too little shear, which agrees in direction with s5 and s6. No source was found that gives forecast skill by layer thickness and lead; that is not proof that none exists.

## Unfinished
- s6 without RH, through the real `sample()`, with cross-variable terms and the largest 1 km shear.
- The dynamics report's zone table against balloons.
- s5 on a second year, and with balloon noise removed from the error.
- Per-layer means for the one-table version (R) of s6.
