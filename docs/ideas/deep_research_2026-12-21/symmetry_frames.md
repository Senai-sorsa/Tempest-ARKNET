# symmetry_frames: symmetries, frames and local scaling

Labels: **measured** (own script, folder `scripts_symmetry_frames/`), **read in code**, **guess**. b5 = 2019-21 (1,538 cases, 44 stations, partly in-sample); DEV = 2022-23 (1,056 cases, 44 stations), diagnostic only. Members: 3 seeds of `gxs_lr4nf4k`. Wrapped up early; unfinished checks are in section 5.

## 1. Bottom line
- No symmetry found here is a Student-t-sized win. The best measured lever is a station-free scale and mean correction toward the exact local climatology: about -0.3 to -0.5 % CRPS on v above 1 km and T 12-18 km, no cell worse on DEV. It probably overlaps the shipped RV1 V3.
- The real structural gap is the hemisphere: SH is 16 % of balloon rows but ~45 % of bench cases, no input carries the Coriolis sign, and a linear probe cannot read it reliably at 15-60 deg.
- Members under-turn the low-level wind in both hemispheres, and the served turning fix leaves 2.5-7 deg undone. CRPS does not see this.
- The training loss and the bench already weight places the same way (by local spread). Do not re-weight by region.

## 2. Findings
**Normalisation (read in code, `tempest/generator/train.py`).** :831 uses one global mean/sd per column, and `score()` at :1022 works on those globally standardised profiles. No local scaling. The network sees the climatology only as EOF scores.

**Implied weighting (measured, `d1_sigma.py`).** CRPS divided by local sd is nearly flat across zones (~.55-.70), so a case's weight follows its local sd in the loss and in the raw-unit bench alike.

| local sd / global sd | tropics | mid | polar |
|---|---|---|---|
| u | .5 | .6-.74 | .5-.9 |
| v | .46-.68 | .79-.94 | .84-1.0 |
| T | .08-.21 | .21-.34 | .30-.49 |

- DEV CRPS share: tropics .10-.16 (u, v) and .06-.13 (T) from 15.9 % of cases; polar .27-.44 from 31.8 %.
- The two differ only between levels: the loss divides by the global sd of each level, the bench averages raw units.
- T spread is wrong by place (DEV rmse/spread by local-sd tercile): 0-1 km .75/.98/1.00 (too wide at quiet places); 12-18 km .99/1.11/1.18 (too narrow at variable places).
- The ensemble-mean v anomaly from 1-18 km has almost no skill (R2 -.01 to .07). Its best shrink toward climatology is .60-.65 on DEV but only .14-.20 on b5, so the overshoot is mostly an out-of-time gap.

**Post-hoc correction, fitted on b5, judged on DEV (measured, `d2_scale_mirror.py`).** Local-sd scale plus shrink of the mean toward exact climatology:

| cell | CRPS change | 95 % CI |
|---|---|---|
| v 1-5 | -0.48 % | -.68, -.28 |
| v 5-12 | -0.43 % | -.66, -.19 |
| v 12-18 | -0.30 % | -.43, -.14 |
| T 12-18 | -0.46 % | -.87, -.06 |
| u (all bands) | -.13 to -.32 % | touches 0 |
| T 1-12 | +.04 to +.13 % | tie |

Scale alone gives T 12-18 -0.48 % [-.84, -.19].

**Hemispheres**
- Rows and probe (measured, `d5_turn_probe.py`): balanced linear probe, longitude blocks held out. Accuracy NH/SH: 0-15 deg .50/.73; 15-30 .70/.64; 30-60 .91/.65; 60-90 .99/1.0. The network is nonlinear and may do better. Row share is before `balance_groups` re-draws.
- `ignore_inputs = ["lat","lon"]`; no Coriolis or hemisphere input (read in code). Coriolis f was only suggested, `GLOBAL_PLAN.md:188`; I found no run.
- Mirrored climatology (same longitude, +6 months) misses by .85-1.99 local sd for u, .38-1.83 for v, 1.1-3.1 for T (measured, d2). Strict mirror symmetry of the raw law is false.
- Turning error does mirror: extra angle 10 m vs 1.5 km b5 NH +16.7 / SH -16.1; DEV +20.6 / -19.5 (measured, `d3_frames.py`). A correction fitted in the other hemisphere works as well as one fitted at home, but the energy-score change is ~0 either way (NH -.12 % [-.29, +.04], SH +.01 %).

**Median veer 10 m to 1000/1500 m, DEV (measured, d5)**

| | balloons | members | after served RA28 |
|---|---|---|---|
| NH | 20.8 / 20.6 | 8.2 / 6.4 | 13.4 / 17.0 |
| SH | -13.9 / -14.6 | -5.1 / -6.1 | -11.4 / -10.9 |

RA28 (`tempest/output/stack_atmosphere.py:39`) was fitted on an older model.

**Wind errors are close to isotropic (measured, d2, d3).** |u-v correlation| <= .10, sd ratio ~1.02. Along/across-flow spread differs from 1 only at 0-1 km in strong wind: balloons 1.35 (b5) and 1.48 (DEV), members 1.19.

**Closed records that bound this area.** AV21/AV40/AV41 anomaly outputs: large gain at an unseen site, FAIL on shape (`archive/docs/logs/AUTOPILOT.md:1018-1032`). RA40 area-balanced fine-tune NULL (`REBUILD_LOCAL_EXPERIMENTS.md:6504`). RV1 shrink PASS as V3 (:8331). RV1m in-model slopes a-e FAIL. Gust law with SH season flipped PASS, Brier -22 % (:12654), the one in-house mirror success.

## 3. Ideas, ranked
### 3.1 Station-free climatology shrink and local-sd gain (now, no training)
- **Change:** with mu(x,t), sd(x,t) from `clim_1deg_le2020.npz`, ensemble mean m, member departure d:
  `out = m + a_kb*(mu - m) + s_kb*(sd/sd_ref)^g_kb * d`; a = g = 0, s = 1 is the identity. RH untouched. About 30 lines beside RV1 in the output stack, fitted <= 2021.
- **Why:** if m = mu + e with only part of e predictable out of time, the best shrink is a = 1 - cov(y-mu, m-mu)/var(m-mu), and v has a ~.6. g corrects the T spread errors by place.
- **Evidence:** table above (measured). SAMOS (Dabernig 2016, https://www2.uibk.ac.at/downloads/c4041030/wpaper/2016-08.pdf, **read**): standardised beat plain anomalies by ~4 % MAE/CRPS; 40 stations, 2 m temperature.
- **Targets:** v 1-18, T 12-18, -0.3 to -0.5 % on the raw generator; medium confidence. On top of RV1 V3 only the T 12-18 gain is likely to remain (guess).
- **Kill test (minutes):** refit on top of the shipped stack; drop if v and T 12-18 CIs touch 0. Off-network claims need kNNDM folds.
- **Most at risk:** T 1-12. **Closest closed idea:** RV1 V3 uses a station bank; this works at any point and adds g.
- Do not learn `a` inside the model on training years: the in-sample slope is ~1, which is how RV1m failed.

### 3.2 Hemisphere sign input, optional low-rate mirror augmentation (now, one fine-tune)
- **Change A:** append `hem = tanh(lat/10)` through `init_widen` at zero weight. It saturates, so outside the tropics it gives the sign, not the location; within ~20 deg it still leaks some latitude, so check it against the lat/lon input rule. About 5 lines.
- **Change B (separate run):** mirror balloon rows with p = .25: season sin/cos negated; v targets and v bank departures negated; v part of climatology rebuilt from EOFs, flipped, re-projected; meridional terrain-gradient inputs negated; hem negated; NAO/PNA/RMM masked; u, T, RH, terrain height unchanged. About 40 lines in `train.py`.
- **Why:** turning and v-shear coefficients are odd in f. Without a sign input the network must average +f and -f wherever inputs do not separate the hemispheres, pulling turning to zero, and more so in the hemisphere with fewer rows. A alone allows sign-dependent weights; B shares NH rows with SH.
- **Literature:** HemFlip (https://arxiv.org/html/2612.06594, **read**): N-S flip with V negated at 25 %: ~+5 % to +10 % on two regional tiles, q -1 %. Wang et al. 2022 (https://ar5iv.labs.arxiv.org/html/2201.11969, **read**): relaxed beats strict equivariance when the symmetry is only approximate, no gain on ocean data. DLESyM (https://arxiv.org/pdf/2612.08463, **read in part**): the version with location information had the lowest real-Earth RMSE to ~7 days.
- **Size:** SH u/v 0-5 km; a tie on pooled CRPS is the likeliest result (guess). Judge on the SH subset and median veer too.
- **Kill test:** A first, 3 paired seeds; drop B if A leaves SH veer unchanged. **Cost:** one fine-tune per arm per seed.
- **Most at risk:** T and u 12-18 under B (stratosphere is not mirror symmetric). **Closest closed idea:** RA40 re-weighted regions; this adds information.

### 3.3 Refit the served turning table (now, realism only)
- **Change:** rerun the RA28 fit (`scripts/global/v3_10_lowwind.py:78-104`) on the current generator, <= 2021, pooled as an odd function of hemisphere; replace `ra28_theta.json`. No new code path; zero angle is the identity.
- **Why:** 2.5-7 deg is left undone, and the mirrored fit is as good as the local one, so pooling adds SH sample.
- **Expected:** veer closer to balloons, CRPS tie (RA28 itself was +/-.03 %). **Kill test:** any crps/tw cell worse than the gate limit.

## 4. Killed
- **Wind frame along the flow:** <= .05 % CRPS change; tail speed 5-12 km +.15 % worse (measured, `d4_flowscale.py`).
- **Rotation-invariant energy score as a skill lever:** errors are already isotropic; Buchner et al. (https://arxiv.org/html/2601.21401v1, **read**) got ES 1.1862 vs 1.1858 from adding u-v dependence alone.
- **Per-row 1/sd loss weights:** would mismatch the bench; RA40 was null.
- **Strict mirror equivariance:** contradicted by the climatology mismatch.
- **Extra season/hour harmonics, exchangeability:** by reasoning only: climatology inputs already vary by season and hour, and members are drawn independently.

## 5. Unfinished / open
- **Not run:** does the random departure bank cause the weak turning? It adds a balloon-minus-ERA5 profile drawn independently of the row's own balloon (`train.py:1380-1395`), at half size at 10 m and full size at 1 km. Hypothesis only. Test: add bank draws to b5 truth and compare median veer with the members'. The script for this was not saved.
- **Not checked:** overlap of 3.1 with the shipped RV1 V3; kNNDM folds; the outcome of RV1m-f `mean_slope_band` (built at `REBUILD_LOCAL_EXPERIMENTS.md:9668`).
- **Not studied:** terrain-gradient frame (I5 flow-frame orography was null, :4068).
- Papers on approximate equivariance beyond those above were seen as abstracts only and are not relied on.
