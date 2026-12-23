# Wind hard cells: CRPS of u and v at 1-12 km (iss.01, .02, .04, .06)

Written 2026-12-22. CPU checks only: no training, no gate, no GPU. Scripts and logs: `scripts_wind_hard_cells/` (w0 to w10).
The scripts need the environment variable `WHC_SCRATCH` (a cache folder outside the repo, filled by w0, w1 and w7).

## 1. Bottom line

1. For places without a station, little is left. The stack ties a tuned climatology of each station's own balloons in u 1-5, v 1-5 and v 5-12 km, and beats it in u 5-12 km (+1.9 %, CI just above 0).
2. Spread and shape cost at most about 0.2 % each. What is left is in the mean, and most station-level v errors do not repeat from one period to the next.
3. The model does over-react in v to the daily indices (AO/AAO, NAO, PNA, RMM): on DEV only about 0.3 of its v response is real. No correction afterwards repaired this without station data.
4. Best result: for **known stations**, shrink the mean toward the station climatology **plus the station's own index response**, not toward the plain climatology of dr.21. DEV: v 1-5 -1.0 %, v 5-12 -0.85 %, u 1-5 -1.0 % (CIs below 0 on a, b, c), u 5-12 -0.6 % (not significant).
5. For places without a station the only live route is a training change to the v index response; expected -0.2 to -0.3 % on v (**guess**).

## 2. How to read the numbers

- All numbers are **measured** unless marked **guess**. Percentages are changes in fair CRPS; negative = better, unless a table says otherwise. Brackets: 95 % station-block bootstrap.
- DEV = 2022-23, 1056 cases, 44 stations, full stack `lr4nf4k_msw3{a,b,c}_lqm70s50_sshigh_uv`. DEV was read, never fitted. 2024 rows were masked before use.
- b5 = 2019-21, 1538 cases, 44 stations, benches `b5_lr4nf4k_msw3{a,b,c}` (no later post steps). **b5 lies inside the nets' training years**, so it flatters the nets.
- **Draws a, b, c share one ensemble mean** (`meanswap`) and differ only in member deviations. For a change of the mean, agreement over a, b, c is not three independent confirmations.
- DEV has been looked at many times in this project, and I tried many variants. CIs are not corrected for that.

## 3. Findings

### 3.1 How much is left (question 1; w1b.log, w3b.log, w10.log)

Station climatology against the stack on DEV, same cases, finite-ensemble credit taken out. **Above 0 = stack better.**

| Climatology | u 1-5 | u 5-12 | v 1-5 | v 5-12 |
|---|---|---|---|---|
| tuned window, <= 2020, stack mean (w1b) | +0.17 [-1.50, +1.92] | +1.83 [+0.01, +3.84] | -0.41 [-1.48, +0.60] | -0.01 [-1.10, +1.23] |
| 30-day window, draw a (w10) | +0.27 [-1.33, +2.09] | +1.91 [+0.02, +4.02] | -0.18 [-1.15, +0.70] | -0.14 [-1.26, +1.00] |
| same, b | +0.16 [-1.35, +1.97] | +1.91 [+0.01, +3.99] | -0.25 [-1.19, +0.65] | -0.11 [-1.16, +0.96] |
| same, c | +0.36 [-1.30, +2.28] | +1.96 [+0.07, +4.04] | -0.13 [-1.07, +0.72] | +0.00 [-1.13, +1.18] |
| plus own index response, a | -0.87 [-2.21, +0.44] | +0.65 [-0.98, +2.53] | -0.57 [-1.62, +0.39] | -0.47 [-1.45, +0.60] |
| same, b | -0.98 [-2.33, +0.37] | +0.65 [-1.01, +2.54] | -0.64 [-1.67, +0.34] | -0.44 [-1.36, +0.59] |
| same, c | -0.78 [-2.22, +0.65] | +0.70 [-0.97, +2.60] | -0.52 [-1.52, +0.42] | -0.32 [-1.34, +0.77] |

- Eleven window choices stay within about 0.6 % of each other, so tuning does not change the picture.
- Finite ensemble: 100 members cost 0.9-1.0 % in raw CRPS; fair CRPS removes it. The shared mean gives the stack a credit of 0.11 / 0.11 / 0.07 / 0.09 % (already taken out above).
- Slow signals (longer than about a month): share of variance u 1.4 % [0.9, 2.0] and 1.9 % [1.3, 2.6], v 0.2 % [0.0, 0.5] and 0.4 % [0.1, 0.7]. Knowing them **perfectly** would give at most -0.69 / -0.94 / -0.12 / -0.21 %. Largest in the tropics for u (-1.31 / -2.33 %).
- The model also gets daily indices, which end 2 days before the sounding. Fitted per station they are worth -1.18 / -1.21 / -0.37 / -0.31 % on DEV (3.5). So the slow bound is not a strict bound for this model.
- Day-to-day wind forgets fast: autocorrelation 0.40-0.56 after 1 day, 0.05-0.12 after 5, 0.01-0.04 after 10.

**Is it a real floor?** No, a reference: a better mean at a station with little history can beat it. My reading of the evidence: v has 0.3-0.7 % left and u 0.5-1 %, most of it only with station data.

### 3.2 Where the error sits (question 2; w2c.log, w5b.log)

Model against each station's own climatology, % of CRPS. **Above 0 = model worse.** "Fixed" = constant station offset, "conditional" = the part of the mean that changes with season and indices. The parts are approximate.

| DEV | total | conditional | fixed | spread | shape |
|---|---|---|---|---|---|
| u 1-5 | +0.05 [-1.72, +1.72] | model gains 0.83 | +0.52 | +0.21 | +0.04 |
| u 5-12 | -1.62 [-3.73, +0.29] | model gains 1.48 | -0.16 | -0.03 | -0.18 |
| v 1-5 | +0.71 [-0.18, +1.65] | model loses 0.42 | +0.15 | -0.01 | +0.01 |
| v 5-12 | +0.48 [-0.69, +1.52] | model loses 0.34 | +0.08 | +0.10 | -0.21 |

b5 totals: -0.58 / -1.38 [-2.60, -0.26] / +0.63 [-0.13, +1.47] / -0.36 (years and window differ from w10, so the b5 rows of the two scripts differ).

- **Groups that lose on DEV.** v 1-5: mid-latitude south +2.23 [+1.08, +3.60], polar north +2.28 [+0.21, +4.13], fewer than 15 stations within 1000 km +1.18 [+0.22, +2.06], 00 UTC +1.50 [+0.16, +2.83]. u 1-5: mid-latitude south +1.91 [+0.33, +3.46].
- **Groups that win.** u 5-12 mid-latitude north -4.39 [-8.64, -0.72]; tropical u about -4 to -5 % (not significant).
- On b5 polar south loses v (+3.56 [+1.60, +5.21] and +4.04 [+1.45, +6.20]). DEV does not repeat this, and polar north does not lose on b5. No clear season effect.
- **Do station losses repeat?** Correlation of station deficits between b5 and DEV: +0.48 / +0.02 / -0.14 / +0.16; between 2022 and 2023: +0.37 / +0.34 / +0.04 / 0.00. For v a list of "bad stations" is mostly noise. A few repeat: 85586 (u 1-5: +9.5 then +7.0 %), 51644 (v 1-5: +5.2 then +5.0 %), 94610 (v 1-5: +3.1 then +7.2 %).

### 3.3 Unused signals (question 3; w3c.log)

Fit <= 2018, judged on 7,558 soundings of 2019-21 at 43 stations, on top of station climatology. These index windows end on the sounding day, so they are **optimistic**; 3.5 has the valid numbers for the daily indices.

| Signal (station fits) | u 1-5 | u 5-12 | v 1-5 | v 5-12 |
|---|---|---|---|---|
| trend | 0 | -0.02 | 0 | 0 |
| ONI | -0.29 [-0.49, -0.13] | -0.32 [-0.60, -0.11] | -0.04 | -0.03 |
| ONI lags 0, 3, 6 months | -0.17 | -0.19 | -0.01 | -0.03 |
| AO + AAO | -0.96 [-1.78, -0.38] | -0.62 [-1.10, -0.23] | -0.25 [-0.44, -0.08] | -0.18 [-0.35, -0.03] |
| NAO + PNA | -0.47 | -0.35 | -0.51 [-0.93, -0.12] | -0.59 [-1.08, -0.21] |
| RMM | -0.31 [-0.80, +0.02] | -0.23 [-0.46, -0.01] | -0.05 | -0.06 |
| all inputs the model has | -1.77 [-2.69, -0.99] | -1.47 [-1.94, -1.01] | -0.64 [-0.95, -0.35] | -0.71 [-1.25, -0.26] |
| jet position, month before | about 0 | about 0 | about 0 | about 0 |
| own wind anomaly, month before | -0.13 | -0.13 | 0 | 0 |

- WWV, QBO, RMM lags and indices 30 days earlier give about 0 (at most 0.04 %).
- Hour of day is worth at most about 0.3 % and is already an input.
- Zone-wide fits: u -0.78 [-1.29, -0.31] and -0.39 [-0.74, -0.06]; **v nothing (-0.03, +0.02)**. The v response depends on longitude, so a net without lat / lon can only guess it from terrain-like inputs.
- **No unused signal was found.** The gap is in how the present daily indices are used.

### 3.4 Random departure and the tropics (question 4; w4.log)

756,812 pairs at 944 points, <= 2021. The lead from `verify_bugs.md` **does not hold at 1-12 km**.

- Correlation of ERA5 anomaly and departure is about 0 in every zone (tropics u +0.02 / +0.01, v 0.00 / 0.00; other zones -0.07 to +0.05; the largest single level is -0.14, polar south u at 1 km).
- Spread ratio 0.98-1.05. CRPS cost at most 0.06 % at any level and zone, 0.006 % over all zones.
- So dr.14 can gain about 0.01-0.02 % here. This says nothing about 18 km, where the anticorrelation was found.

### 3.5 The model's own index response (w7, w8, w9, w10)

Seed 100 only: same noise with real indices and with their 1995-2018 average. Setup check: my CPU ensemble means differ from the saved benches as two independent 100-member draws should (rms 0.995 and 1.031 of the expected gap on DEV, 1.015 and 1.032 on b5).

Share of the response that is real (1 = right size):

| | u 1-5 | u 5-12 | v 1-5 | v 5-12 |
|---|---|---|---|---|
| b5 (training years) | .74 [.54, .93] | .70 [.49, .95] | 1.21 [.77, 1.65] | 1.30 [.91, 1.72] |
| DEV | .87 [.46, 1.33] | .90 [.50, 1.30] | **.31 [-.15, .83]** | **.31 [-.13, .91]** |

- In v the response looks right in the training years and is mostly wrong outside them, which fits **memorising**. It is also 2.6-4.7 times larger than a map fitted from neighbouring balloons.
- Weak point: the DEV harm is all in 2022 (half the v response removed: -0.59 [-1.22, -0.09] and -0.61 [-1.32, -0.04]; 2023 about 0). Two years are few independent index states.

Index maps from balloons, with the model's exact index columns, on top of station climatology (DEV, fit <= 2020):

| Map from | u 1-5 | u 5-12 | v 1-5 | v 5-12 |
|---|---|---|---|---|
| own station | -1.18 [-2.17, -0.25] | -1.21 [-1.94, -0.49] | -0.37 [-0.77, -0.01] | -0.31 [-0.68, +0.08] |
| neighbours, 500 km scale, own place left out | -0.88 [-1.45, -0.34] | -0.96 [-1.49, -0.46] | -0.27 [-0.46, -0.08] | -0.05 [-0.17, +0.06] |
| whole zone | -0.64 [-1.01, -0.27] | -0.31 [-0.72, +0.06] | 0.00 | +0.03 |

Corrections applied to the stack, DEV, draws a / b / c:

| Change | u 1-5 | u 5-12 | v 1-5 | v 5-12 |
|---|---|---|---|---|
| neighbour map in place of the net's response (**primary, fixed beforehand**) | +0.44 [-0.47, +1.35] / +0.46 [-0.44, +1.37] / +0.43 [-0.48, +1.34] | +0.52 [-0.25, +1.32] / +0.52 [-0.23, +1.31] / +0.54 [-0.21, +1.33] | -0.36 [-0.83, +0.15] / -0.35 [-0.80, +0.13] / -0.34 [-0.81, +0.14] | -0.24 [-0.90, +0.40] / -0.27 [-0.93, +0.38] / -0.23 [-0.87, +0.41] |
| same, half way | +0.04 [-0.43, +0.49] / +0.05 [-0.40, +0.51] / +0.03 [-0.43, +0.49] | +0.05 [-0.33, +0.45] / +0.05 [-0.31, +0.44] / +0.06 [-0.31, +0.45] | -0.28 [-0.52, -0.03] / -0.27 [-0.51, -0.03] / -0.27 [-0.51, -0.03] | -0.24 [-0.61, +0.09] / -0.25 [-0.63, +0.08] / -0.23 [-0.60, +0.10] |
| own-station map, half way | -0.06 [-0.47, +0.36] / -0.06 [-0.47, +0.36] / -0.06 [-0.47, +0.35] | -0.11 [-0.49, +0.25] / -0.12 [-0.49, +0.25] / -0.11 [-0.48, +0.25] | -0.34 [-0.63, -0.08] / -0.34 [-0.62, -0.08] / -0.34 [-0.62, -0.09] | -0.34 [-0.64, -0.05] / -0.35 [-0.65, -0.06] / -0.35 [-0.65, -0.06] |
| half the net's response removed | +0.27 [-0.41, +1.04] / +0.28 [-0.39, +1.06] / +0.27 [-0.40, +1.04] | +0.41 [-0.36, +1.38] / +0.40 [-0.37, +1.39] / +0.41 [-0.35, +1.39] | -0.28 [-0.62, +0.05] / -0.27 [-0.58, +0.04] / -0.26 [-0.59, +0.05] | -0.31 [-0.73, +0.06] / -0.32 [-0.77, +0.05] / -0.31 [-0.74, +0.07] |

- **The primary failed.** The half-way versions were chosen after seeing DEV, and on b5 they make v 5-12 worse (neighbour map +0.28 / +0.29 / +0.29, CIs above 0). I do not propose them.
- Damping factors fitted on b5 give nothing on DEV (u about 0; v 1-5 slow part -0.12 [-0.31, +0.06]; for v daily b5 asks for no damping). b5 cannot tune this, because the nets have seen those years.

### 3.6 Known stations: shrink the mean (w5b.log, w10.log)

Factor fitted on b5 (climatology and index maps <= 2018), read on DEV (<= 2020), draws a / b / c. Levels with fewer than 30 soundings in the window are left alone.

| Cell | Plain climatology (dr.21 type) | Climatology + own index response | Second against first |
|---|---|---|---|
| u 1-5 | a=.4: -0.65 [-1.26, +0.05] / -0.64 [-1.27, +0.06] / -0.62 [-1.25, +0.09] | a=.5: **-1.03 [-1.70, -0.37] / -1.03 [-1.70, -0.36] / -1.00 [-1.68, -0.33]** | -0.39 [-0.80, +0.01] / -0.39 [-0.78, -0.01] / -0.38 [-0.80, +0.01] |
| u 5-12 | a=.3: -0.31 [-0.86, +0.29] / -0.33 [-0.89, +0.29] / -0.31 [-0.86, +0.31] | a=.5: -0.61 [-1.44, +0.33] / -0.65 [-1.49, +0.31] / -0.61 [-1.45, +0.32] | -0.30 [-0.69, +0.13] / -0.32 [-0.71, +0.13] / -0.30 [-0.69, +0.14] |
| v 1-5 | a=.6: -0.77 [-1.32, -0.28] / -0.77 [-1.30, -0.29] / -0.74 [-1.27, -0.25] | a=.9: **-1.00 [-1.89, -0.11] / -1.00 [-1.86, -0.13] / -0.99 [-1.87, -0.11]** | -0.23 [-0.67, +0.20] / -0.23 [-0.67, +0.20] / -0.25 [-0.69, +0.19] |
| v 5-12 | a=.3: -0.50 [-0.84, -0.17] / -0.52 [-0.86, -0.18] / -0.50 [-0.85, -0.17] | a=.6: **-0.83 [-1.36, -0.25] / -0.86 [-1.40, -0.28] / -0.85 [-1.39, -0.28]** | -0.33 [-0.59, -0.03] / -0.35 [-0.61, -0.05] / -0.35 [-0.62, -0.06] |

- This confirms dr.21 with separate code. Adding the index response helps in all four cells, clearly only in v 5-12.
- `open_checks.md` puts the noise credit of plain shrinking at 0.05-0.09 points. I did not recompute it for the larger factors here, so take at least that much off.
- **Warning for dr.21:** without the per-level minimum, station 51644 got worse (CRPS 3.13 to 3.56 m/s at levels with a median of 3 soundings). dr.21's "at least 10 launches" is too loose per level; use 30.
- The factors are large (.9 for v 1-5) although b5 flatters the nets. For v at a known station, the station's own history is simply better than the net's mean.

## 4. Proposals, ranked

### A. dr.21 upgraded: shrink toward an index-aware station climatology (known stations only)
- **Mechanism:** the net's v mean carries a wrong index response; the station's own balloons hold the right one.
- **Code:** the station-bank shrink in `tempest/output/stack_atmosphere.py` and `data/kit/rebuild/rv1_vshrink.py`; target = bank mean + (index columns x season) times a ridge map per station, <= 2020. Working version: `w10_draws.py`. Per level at least 30 soundings.
- **Pass rule, set now:** factors frozen from b5. (1) Against today's stack: v 1-5 and v 5-12 better with CI below 0 on a, b, c **and on at least one other seed triple with its own mean**; no gate cell FAIL. (2) To replace plain dr.21: better than it in v 5-12 with CI below 0 on the same draws, and no 1-12 km cell worse. If only (1) with the plain target holds, keep plain dr.21.
- **Expected:** v -0.8 to -1.0 %, u -0.6 to -1.0 % on known stations; nothing elsewhere. Report scores with and without it.
- **Refuted if** the second seed triple shows less than half the v gain. Most at risk: v 0-1 km (`open_checks.md` saw +0.5 %, not significant) and vertical-difference cells.
- **Cost:** CPU only, before Grace. Closest earlier item: dr.21 / 0i2.

### B. Local index response as model inputs
- **Mechanism:** the v response depends on longitude, which the net does not see. Give it extra columns: sum of index x regression coefficient for u and v at that place, from ERA5 <= 2020. The net then needs one shared slope and has less reason to memorise.
- **Code:** build in `scripts/global/add_index_features.py:15-30`; feed into `slope_in` in `tempest/generator/model.py:275-284`; add with `init_widen` (`tempest/generator/train.py:692-698`).
- **Pass rule, set now:** two fine-tune seeds against controls of equal length; v 1-5 or v 5-12 better with CI below 0 on both, no gate cell FAIL, and the real share of the v response on DEV at least 0.6 (today 0.31).
- **Expected:** v -0.2 to -0.3 %, u about 0 (**guess**, from the neighbour map).
- **Refuted if** the share stays near 0.3. Evidence is weak: the same idea as a post step failed its primary test.
- **Needs a ruling first:** a map looked up by place is position information in another form. Spherical harmonics (`features_derived.md` 3.1) are parked on the same question.

### C. Stop the memorising: hide or perturb the daily indices in training
- **Mechanism:** each date has one index state, so the net can learn weather by date. For a random share of batches, replace the daily indices with those of another year on the same calendar day.
- **Code:** batch assembly in `tempest/generator/train.py` (near 1383-1387, where the departure is drawn); one new key, off by default.
- **Pass rule, set now:** train on <= 2018 and pick the share on 2019-21, which such a net has not seen. Then two seeds on DEV: v share at least 0.6, v 1-5 or v 5-12 better with CI below 0 on both, u 1-12 not worse than 0.2 %, no gate cell FAIL.
- **Expected:** v -0.1 to -0.3 % (**guess**). Upper reference: the best damping read off DEV gave -0.29 / -0.34 %.
- **Refuted if** u loses as much as v gains; removing the whole response costs u 1.4-1.9 %.
- **Closest closed idea:** `cond-jitter` (small noise on all inputs, failed). This differs: only daily indices, whole-year swaps, aimed at a measured fault. Needs no lat / lon ruling, so it can go before B.

### D. dr.10 for u only
- Leave parked unless fresh seeds are trained anyway. Rule: u 1-5 and u 5-12 at least -0.3 % with CI below 0 on two new seed triples, no FAIL. I add no evidence of my own.

## 5. Closed by these tests (1-12 km wind only)

- dr.14 as a fix for 1-12 km wind: at most 0.02 %.
- New slow inputs or lags: trend, WWV, QBO, ONI lags, RMM lags, jet of the month before, station anomaly of the month before.
- Spread or shape corrections: at most about 0.2 %.
- Damping the index response afterwards with factors from b5.
- Swapping in a neighbour or zone index map afterwards.
- Station-by-station v repair lists: the deficits do not repeat.

## 6. Not checked

- Index response of seeds 200 and 300; 3.5 rests on seed 100 while the scored mean is that of three seeds.
- Any other seed triple. All mean corrections rest on **one** ensemble mean.
- The gate itself: tails, vertical differences, variogram, 0-1 km and 12-18 km for proposal A.
- Proposal A together with dr.01, .02, .11 and .26, and its exact noise credit.
- A net that has not seen 2019-21. Memorising is the best explanation, not proven.
- Index maps from gridded ERA5; terrain and coast as separate signals (they are inside the station climatology).
- Places without any station: all scores here are at stations.
- No correction for the number of tests. No literature was used, so none is cited.
