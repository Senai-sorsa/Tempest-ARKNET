# How far is forecast mode from the best possible, and what is wrong with it?

Sample: 400 places, 61 valid times in 2021 (fit), 60 in 2022 (test), leads 1-10 days. Truth is ERA5 unless a line says balloons. All fits on 2021, 95 % intervals from resampling whole valid times. Scripts and outputs: `scripts_gap/*.py`, `*.out`. Labels: **measured**, **inferred**, **guess**.

## 1. Bottom line
The net has used up its own column: neighbours and a second look at the same inputs give under 1 % for wind. Large gains need new information: 4-5 % measured with one weak extra model, 19-29 % is the ceiling for wind and T to day 7 (a formula, not a measurement).
Two table fixes need no training and hold against 2022 balloons: a rolling T shift in the tropics (-4 to -8 %, 1-12 km, days 4-10), and a refit of the balloon offset of T per zone and lead (-4 % at 1-12 km on days 1-3, polar 5-12 km -12 % on day 1).
Place offsets look large against ERA5, but against balloons only the RH part passes. Heavy tails are real and have no CRPS prize.
Most urgent code fault: hours beyond 144 h after 06/18 UTC runs probably get a wrong lead (inferred, section 4).

## 2. Ranking: what is worth attacking
Prize = CRPS change against the served net in 2022. Negative is better.

| # | Target | Where | Prize | Label | Needs |
|---|---|---|---|---|---|
| 1 | Second source of information (an ensemble, another model) | all variables above 1 km, days 2-10 | -4 to -5 % measured with one weak extra model (row 0gs); about -10 to -20 % guess for a full modern ensemble; the ceiling for wind and T is -19 to -29 % to day 7 | see label per number | new input and training |
| 2 | Tropical warm drift of T, 1-12 km | tropics, days 4-10 | balloons, shift from the last 180 days of ERA5: 1-5 km -7.5 % (d4-6) and -8.5 % (d7-10); 5-12 km -4.1 and -7.9 %. Against ERA5 -9 to -13 % | measured, both truths | no training; recent analyses |
| 3 | Balloon offset of T (`rep_bias`) is off centre for this net | T 1-12 km, all zones, both years | refit per zone, height and lead: -4 % (d1-3), -2.5 % (d4-6), -1.5 % (d7-10); polar 5-12 km -12 / -9 / -4 / -2.5 %. T 12-18 km -2 % at all leads | measured, balloons | no training; a new table. Overlaps with 2, do not add |
| 4 | Older runs for the same valid time | days 1-8, most near the ground and from day 7 | -1 to -3.5 % | measured, ERA5 only | the runs of 24 and 48 h before. Two other reports find 1-2 % and call it too small |
| 4b | Place offsets in the lowest km | all zones | against ERA5 T -6 to -8 %, RH -6 %, wind -3 to -4 % (d1). **Against balloons the same table gives RH -1.2 to -1.3 %, T -.3 to -.4 %, wind -.7 to +.1 %.** Offsets learned from balloons: RH -3 to -5 %, tropical u -2 to -3.5 % | measured, both truths | no training; a table per place |
| 5 | Copula by zone and hemisphere | layer means, wind-T ties | single-place scores up to -1 %, thin layers aloft -2 %; the spread of layer means is 10-20 % too small | measured | a table per zone |
| 6 | Joint draws at several places | days 3-10 | new ability: real errors 100-600 km apart obey thermal wind (correlation .3-.45), drawn ones 0 | measured | see sl.05 |
| 7 | Faults in the served path | see section 4 | not in any score, since the scores use clean 00/12 UTC runs | read | small code changes |

Dropped from the first ranking: the ERA5-based shift for T 12-18 km. Against balloons it gives only -.3 to -1.3 % and makes polar places 1 to 3 % worse; row 3 covers that band.

Not worth attacking alone: the shape of the tails (3.5), a constant scale of the spread (0), a constant shift for wind (0), hour of day on top of the place offset (0), a pooled refit of the copula (0).

## 3. Findings

### 3.1 The served net by lead (measured, `g1_scores.out`)
CRPS, all zones, 2022. In brackets the share of the ERA5 climate variance that the served mean explains.

| | d1 | d3 | d5 | d7 | d10 |
|---|---|---|---|---|---|
| u 0-1 km, m/s | .71 (.86) | .92 | 1.22 (.54) | 1.54 (.27) | 1.82 (-.01) |
| u 1-5 km | .79 (.95) | 1.27 (.86) | 1.85 (.69) | 2.48 (.45) | 3.05 (.18) |
| u 5-12 km | .90 (.97) | 1.72 (.90) | 2.68 (.76) | 3.68 (.55) | 4.83 (.23) |
| u 12-18 km | .82 | 1.24 | 1.72 | 2.32 | 3.29 |
| T 0-1 km, K | .58 (.90) | .72 (.85) | .93 (.74) | 1.22 (.55) | 1.63 (.19) |
| T 1-5 km | .26 (.98) | .45 (.94) | .72 (.82) | 1.06 (.60) | 1.50 (.21) |
| T 5-12 km | .23 (.98) | .43 (.93) | .70 (.79) | .98 (.58) | 1.34 (.24) |
| T 12-18 km | .30 | .43 | .59 | .79 | 1.11 |
| RH 0-1 km, % | 4.2 (.69) | 4.9 (.59) | 5.8 (.42) | 6.7 (.22) | 7.7 (-.01) |
| RH 1-5 km | 4.4 (.82) | 6.4 (.63) | 8.3 (.39) | 9.7 (.21) | 10.9 (.03) |
| RH 5-12 km | 3.7 (.79) | 5.5 (.58) | 7.0 (.38) | 8.2 (.20) | 9.3 (.02) |

- v behaves like u, but is weaker at day 10 (.09-.12 explained aloft).
- **By day 10 the mean has no skill over climate** for near-surface wind and RH in all zones and for wind aloft at polar places (u 5-12 km -.02, RH -.10 to -.18). At those cells the best action is to fall back to climate.
- Spread / error is .92-1.0 in most cells, so slightly too narrow. Exceptions: T 0-1 km on day 1, polar .77 and tropics .84; T 12-18 km .87-.93; tropical T 1-5 km .89 from day 5; polar RH 12-18 km .82-.88.
- **Dull correction** (constant shift and scale fitted on 2021): takes about 0 % of the wind error variance everywhere, 1-2 % of RH 0-1 km (polar d1 5 %), 3-4 % of T 12-18 km (polar d1 10 %), and 12 % of tropical T at 1-5 km (d5, d10) and 5-12 km (d10).

### 3.2 The tropical warm drift (measured, `g7_drift.out`; test chosen after seeing 3.1, four variants)
Mean of served minus ERA5, tropics, K, by quarter:

| | 2021 Q1 | Q2 | Q3 | Q4 | 2022 Q1 | Q2 | Q3 | Q4 |
|---|---|---|---|---|---|---|---|---|
| T 1-5 km, d5 | .16 | .08 | .02 | .24 | .36 | .32 | .25 | .27 |
| T 1-5 km, d10 | .29 | .15 | .10 | .36 | .53 | .40 | .39 | .38 |
| T 5-12 km, d10 | .17 | .14 | .02 | .31 | .57 | .36 | .39 | .51 |

| CRPS change | d1 | d3 | d5 | d7 | d10 |
|---|---|---|---|---|---|
| T 1-5 km, 2021 shift | -.7 | -5.8 | -7.6 | -8.6 | -9.1 |
| T 1-5 km, last 180 days | -2.1 | -8.5 | -11.1 | -12.1 | -11.5 |
| T 5-12 km, 2021 shift | +1.0 | +.7 | -3.0 | -5.2 | -8.6 |
| T 5-12 km, last 180 days | 0 | -1.4 | -6.3 | -9.6 | -13.4 (-15.6 to -11.5) |

- The error is a pure shift; a spread factor adds nothing. The rolling form uses only valid times that ended 11 days before the target, so it is honest in time.
- The step up comes in the last quarter of 2021. A change of the forecast model version then is the likely cause (**guess**, version dates not checked). Mid-latitude T at 5-12 km moves the same way (day 10: +.12 to +.53 K in 2022), but the gain there is below 1 %.
- Later years were not looked at (closed by the rules). If the cause is the model version, the served tool still has a drift of unknown size today.
- The rolling shift is **harmful for RH at 12-18 km** outside the tropics (+1 to +9 %). Use it for T only.
- T 12-18 km is a different, older fault: warm by .05-.7 K in all zones in both years.

### 3.3 Place offsets (measured, `g3_place.out`)
CRPS change in 2022 with offsets fitted on 2021 and shrunk; one offset per place / one per place and launch hour. The numbers include the global shift.

| | d1 | d2-3 | d4-6 | d7-10 |
|---|---|---|---|---|
| T 0-1 km | -6.1 / -7.8 | -4.5 / -5.7 | -2.4 / -2.9 | -1.4 / -1.5 |
| RH 0-1 km | -5.9 / -6.3 | -5.0 / -5.2 | -3.8 / -3.7 | -3.1 / -2.9 |
| u 0-1 km | -2.9 / -3.5 | -1.9 / -2.0 | -1.2 / -1.1 | -.9 / -.7 |
| v 0-1 km | -3.3 / -3.8 | -2.2 / -2.5 | -1.4 / -1.2 | -1.1 / -1.0 |
| T 0-1 km, raw forecast stand-in | -10.4 / -12.6 | -8.7 / -10.3 | -5.3 / -5.9 | -2.5 / -2.3 |

- All 0-1 km intervals lie below 0. So the 12-30 % seen on the climatology side shrinks to 6-8 % on the served net: the net has already taken about 40 % of it.
- The hour matters only for T on days 1-3 (another 1-2 %).
- Above 1 km nothing is left: wind at most -.9 %, RH 1-12 km at most -.7 %.
- `atmosphere.md` T4 tests the related "recent errors" form; do not add the two prizes.

### 3.4 Drawn members (measured, `g4_copula.out`)
Correlation of errors, served copula against real 2022 residuals, days 1-3 / 4-6 / 7-10:

| Pair | Served | Real, all | Real by zone |
|---|---|---|---|
| T 1-5 with T 12-18 km | -.16 / -.40 / -.49 | -.16 / -.39 / -.49 | tropics about 0; mid north -.19 / -.46 / -.59; mid south -.21 / -.50 / -.66 |
| T 1-5 with T 5-12 km | .03 / .19 / .34 | 0 / .18 / .35 | |
| T 0-1 with RH 0-1 km | -.40 / -.26 / -.18 | -.49 / -.43 / -.40 | tropics -.65 |
| v 1-5 with T 1-5 km | about 0 | +.08 to +.11 | mid north +.17 to +.23, mid south -.20 to -.32 |

- The lower-upper T see-saw is right on average, **wrong in the tropics** (drawn, but not real).
- The v-T and v-RH ties are lost because the two hemispheres have opposite signs and cancel. `math_algebra_discrete.md` T1 found the same independently.
- Layer means are too narrow: spread / error for T 1-5 minus T 12-18 km .89 / .82 / .79, mean T 1-5 km .89 / .84 / .83, mean T 12-18 km .89 / .87 / .82. Thin layers at days 7-10 are too wide (lapse rate 1.18, 500 m shear 1.13).
- A copula per zone wins less than 1 % on most of these, up to 2 % for the lapse rate at 14.5 km. A pooled refit wins nothing. Leaving the copula out costs 10-22 % on layer means, so it matters.
- **Shear and horizontal temperature difference:** over 475 pairs of places 100-600 km apart (|lat| > 30), real errors obey thermal wind with correlation .22 / .41 / .45 (1-5 km), .21 / .36 / .39 (5-9 km), .10 / .28 / .38 (12-16 km). Members drawn place by place give 0.

### 3.5 Shape, hour, season and region
`g5s_tails.out`, measured, 2022, z = error / served spread.

- **Centre and ends are fine for wind and T:** 4-6 % of cases fall in each 5 % end. **The far tail is heavy:** excess kurtosis .6-2.3; |z| > 3 in .7-1.8 % of cases (normal .27 %); |z| > 4 in 110-450 per 100,000 (normal 6). It depends little on lead; for wind at 5-12 km kurtosis falls from 1.8 (d1) to .9 (d7-10).
- **RH:** kurtosis 2-5 below 5 km, but 16-173 above, from a few huge z where the served spread is tiny. RH 12-18 km is off centre: 11 % in the low end, 2 % in the high end on day 1.
- **Prize of a fitted shape** (map learned on 2021): wind 0 to -.3 %; T 0-12 km up to -.9 %, which is shift; T 12-18 km -1.3 to -2.1 %, of which a plain shift already gives -1.2 to -2.0 %; RH 12-18 km -1.9 % on day 1, less than shift and scale (-2.4 %). So the tails matter for members and extremes, not for CRPS.
- **Hour and season:** nothing stands out (mean z differs by up to about .1, rms z by up to .07).
- **Region:** the T drift at days 7-10 covers tropical and southern land: mean z at 1-5 km S America +.47, Oceania +.44, Africa +.37, S Asia +.33; Europe +.10, N America +.08, N Asia +.03. Spread too small: Antarctic wind 0-1 km (rms z 1.14 on d1, 1.26 at d7-10), Antarctic RH 5-12 km (1.37), N America wind 5-12 km (1.15).

### 3.6 Against balloons
`g6s_balloons.out`, `g9_place_balloons.out`, measured. About 110 stations, 2,300 soundings in 2021 (fit) and 2,400 in 2022 (test), 00/12 UTC. The served net here includes `rep_bias` and `rep_sd`. CRPS change in %:

| T, against balloons | d1 | d2-3 | d4-6 | d7-10 |
|---|---|---|---|---|
| Tropics 1-5 km, rolling ERA5 shift | -2.0 | -4.9 | -7.5 (-8.8 to -6.1) | -8.5 (-10.2 to -6.5) |
| Tropics 5-12 km, rolling ERA5 shift | -.6 | -1.2 | -4.1 (-5.3 to -3.0) | -7.9 (-9.7 to -6.1) |
| All zones 1-5 km, balloon refit | -4.0 | -4.0 | -2.5 | -1.4 |
| All zones 5-12 km, balloon refit | -4.2 | -3.5 | -2.4 | -1.6 |
| Polar 5-12 km, balloon refit | -12.3 (-14.5 to -10.3) | -9.0 | -4.2 | -2.5 |
| All zones 12-18 km, balloon refit | -2.0 | -2.2 | -2.1 | -2.0 |

- **The drift is not an ERA5 artefact.** In the tropics the mean error to balloons at 1-5 km rose from +.20 / +.24 K in 2021 to +.43 / +.48 K in 2022 (d4-6 / d7-10); at 5-12 km from +.05 / +.10 to +.30 / +.47 K.
- **Averaged over all zones, served T at 1-12 km is .2-.5 K too warm against balloons in both years.** From day 2 on, leaving the balloon layer out is 1-2 % better there. The shared `rep_bias` does not fit this net at these heights; why was not traced. 2021 lies inside the years `rep_bias` was fitted on, 2022 does not.
- **Keep the layer elsewhere:** without it T 12-18 km is 21 % (d1) to 6 % (d7-10) worse, wind at 12-18 km about 7 % on day 1, RH 4-7 % on day 1.
- **Wind:** no zone shift helps (at most .5 % over all zones). Spread at 12-18 km is too small in the tropics (rms z 1.20-1.32) and too wide at polar places (.80).
- **Place offsets from ERA5 mostly do not carry over** (0-1 km, all zones, d1 to d7-10): u -.1 to -.3, v +.1 to -.7, T -.3 to -.4, RH -1.2 to -1.3 %. Exceptions: T on day 1 in the tropics -1.9 % and at polar places -1.6 %, tropical RH -2 to -4 %, polar v -.9 to -1.7 %.
- **Offsets learned from balloons**, on top of the refit: RH 0-1 km -4.4 / -3.8 / -3.1 / -2.4 %, RH 12-18 km about -16 %. The second is probably the sensor type of each station rather than the air (**inferred**), so do not count it as forecast skill. T 0-1 km: no stable offset found on days 1-3, with only about 20 soundings per station.

### 3.7 Against the best published systems
No paper read here gives CRPS tables at 850/500/250/50 hPa by lead; the numbers are in figures. What can be compared:

**Same task as ours** (one deterministic run, corrected): Bülte et al., arXiv 2403.13458, **read**, Table 1. Europe, 2022, .25 degrees, ERA5.

| CRPS | to 2 d | 2-5 d | 5 d and more |
|---|---|---|---|
| U 10 m: their raw ensemble / their corrected single run / **ours** | .54 / .51 / **.54** | .96 / 1.03 / **.75** | 1.54 / 1.68 / **1.16** |
| T 850 hPa: same order (ours at 1.5 km) | .43 / .41 / **.38** | .75 / .79 / **.70** | 1.33 / 1.48 / **1.71** |

Not like for like: our 29 European places are on land, their box includes sea (stronger wind); their base run is an AI model; the lead windows differ (ours are days 1-2, 3-5, 6-10). **So the table does not show that we beat an ensemble.** What it does show is their own difference: a corrected single run is 5-7 % worse than the raw ensemble at 2-5 days and 8-12 % worse later, and about 5 % better to 2 days.

**Error of the mean, day 1:** ArchesWeatherGen, arXiv 2412.12971, **read**, 1.5 degrees, 2020: T850 RMSE .63 K for HRES and .59 K for its best model; U850 1.19 and 1.17 m/s. Ours, latitude-weighted places: .58 K and 1.42 m/s (raw 1.50). The coarse grid lowers their wind error.

**Ensembles against each other** (all **read**; NeuralGCM first half only): GenCast 2312.15796, better than the ECMWF ensemble on 97 % of targets, 10-30 % mostly at short lead. FGN 2506.10772, 6.5 % better than GenCast on average. AIFS-CRPS 2412.15832, 5-20 % better than the ECMWF ensemble. NeuralGCM 2311.07222, better on nearly all targets.

**Inferred:** the served net is roughly 5-12 % behind the ECMWF ensemble beyond day 2 and 15-25 % behind the best AI ensembles at days 3-10. Two steps of papers with different grids and years are chained here, so treat it as an order of size.

### 3.8 The limit for any correction of one run
**Ensemble bound** (`g8_levels.out`). If the truth behaves like one more member of a perfect ensemble, the ensemble's gain over the best correction of a single run depends only on the share of climate variance explained. In %, for leads 1, 3, 5, 7, 10 days:

| | d1 | d3 | d5 | d7 | d10 |
|---|---|---|---|---|---|
| Mid-latitude u 5-12 km | 29 | 28 | 27 | 25 | 18 |
| Mid-latitude T 1-5 km | 29 | 29 | 28 | 25 | 17 |
| Tropical T 1-5 km | 28 | 26 | 25 | 22 | 12 |
| Mid-latitude RH 1-5 km | 28 | 26 | 22 | 17 | 6 |
| Polar u 5-12 km | 29 | 28 | 25 | 20 | 0 |

This is a formula under an assumption, not a measurement. It is too generous on days 1-2, where the high-resolution run is better than a random member. Measured gains from one extra model are 4-5 % at 0-5 days and 1-4 % at 8-10 days (MASTER_PLAN §7, row 0gs).

**What is still predictable from what we already hold** (`g2s_predictable.out`):
Ridge regression of z on 2021, CRPS change in 2022, %, at d1 / d3 / d5 / d7 / d8. Rule: <= -1 % with interval below 0.

| | Same inputs again | + 4 nearest places | Same + runs of 24 and 48 h before | Those two runs only, two weights |
|---|---|---|---|---|
| u 0-1 km | under 1 | under 1 | -2.0 -1.3 -1.9 -3.0 -3.3 | -2.1 -1.5 -1.7 -2.5 -2.8 |
| u 5-12 km | under 1 | under 1 | -.8 -.5 -1.3 -2.1 -2.7 | -.9 -.5 -.9 -1.2 -1.8 |
| T 0-1 km | under 1 | under 1 | -1.4 -1.2 -1.9 -3.2 -3.1 | -1.1 -1.1 -2.1 -3.1 -3.4 |
| T 1-5 km | -1 to -1.5 from d3 | same | -.9 -1.4 -1.7 -3.3 -3.2 | -.6 -.3 -.9 -1.7 -2.4 |
| T 12-18 km | -1.7 to -2.9 | same | -4.9 -4.6 -4.8 -4.3 -4.3 | -2.7 -1.6 -1.9 -2.0 -2.5 |
| RH 0-1 km | -.5 to -1.5 | same | -2.7 -2.4 -3.1 -3.3 -3.4 | -2.0 -1.6 -2.2 -2.8 -3.0 |
| RH 1-5 km | under 1 | under 1 | -1.6 -.8 -1.3 -1.2 -1.4 | -1.6 -.7 -1.0 -1.0 -1.3 |

- What "same inputs again" finds for T is the shift of 3.2 and 3.6. Neighbours add at most .4 % to it. A nearest-neighbour search (200 cases) finds no more.
- Older runs are the only information already at hand that helps. The weights pull the mean 10-26 % toward the run of 24 h before. Not testable at days 9-10, because the older run would exceed 10 days. `math_probability.md` and `math_algebra_discrete.md` measure 1-2 % with their own set-ups.

### 3.9 Room left
Ceiling = ensemble bound of 3.8 (formula, range over the zones and leads in the window). Extra model = row 0gs, measured, whole column. No training = best measured fix without training; fixes overlap, do not add them.

| Band | Ceiling d1-3 | d4-6 | d7-10 | No training, measured | Information needed for the rest |
|---|---|---|---|---|---|
| Wind 0-1 km | not computed here | | | older runs -1 to -3 % | place and surface; from day 7 an ensemble |
| u 1-12 km | 27-29 | 22-28 | 0-26 | older runs -.5 to -2.8 % | ensemble or second model (position of waves and jets) |
| T 0-1 km | 25-28 | 23-28 | 10-25 | older runs -1 to -3.4 % | place, surface, cloud; then an ensemble |
| T 1-5 km | 26-29 | 23-28 | 12-25 | refit -4 % (d1-3); tropics rolling shift -7.5 to -8.5 % (d4-10) | recent analyses for the drift; then an ensemble |
| T 5-12 km | 27-29 | 25-28 | 14-25 | refit -4 to -1.6 %; tropics rolling shift -4 to -8 % (d4-10) | same |
| T 12-18 km | not computed here | | | refit -2 %; older runs -2 to -5 % | second model |
| RH 1-5 km | 24-28 | 13-24 | 0-20 | older runs -.7 to -1.6 % | moisture observations, ensemble |

Extra model, measured (u / v / T / RH): -4.9 / -4.5 / -4.8 / -4.3 % to 2 days, -4.7 / -4.3 / -5.3 / -3.3 % at 2-5, -3.8 / -3.1 / -4.6 / -2.0 % at 5-8, -2.4 / -1.5 / -3.7 / -1.2 % at 8-10 days.
At day 10 polar wind and RH have no room at all: serve climate there.

## 4. Faults in the served code (read, not fixed)
File `tempest/output/global_forecast.py` unless named.

| Where | Fault | Weight |
|---|---|---|
| `:50-56` | The run start comes from the "last run" field, apart from the data. The 06 and 18 UTC runs reach only 144 h (ECMWF open-data page, read), so hours beyond that probably come from the 00/12 UTC run before. The lead is then 6 h too short and the spread too small (**inferred**) | high |
| `:50-56` | The start time can be announced before the data are on every server (provider's documentation, read: wait 10 minutes). The field with the availability time exists and is not used, so old data can carry a new start time | medium |
| `:59-81` | The cache is keyed by a 6 h clock slot. A run that lands after the first fetch is ignored until the next slot, up to 6 h, without a flag. The key lacks elevation and model | medium |
| manifest of `modeF_v2_full`, `modeF_global_eval.py:288-298` | The copula was fitted on the old v1 net and on its training years 2016-2020. `docs/results/GLOBAL_MODEF.md:15` says it was fitted on 2021 errors. The effect on scores is small (3.4) | record error |
| `:269-270` | One copula for all zones and seasons (3.4). `round()` sends 12 h to bin 0 and 36 h to day 2, and the copula jumps between bins | low |
| `:219-220` | `rep_sd` (balloon noise) is merged into sd and so drawn with the vertical correlation of forecast errors | low |
| `gx1_router`, about `:114` | A missing launch departure becomes 0, so variance is lost; members are paired in no order; RH is not routed | medium, only with `station=` |
| `:302` | RH is a Gaussian cut at 0 and 100 % | low |
| `:303-307` | Surface pressure has no spread; 2 m T and RH only copy the 10 m level with its balloon shift | low |
| `:3`, about `:171` | Default bundle and docstring still name v1; the API passes v2 (`tempest_arknet/api.py:991`) | trap for direct callers |
| training data | Trained on 00/12 UTC runs only and on 3- and 6-hourly steps; served on 06/18 UTC runs and interpolated hours too. Never scored | unknown |

## 5. Ideas
**A. Rolling zone shift for T at 1-12 km.** *Changes:* subtract the mean served error of the last 180 days, per zone, height and lead. *Mechanism:* the forecast model changes version, the net does not. *Evidence:* 3.2. *Size:* tropics -9 to -13 % at days 5-10. Against balloons -4 to -8 % at days 4-10. *Kill test:* <= -1 % with interval below 0: **passed** on both truths. *Cost:* a daily job that keeps served forecasts and recent analyses. *May get worse:* RH aloft and polar T above 12 km (so tropics only, 1-12 km). *Closest closed idea:* fixed `rep_bias`, which is a balloon offset for all zones and leads.

**B. Place table for the lowest km.** *Changes:* a shrunk offset per place, T also per launch hour on days 1-3. *Mechanism:* terrain and surface type the net sees only through the column. *Size and kill test:* passed against ERA5 (3.3); against balloons **only RH passed** (3.6), T and wind failed. Build it for RH first. *Cost:* small, but only for places in the table; a free coordinate needs a map or training. *May get worse:* stations far from the grid ground. *Closest:* dr.39 station offset; s2.12 is the slot for it.

**A2. Refit `rep_bias` for T per zone, height and lead.** *Changes:* one table instead of one vector. *Mechanism:* the shared offset does not fit the errors of this net. *Size:* 3.6. *Kill test:* <= -1 % with interval below 0 on 2022 balloons: **passed** for T 1-18 km. *Cost:* minutes. *May get worse:* T 0-1 km at polar places (+.5 % at d7-10, interval spans 0); wind and RH below 12 km gain little, leave them. Fit it together with A, not after it. *Closest:* the present `rep_bias`.

**E. Older runs mixed in after the net.** *Changes:* pull the mean toward the runs of 24 and 48 h before, two weights per variable, height and lead. *Mechanism:* averaging removes part of the unpredictable detail. *Size:* 3.8, -1 to -3.4 %. *Kill test:* <= -1 %: **passed** near the ground and from day 7. The other reports used a 2 % rule and failed it. Not checked against balloons. *Closest closed idea:* BR13b.

**C. Second source of information (sideline, needs training).** *Changes:* feed an ensemble mean and spread, or a second model, as difference to the main run. *Mechanism:* 3.8. *Size:* -4 to -5 % measured with a weak source (0gs). *Kill test:* the added source must beat -4 % at days 3-7. *Cost:* data and training. *Closest:* 0gs, 0gt.

**D. Copula per zone, with mirrored hemispheres.** *Changes:* one table for the tropics, one for the rest, v flipped in the south. *Size:* under 1 % on single-place scores, but it repairs the tropical see-saw and the v-T tie. *Kill test:* >= 1 % on most layer means: **not passed**; do it only as a realism repair. *Closest:* 0ls.

## 6. Killed
- Constant spread factor per zone, height and lead: 0 (g7).
- Constant shift for wind: 0 (g1).
- Two hour classes or half-year classes for the place offsets: no better than one offset (g3).
- Pooled refit of the copula on 2021: 0 (g4).
- Rolling shift for RH aloft: harmful (g7, g6s).
- ERA5-based shift for T 12-18 km: does not carry to balloons, harms polar places (g6s).
- ERA5-based place table for T and wind: under 1 % against balloons over all zones (g9).
- Fitted tail shape: no CRPS beyond the shift (g5s).
- Four nearest places as extra inputs: at most .4 % (g2s).

## 7. Open questions
- Did the drift go on after 2022? It can only be answered with data that are closed to this work.
- What do 06/18 UTC runs and the hours beyond 144 h really score? Needs archived runs.
- Why is `rep_bias` off centre for T at 1-12 km? Its fit was not traced.
- What would a real ensemble give here? Only 0gs exists.

`scripts_gap/*.log` are failed first launches; the results are in `*.out`.
