# Answer to task_024

answered 2026-12-25 13:14; check it before use

# task_024: why the net keeps only part of the 10 m day cycle

## 1. Answer
- Yes, the net is short on its own training rows: it holds .72 of the ERA5 speed cycle, and its target holds .93. Most of the loss is in the mean u and v, not in the spread, and the served inputs are not the cause.
- Likely cause: 10 m is 1 of 44 heights per variable, scaled by a sea-inflated sd, so the loss hardly sees its day cycle. The inputs do hold the cycle. An existing flag can raise the weight: `low_weight = 1.2, low_top_m = 10` in the base stage, one 30-minute training.
- The missing night calm has another cause: the random 10 m departure in the target. mr.44 needs enough 10 m weight too, or it will probably miss its .60 line.

## 2. Evidence
Share = projection of the first solar-hour harmonic, per point, on the ERA5 one. 1.00 = full cycle. Ranges are 95 % point bootstraps.

### Q1. Training rows, 2018 and earlier
520 random land points, 58,715 rows, 16 members:

| | speed | u | v |
|---|---|---|---|
| training target with its departure | .93 [.92, .94] | 1.00 | not run |
| `mr33_siteT10_lw3` | .72 [.66, .79] | .78 [.71, .85] | .64 [.59, .70] |
| `mr33_siteT10_lw3_b2` | .72 [.66, .79] | .78 [.71, .85] | .67 [.61, .72] |

- **Spread (Rice) effect of the departure:** 1.00 to .93.
- **Not learned:** .93 to .72. The mean u and v are short themselves, in both seeds.
- **Serving:** `global_atmosphere.cond` against 1,500 training rows at the same point and hour: 72 bundle columns agree (rms / sd below .02, except `ztrop_clim` at .07 with slope 1.00). Zeros stood in for oni, wwv and qbo, so those were not compared. The other 14 columns were not checked.

By region (second draw, `mr33_siteT10_lw3`, 68,942 rows):

| | points | speed | u | v |
|---|---|---|---|---|
| random land | 450 | .76 [.68, .90] | .80 | .65 |
| training points nearest the judge airports | 181 | .61 [.53, .71] | .69 | .64 |
| latitude below 30 | 188 | .60 [.55, .66] | .75 | .65 |
| latitude 30-60 | 192 | .79 [.70, .89] | .81 | .58 |
| coast, under 100 km | 145 | .81 [.63, 1.56] | .78 | .55 |
| inland | 305 | .74 [.66, .83] | .81 | .74 |
| roughest quarter | 113 | .61 [.53, .69] | .75 | .63 |

Above 60 degrees the cycle is too small to measure.

**At the 71 judge airports, 2019-21:** speed .43 [.36, .53], b2 .45 [.38, .54]; u .54 / .56; v .58 / .58. Going from random land (.72-.76) to points near those airports (.61) explains about half of the extra gap. The step from .61 to .43 is **not explained**. Candidates: a training point up to 250 km away, station height, few hours per case, other years.

### Q2. Cause
Small CPU fits on the same inputs, lat/lon hidden, read at 520 points left out of the fit. MSE, not CRPS; one seed.

| fit | u | v |
|---|---|---|
| 10 m u, v and speed only, land (speed .88) | .84 | .87 |
| same, plus a second hour harmonic (speed .90) | .84 | .90 |
| all 179 outputs, equal weight | .59 | .53 |
| all 179, heights up to 1 km x2.5 | .67 | .62 |
| all 179, the four 10 m columns x10 | .73 | .71 |
| all 179, the four 10 m columns x30 | .76 | .78 |

- **Inputs, hour harmonic and hidden lat/lon are not the limit:** the first two rows reach .84-.90. My earlier suspicion of the climate table is refuted.
- **Weight and scaling are:** u and v at 10 m are 2 of 179 columns. Their sd over all rows is 4.93 / 4.12 m/s, against 2.84 / 2.64 on land.
- **Departure share (.7):** costs .07 of the speed cycle and nothing in u.
- **EMA, 8,000 steps, increments:** not tested on the real net. A longer training could also close part of the gap.
- **Cost of x10, in MSE** (roughly half of that in CRPS):

| | 1-5 km | 5-12 km | 12-18 km |
|---|---|---|---|
| u | +.2 % | +.2 % | +.6 % |
| v | +.2 % | +.15 % | +.4 % |
| T | +.4 % | +.5 % | +1.2 % |

At x30, T at 12-18 km costs +2.3 %. That is the cell to watch.

**How the flag really weighs.** `train.py:1431` adds a mean over the chosen columns only, so the boost per column in the level-CRPS term is `1 + (low_weight - 1) * 179 / columns`. The comment at line 59 ("3.0 = three times as much") is wrong. The energy and step terms do not get the boost.

| setting | columns | real boost per column |
|---|---|---|
| `low_weight 1.2, low_top_m 10` | 4 | x10 |
| `low_weight 1.65, low_top_m 10` | 4 | x30 |
| mr.39 `lw25` (2.5, 1000 m) | 36 | x8.5, not x2.5 |

Please read mr.39's `lw15 / lw25 / lw40` with this in mind.

### Q3. Blueprint
`check-blueprint`: COMPLETE.
