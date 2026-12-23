# features_derived: input features from data already on disk

Status: wrapped up early. One 400 000-row proxy finished; its corrected version was stopped before it gave a result (section 2.3).

## 1. Bottom line
- Place climatology is already almost fully in the inputs. Features that re-describe it have tied or failed every time; do not spend Grace time there. (measured)
- The best open feature idea is a **place-explicit response to the slow drivers** (spherical harmonics of place seen by the slope network only). Proxy gain is small, clearest at u and v 12-18 km. (proxy measured, size uncertain)
- The seven linear drivers can only shift the ensemble mean, never its spread. The one trial that lifted this (QBO1) was judged on a run that stopped at 250 steps, so it had no fair test. Its original target has since been mostly fixed another way. (read in code and records)
- Lagged QBO/ONI: no support for the mean. Kinked or place-specific trend: not separated out, unfinished.

## 2. Findings

### 2.1 What the recipe receives (read in the table's `cond_names` and in code)
Built by `tempest/generator/build_global.py`, climatology by `tempest/geo/clim_global.py`.
- Time: day of year and local solar hour (sin/cos), year, oni, wwv, qbo30, qbo50 (same month), vf50, ad, eesc; daily NAO/PNA/RMM1/RMM2 in the fine-tune only.
- Place: elevation, ERA5 terrain descriptors, fine terrain (tf_*, tfd_* at 8 and 25 km), land-sea, coast distance, climatological tropopause; PLE-16 of five terrain columns in the fine-tune only. lat/lon are in the table but ignored by the network.
- Climatology: 12 EOF scores each for the time-mean profile and for the seasonal + diurnal part *at the row's time*, for mean and for log variance.
- The fit uses 3 annual x 2 diurnal harmonics (`tempest/geo/clim.py:14`), so semi-annual and semidiurnal (tide) mean signals are already conveyed.
- EOF loss (measured): time-mean maps lose 0.4-5.9 % of variance at the heights checked; the harmonic part keeps 93.5 % for the mean but only 79.0 % for log variance.
- Absent: lagged drivers, place-specific driver response except through climatology scores and terrain, interannual versus within-month variance split, skewness, vertical-correlation descriptor.

### 2.2 Linear drivers cannot change the spread (read in code)
`tempest/generator/model.py`, end of `Generator.forward`: `out = out + einsum(x, s).unsqueeze(1)` adds one shift to all members, and `linear_cols` are taken out of the main network's input (`keep_cols`). So spread cannot depend on year, ONI, WWV, QBO, vf50 or eesc. `ad` and the daily indices do reach the main network. The records already note this for QBO (REBUILD_LOCAL_EXPERIMENTS.md:4722).

### 2.3 Ridge proxy (measured, with a known flaw)
`scripts_features_derived/ridge_drivers.log`: 400 000 ERA5 store rows, years <= 2021, six leave-five-years-out folds, target z = anomaly / climatological SD at 11 heights, year-bootstrap CI. MSE change in %; CRPS change is roughly half (rule of thumb, not measured).

| arm vs reference | u 0-1 | u 1-5 | u 5-12 | u 12-18 | v 0-1 | v 1-5 | v 5-12 | v 12-18 | T 0-1 | T 1-5 | T 5-12 | T 12-18 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A vs P: all present drivers vs none | -0.84 | -1.40 | -1.43 | -6.28 | +0.04 | +0.11 | +0.09 | -0.14 | -2.79 | -3.38 | -5.79 | -5.48 |
| A vs A without year | +0.02 | +0.04 | +0.02 | +0.08 | +0.04 | +0.04 | +0.03 | +0.03 | -1.85 | -2.16 | -3.42 | -1.04 |
| B vs A: add place-explicit response | -0.46 | -0.67 | -0.49 | -0.94 | -0.31 | -0.26 | -0.21 | -0.58 | -0.17 (tie) | -0.23 | -0.34 | -0.34 |
| C vs A: add 3- and 6-month lags | +0.13 | +0.29 | +0.22 | +0.54 | -0.11 | -0.11 | -0.12 | -0.03 (tie) | +0.07 (tie) | +0.03 (tie) | +0.34 (tie) | +0.10 (tie) |

**Flaw.** Each arm got one shared ridge strength, picked on the scored folds. B and C picked 10x the strength of A, so part of their change is only extra shrinkage of A's own terms. C had the same strength as B, so it is a rough control: in v 1-5 and 5-12 about half of B's gain could be shrinkage; at v 12-18 (-0.58 vs -0.03) and in u it is not. Treat B's sizes as indicative only.

**Spread (log z^2), same run.** Present drivers do not predict spread on the global average: A vs P is +0.02 to +0.22 % (u, v) and a tie for T. B and C gain only 0.0 to 0.2 %, the size that shrinkage alone could give. So driver-dependent spread has no visible global value. The tropics were not separated.

**Script on disk is newer than this log.** It now has separate penalties chosen on the other folds, a separate trend arm (K), eesc among the drivers and a tropics split. That version was stopped before a result; `smoke.log` may be empty or partial. The table comes from the earlier version.

### 2.4 What earlier trials say (from the records)
- Climatological winds, T54 (REBUILD_LOCAL_EXPERIMENTS.md:2068-2074, 2151-2166): 32 inputs, not adopted; v 12-18 moved inside seed noise, u variogram 0.8 % worse. Cause: redundant with the EOF scores.
- Same outcome: GX-CS1 station quantiles (tie), I8b neighbour climatology (FAIL on both seeds, T 5-12 +0.9 %), I8c low-level T climatology (FAIL, small cold-tail gain), E7 shear/veer climatology (TIE), I5 flow-frame terrain, GX14 solar inputs.
- Time-varying state won: vortex vf50 (T 12-18 -9.1 %), daily NAO/PNA/MJO (u -0.3 to -0.4 %; an analog proxy predicted it about 1:1), EESC (+0.4-0.5 pt T 12-18).

## 3. Ideas, ranked

### 3.1 Place-explicit driver response, slope network only (before Grace, as a local screen)
- **Change:** append spherical harmonics of place (degree <= 6) to `slope_in` only; the main network stays as is. `_geo` already computes them, but `geo_sh` also feeds the main network and asserts lat/lon are not ignored, so it needs a small opt-in "slope only" path. About 15 lines in `model.py` and `train.py`, plus a test. Needs a new base run.
- **Mechanism:** ENSO/QBO teleconnections depend on longitude. The slope network sees place only through climate scores and terrain, so two places with similar climate must share a response. (inferred)
- **Evidence:** arm B. Literature: QBO effects near the tropopause depend strongly on season and longitude (ACP 26, 4547, 2026, **read** in part); place-specific ENSO + MJO + trend regressions give multi-week winter temperature skill (Johnson et al. 2014, **read** in part); spherical-harmonic inputs beat other place encodings on ERA5 interpolation (arXiv 2310.06743, **read**).
- **Expected:** at most 0.3-0.5 % CRPS at u and v 12-18, less elsewhere; about the seed-noise band (0.36 and 0.40 %), so it needs several seeds. Low to medium certainty.
- **Killing test:** finish the corrected ridge run. Pass rule: B vs A CI < 0 in u 12-18 and v 12-18 with at least -0.4 % MSE, and no cell worse with CI > 0.
- **Most likely to get worse:** T 12-18, which failed in the earlier harmonics + SIREN trial (ALL_EXPERIMENTS.md:72, 187, 191).
- **Closest closed idea:** that trial fed place to the whole network. **Rule check needed:** raw (lat, lon) input is closed by rule; the coordinator must decide whether harmonics count.

### 3.2 Fair retest of QBO in the main network (QBO1), only if the tropics show a need
- **Change:** copy qbo30/qbo50 as `_nl` columns into the base and fine-tune tables (`scripts/global/add_dup_feature.py`); configs only. Needs a new base run.
- **Evidence:** `qbo1_base` had the best easterly-phase wind tail at 12-18 km (-1.8 %), then the fine-tune erased it (+7.7 %). QBO1c, which anchored the upper levels, was a 250-step early-stopped run (REBUILD_LOCAL_EXPERIMENTS.md:4984). The current recipe has both missing pieces: `keep_last = true` and u/v/T anchored above 11 km.
- **Against:** SB11f later brought that tail to +0.2 % without it (line 5165), `qbo1_base` did not improve plain CRPS (T 12-18 +0.7), and 2.3 shows no global spread signal.
- **Killing test:** tropics split of the corrected ridge run, log spread, A vs P at u 12-18. Pass rule: CI < 0. Otherwise drop it.

### 3.3 Trend with a kink, by place and season (T only; later)
- The year term carries much of the driver value for T (table row 2) and does nothing for wind. Lower-stratosphere cooling of about -0.75 K/decade to 2001 turned to about +0.2 afterwards, with strong seasonal and regional structure (ACP 25, 12213, 2025, **read** in part), so a straight line is the wrong shape there. `eesc` already supplies part of the bend.
- **Unfinished:** arm K (place-explicit trend) has no result. Pass rule: K vs A CI < 0 at T 12-18, at least -0.5 % MSE. Risk: extrapolating a local trend past 2021.

### 3.4 More EOF scores for the seasonal log variance (guess)
12 scores drop 21 % of that structure. Raising `h` for log variance alone is cheap to build, but every climatology re-description so far has tied. Low prior; test only by proxy.

## 4. Killed
- Semi-annual/semidiurnal harmonics and solar geometry: already in the climatology scores; GX14 closed.
- Lagged QBO/ONI: arm C is worse in u, tied in T; its v change is no larger than shrinkage could give.
- Climatological winds, neighbour climatology, station quantiles, stability climatology, flow-frame terrain: see 2.4.
- More piecewise-linear encoding: GX19 gave < 1 % and failed its seed repeat.
- Station target encoding: closed by rule. Station embeddings do help in the literature (Rasp & Lerch, arXiv 1805.09091, results section **read**: CRPS 0.86 to 0.78), but on the same stations they were trained on.

## 5. Unfinished / open questions
- Corrected ridge run (separate penalties, tropics split, arm K). Command: `ridge_drivers.py 400000`, under the memory lock; the earlier version took about 6 minutes.
- Not tested: interannual versus within-month variance split, skewness, regime frequencies, vertical-correlation descriptors, anomaly versus absolute targets, gradient boosting and analog comparisons.
- The proxy tests ERA5 rows only, not balloons, and random features only approximate the slope network.
- The climatology used for z was fitted through 2020, so it includes the test years for every arm alike.
- PLE paper (arXiv 2203.05556): only parts of the results sections read.
