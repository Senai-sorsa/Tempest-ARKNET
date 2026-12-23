# T at 5-12 km (iss.05) and the too-unstable layers at 500-1000 m

CPU only, no training, no gate. Fits use data up to 2021; DEV 2022-23 is looked at only (2024 rows masked). Scripts and logs: `scripts_temp_hard_cells/`.
"Measured" = from my logs; "guessed" = marked so. CRPS is the fair (ensemble-size corrected) one; brackets are 95 % paired station bootstrap (44 stations).

## Bottom line
1. **T 5-12 km: little is left for corrections.** Mean, spread, shape, tropopause, trend and slow-index corrections, fitted up to 2021 and judged later, each gain 0.16 % or less with a CI that reaches zero, or make it worse.
2. The recipe beats a tuned station climatology with trend by 4.6 % on DEV: 9.0 % in the tropics, 0.4 % (CI spans 0) at 30-60 deg.
3. **500-1000 m: the random T departure explains the instability.** Real balloons: 0.5 / 0.3 % of layers above 10.5 K/km. Balloons plus the recipe's departure: 9.0 / 7.2 %. Members: 9.2 / 6.4 %.
4. Do not remove that departure: it also supplies needed spread. Smallest fixes: a cap on the members (no training), or `depart_stab_n2` with `depart_stab_zmin = 500` (config only).

## Findings

### Q1. How much is left (measured, `q1_clim.log`)
| Reference, T 5-12 km | Recipe against it |
|---|---|
| DEV, station climatology +-15 d, soundings to 2020 | -4.7 % |
| DEV, same plus linear trend | a -4.57 [-7.20, -2.08], b -4.32, c -4.43 % |
| 2019-21, climatology plus trend to 2018; model never saw these years (`t59p_b5f`) | -3.40 [-5.33, -1.60] % |

- The window is flat: +-7 d is +0.40 %, +-20 d -0.04 %, +-30 d +0.09 % against +-15 d. Trend helps the climatology out of time by 0.90 % [0.24, 1.67] on 2019-21.
- DEV by zone against climatology plus trend: tropics -9.0, 30-60 deg -0.4 [-4.0, +2.9], polar -5.4 %. The recipe loses at 13 of 44 stations.
- So climatology is **a reference, not a floor**: the model is already below it. The published gap (about 6.7 %) is partly ensemble size and an untuned reference.
- The true floor for a model without the day's weather is not measured here. No correction I tried got below the recipe out of time.

### Q2. Split of the error (measured, `q2_split.log`, DEV)
| Zone | share of CRPS | rmse K | spread / error | mean bias K |
|---|---|---|---|---|
| below 30 deg | 24 % | 2.38 | 1.05 | -0.03 |
| 30-60 | 36 % | 3.99 | 1.00 | +0.18 |
| above 60 | 40 % | 4.35 | 0.97 | +0.24 |

- **Mean:** a fixed station-by-season bias is about 1 % of the squared error (1.8 % on 2019-21). Removing it with the other cases of the same station makes CRPS worse (+0.4, +0.5 %, CI spans 0).
- **Spread:** correct by zone. The case-dependent spread is real skill: one spread per zone costs +1.27 % [+0.79, +1.87].
- **Shape:** corrections fitted on 2019-21, judged on DEV:

| Groups | mean only | mean + scale | all quantiles |
|---|---|---|---|
| zone | -0.07 | -0.10 | -0.14 [-0.33, +0.05] |
| zone x level | -0.07 | -0.08 | -0.12 [-0.32, +0.07] |
| zone x height above the climatological tropopause | -0.10 | -0.14 | -0.16 [-0.33, +0.01] |

- **Tropopause:** the blur is visible. Truth has skewness +0.3 to +0.6 just below it and -0.35 at 1.5-3 km above it; members have +0.2 to +0.35 and about +0.1. But tropopause-relative groups gain only 0.02-0.04 points over plain ones (8-12 km: -0.25 [-0.50, 0.00] %). It is mostly a realism matter.
- Limit: the tropopause position was the station's monthly median; a correction using each member's own tropopause was not tested.

### Q3. Warming trend (measured, `q3_year.log`)
| Member minus balloon, K, 5-12 km | 2019 | 2020 | 2021 | 2022 | 2023 |
|---|---|---|---|---|---|
| recipe (in-sample to 2021) | -0.05 | +0.13 | +0.28 | +0.49 | -0.24 |
| fitted to 2018 only (`t59p_b5f`) | -0.04 | +0.19 | +0.39 | | |

- The bias swings by 0.7 K from 2022 to 2023, so it is mostly year-to-year weather, not drift. The observed 1991-2018 trend is +0.23 K/decade, with 0.24 K scatter per year.
- **The model does receive the year**, plus ONI, warm water volume, QBO and others, as straight-line effects with a slope set by place and season (`tempest/generator/model.py`, `linear_features`).
- The model fitted to 2018 is too **warm** in 2020-21, so more trend would hurt: +0.15 K on every member is +0.30 % [+0.09, +0.50].
- Its 2019 bias applied to 2020-21 is worse: +0.09 % (one value), +0.39 % (by zone). Recipe bias 2019-21 applied to DEV: 0.00 [-0.23, +0.27].
- Even the unreachable in-sample removal of DEV's own bias by year, zone and level is worth only 0.87 %.

### Q4. Conditioning on the member's wind or on slow indices (`q3_year.log`)
- **Own wind: cannot move this cell.** Re-pairing T with u, v, or re-ordering members, leaves every single-height distribution as it was (measured difference exactly 0). It can only change joint measures.
- **Slow indices** (ONI, QBO 30/50, warm water volume, with or without year; ridge by zone and half-year) on the recipe's residual: -0.00 to +1.8 % leave-one-year-out, +1.0 to +10.6 % from 2019-21 to DEV. Three years are too few to fit this, so it shows that no simple correction works, not that indices hold no signal. The model already has them.

### Q5. Unstable layers at 500-1000 m (measured, `q5_unstable.log`, `q6_fix_2.log`, `q7_tropics.log`)
Share of layers steeper than 10.5 K/km (300-500 / 500-750 / 750-1000 m):

| Profiles | share |
|---|---|
| Balloons, 44 stations, 2005-21 | .030 / .005 / .003 |
| + a constant offset per profile | .030 / .005 / .003 |
| + raw bank departure, prob 0.7 | .138 / .090 / .072 |
| + recipe departure | .138 / .090 / .072 |
| + recipe departure with `depart_var_zmin` T = 3000 | .030 / .005 / .003 |
| Members, 2019-21, recipe seed 100 | .120 / .092 / .064 |
| Members, 2019-21, `t59p_b5f` | .113 / .085 / .059 |
| Members, DEV, ERA5 base | .132 / .097 / .067 |

- **Cause:** the table's T is already balloon up to about 1 km, and a second balloon's error profile is added on top. The vertical shape of that departure does the damage, not its size (a constant offset does nothing). The members copy the target.
- The base has the same share because it trains with the same bank and probability. A fine-tune change must therefore also undo what the base learned.
- **Removing the departure is the wrong fix.** Its sd at 10-1000 m is 1.1-2.1 K. Without it, the estimated spread / error falls from 0.95-1.08 to 0.85-0.94, and imitated T 0-1 km CRPS is +0.99 % [+0.42, +1.63] worse. This assumes variances add and the model copies the target.
- **Correction to `verify_bugs.md` fix D** (`depart_scale_low`, tropics 0.4): T is over-spread only below 23.5 deg (ratio 1.28-1.38 at 100-1000 m). At 23.5-30 deg it is 0.96-1.03, yet the code's tropical zone reaches 30 deg. Shrinking the members' T spread by 10 % at 10-1000 m gains 0.78 % [0.18, 1.50] below 23.5 deg (7 stations, 2019-21) and loses 0.21 % [-0.14, +0.52] at 23.5-30. My imitation gives +0.13 % [-0.12, +0.43] for T 0-1 km overall, and it lowers the unstable share only by about a fifth in the pooled target.
- **What dr.11 solves:** unstable layers above 1 km only (its limit is 9.8 K/km). It does nothing at 500-1000 m.
- **Why 1500 m matters:** with `depart_stab_n2` on at the default `depart_stab_zmin`, the target at 500-750 m stays at .083 (from .091). With 500 m and 2e-5 it becomes .006, with target sd unchanged within 1 % and a mean shift of -0.18 K at 10 m (0.04 K or less at the other heights checked).

## Ideas, ranked
**1. Cap the members' lapse rate at 10.5 K/km from 300 to 1250 m (post step, no training).**
- Change: isotonic fit of T + 0.0105 z over those levels, layer mean kept; `cap()` in `q6_fix.py`. Run it with dr.11 as the last T step, in the bench script and `tempest/output/v3_post.py`.
- Evidence (measured, recipe a and b on DEV): share above 10.5 K/km .102 / .074 -> 0 (balloons .006 / .004). T CRPS 0-1 km -0.01 [-0.03, +0.01] and 0.00. CRPS of the 500-1000 m T difference -0.31 [-0.54, -0.11] and -0.33 [-0.57, -0.14] %.
- Pass rule: share at 500-1000 m not above balloon + 0.2 points; every gate cell within 0.1 %; 500-1000 m difference CRPS better with CI below 0 on a, b and c. Refuted if any fails.
- Cost: minutes. Most at risk: the 1000-2000 m T difference (+0.13 %) and 300-500 m, whose share rises from .135 to .145. It treats the symptom: layers between 9.8 and 10.5 K/km become more common (.142 -> .162; balloons .043).
- Before Grace. Closest earlier work: dr.11, which stops at 1 km.

**2. Make the departed target stable from 500 m (config only).**
- Change: `depart_stab_n2 = 2e-5`, `depart_stab_zmin = 500.0` in a copy of `gxs_lr4nf4k_s100.toml` (code: `tempest/generator/train.py`, `stab_adjust`, called right after the departure is added).
- Mechanism: keeps the departure's spread and removes only its unstable shape. New against s1.44 / s1.78 (FAIL on the mini setup, TIE on the recipe): both used 1500 m, so they act fully only above 1500 m and fade to nothing at 500 m.
- Expected (guessed): share at 500-1000 m falls by half or more; T 0-1 km CRPS within 0.3 %; T 5-12 km unchanged.
- Pass rule, two seeds: share at 500-750 m at most .045; no gate cell FAIL; T CRPS at 10-100 m not worse than 0.5 %. Refuted if the share stays above .07: then the base holds it and only a new base would help.
- Cost: one fine-tune per seed. Most at risk: T at 10-50 m, where real layers are often steep, and T 1-5 km (+1.2 % in s1.44 on the mini setup).
- Join it to another planned arm only after a run of its own. If idea 1 passes, this is for later.

**3. If `depart_scale_low` (verify_bugs fix D) is run, stop it at 23.5 deg, not 30.**
- Change: `depart_scale_low` is a proposed key, not in the code yet. When it is added to `depart_tables` (`tempest/generator/train.py`), give it its own latitude edge. The bank's cells are 30 deg wide and the scaling acts around the cell mean, so a 23.5 deg edge inside a cell slightly shifts that mean; check the shift (T below 0.05 K) before training.
- Mechanism: the over-spread is only in the inner tropics; the outer half of the zone is already right.
- Expected: T 10-1000 m -0.5 to -0.8 % below 23.5 deg (measured by shrinking members; a trained gain is guessed). T 5-12 km unchanged.
- Pass rule, two seeds: T 0-1 km below 23.5 deg better with CI below 0; no gate cell FAIL. Refuted if the spread / error there stays above 1.2.
- Cost: one fine-tune per seed. Most at risk: tropical T 0-1 km spread at 10 m, where the ratio is already 1.08. Only 7 stations support it. Closest: fix D itself.

**4. Report T 5-12 km against the tuned reference (no model change).**
- Change: add fair CRPS against climatology plus trend, by zone, to the report. This shows 30-60 deg as the weak zone, which the pooled figure hides.
- No gain in the score. Refuted if the zone ranking changes between 2019-21 and DEV (2019-21 by zone not checked).

**None of these moves T 5-12 km.** I recommend closing iss.05 for post-hoc corrections. What has moved it before is training (learning rate, departure scale, steps).

## Killed ideas
| Idea | Why |
|---|---|
| Quantile, scale or mean map for T 5-12, also tropopause-relative | -0.07 to -0.16 %, every CI reaches 0 |
| Warming-trend shift | wrong sign in 2020-21 |
| Mean correction from slow indices | worse on DEV |
| `depart_var_zmin` T = 3000 or 2000 | imitated T 0-1 km +0.99 / +0.83 % |
| Re-order T below 1 km by other stations' balloons | share only falls to .057; CRPS of the 500-1000 m difference +3.5 to +4.7 % |
| Smooth the departure below 1 km, sd kept | share still .051 (300 m) or .025 (600 m); needs code, weaker than idea 2 |

## Open questions and what I did not check
- No arm was trained. The effect of idea 2 on members and all "imitated" numbers are arithmetic on existing members.
- Recipe scores on 2019-21 are in-sample; only the 2018-fit models are clean there.
- In Q5, the 44 bench stations' balloons stand in for the training table (balloon T up to about 1 km); I did not load the table.
- Idea 1 was not run together with dr.02 or dr.11, nor on seed order c. Humidity and u, v were not looked at.
- If the member's own tropopause height carries usable shape information is open; the realism gain was not scored.
- I made no literature search for this report.
- `q6_fix.log` holds a failed first run (script bug, fixed); use `q6_fix_2.log`.
