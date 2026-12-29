# Ideas already tried (condensed)

This is a short list of ideas already tried on the local bench, so reviewers do not propose them again. Outcomes here are qualitative. The numbers for every experiment are in `docs/results/REBUILD_LOCAL_EXPERIMENTS.md` (from 2026-12-01), `docs/results/ALL_EXPERIMENTS.md` (earlier) and `docs/EXPERIMENT_INDEX_2026-12-04_to_06.md`. Earth-GRAM results appear only as relative differences. `docs/WHY_THIS_STRUCTURE.md` explains the adopted design.

- **Scoring:** "Better" or "worse" means CRPS and tail scores on the development years against the previous best arm and the reference atmosphere model.
- **Status words:**
  - **adopted:** in the recipe at the time of that section.
  - **tie:** no gain worth the cost.
  - **rejected:** worse in at least one gated cell.
- **Order:** the newest decisions come first. The sections after them are older (2026-12-01 to 12-12) and keep the wording of their date.

**Verdicts after 2026-12-23** are not in the tables below. See [CURRENT_STATE.md](CURRENT_STATE.md) section 3 and [the verdict index](docs/results/VERDICT_INDEX.md). The "Running or queued on 2026-12-23" table is out of date for the same reason.

## Decided after 2026-12-12

Sources: [MASTER_PLAN](docs/plans/MASTER_PLAN.md) section 7 (ids like 0wp) and [the V3 plan](docs/plans/V3_SPRINT_PLAN.md) (ids like s1.135). Older closed lines with reasons: [V3_CLOSED_IDEAS](docs/plans/V3_CLOSED_IDEAS.md). All scores are from 2022-23 or earlier. "Recipe" is the tested 0-18 km stack that users do not get yet (see [RESEARCH_BRIEF.md](RESEARCH_BRIEF.md) section 3). "Opt-in" means a switch that is off by default.

### Passed

| Idea | Outcome | Row |
|---|---|---|
| Fine-tune: 6000 steps, step weight 1.0, larger T departure (GX23) | **adopted** in the recipe. Batch 8192 also passed, weakly | s1.70, s1.74, s1.75, s1.77, s1.85; 0tg |
| Learning rate 4e-4 with the T anchor not faded aloft, 4000 steps | **adopted** in the recipe (6000 steps is worse there) | s1.82b, s1.92b, s1.95b; 0tn, 0u6 |
| Ensemble mean taken over 3 seeds | **adopted**. 5 seeds give almost nothing more | s1.93b, s1.93e; 0ve |
| Lapse-rate map at 10-200 m | **adopted**: more ground inversions, better boundary-layer depth | s1.40, s1.87c; 0sm |
| Re-ordering of members after real balloons at 10-18 km (SimSchaake), u and v only | **adopted**. It has a side effect in the tropics, see s1.195 below | s1.94e, GX25b; 0wa |
| 50/50 quantile blend with the base net above 11 km | **adopted**: T 12-18 km -0.9 to -1.0 % | s1.135, dr.01; 0wp |
| 16k-batch base, aloft only | **adopted**: u 12-18 km -0.6 to -0.9 % | s1.136, dr.26; 0wq |
| T member re-ordering | **adopted**: pressure ratio 18 km / 1 km about -7 % | s1.137, dr.02; 0wr |
| Stable T target from 500 m | PASS: steep layers at 500-750 m 9.7 -> 3.9 % | s1.140, dr.25; 0wn |
| Recipe steps as runtime code | done, bit for bit equal to the bench; **not wired into the api** | s1.106; 0wg |
| 18-34 km chain refitted on years up to 2021 | done, but it did not beat the shipped chain, so that one stays (0wk) | s1.110, s1.112; 0wi, 0wj |
| Three noise matrices at 24-34 km | PASS on one arm, tie on two | s1.138, dr.28; 0wt |
| Member spread of u and v above 34 km from a table, then five numbers per member | opt-in, u passes; v ties | s1.158 (a), s1.159; 0wv, 0ww |
| One joint wind draw per member at 36-77 km (v3) | opt-in PASS: 1 km steps -9.3 % | s1.182; 0x7 |
| Right rate of rare winds at 19-34 km | opt-in PASS | s1.185; 0x10 |
| Re-ordering of the default model's members | opt-in PASS: shears -32 to -54 % | s1.189; 0x9 |
| Repair of that re-ordering | opt-in PASS: a further -16.6 / -12.5 % in shear, T steps -3.2 % | s1.196; 0x14 |
| 20 flights that stand in for 100 | opt-in PASS for **0-18 km only**. The 0-80 km part was missed: largest shears +1.5 to +2.0 % | s1.197; 0x15 |
| Launch-window memory per wind pattern | opt-in PASS: change over time -5.8 to -8.0 % | s1.198; 0x16 |
| Landing drift with a parachute that falls faster in thin air | opt-in PASS: equals an independent density formula. The old rule, still the default, is 25-39 % too long from 10 km | s1.219; 0x18 |
| Pad-only launch-day mode | PASS after a retuned spread: 0-3 km CRPS -22 to -25 % | s2.14; 0sy |
| Pad update tapered at 10-14 km | default | 0sab |
| Turbulence scales tied to the profile | PASS | s2.15; 0sx |
| Runtime without PyTorch, shipping check, OpenRocket and RASAero II export, hydrostatic re-integration, Max-Q bound | PASS | s2.02, s2.05-s2.07, s2.10, s2.11; 0sq, 0ss, 0st, 0su, 0sw |
| Forecast fix at the start of a run | opt-in PASS | fc.09 |
| Corridor flights and launch windows, first version | PASS | 0pd, 0pe, 0pf |
| T and wind layers above 34 km from lidar, MLS and balance winds; F1a T with calibrated spread; half weight on F1a u | default | 0q1, 0q4, 0q5, 0qk, 0qr, 0qs, 0qy |
| Boundary-layer depth constants; hydrostatic and Dryden fixes | default | 0r6, 0r7, 0s0, 0s4, 0s5 |
| Boundary-layer depth from a climatology table | opt-in PASS | 0s6 |
| Low-rank smooth noise plus variogram loss | PASS **on the small test net only**; not part of the recipe | 0qf, 0qo |

### Ties (no gain worth the cost)

| Idea | Row |
|---|---|
| Energy-score weight, stability target on the old recipe, cross-correlation and spread-skill losses | s1.76, s1.78, s1.79; 0t7, 0t8, 0t9, 0ta |
| EMA with warm-up, antithetic noise pairs, more samples in the last steps, higher learning rate in head or tail | s1.90a, b, b2, g |
| Richardson-number loss, inversion-tail loss | s1.90f, s1.90i |
| Extra loss terms on GX23 (cspec02, cder05); GX24a stack | s1.84, s1.92 |
| Noise tail thickness (Student-t nu 3 or 8) | s1.100b; 0w4, 0w5 |
| Lapse-rate map split by latitude; lapse-rate cap as last step | s1.94a, dr.11; 0vt, 0ws |
| Spectral and patch energy losses: passed on one seed, tied on the 4000-step recipe | s1.102c; 0vl, 0vp |
| Learning-rate warm-up: small passes on two seeds, closed on the third | s1.95d; 0vr |

### Tested and failed

| Idea | Why | Row |
|---|---|---|
| 12,000 steps; 12,000 or 8,000 steps on later recipes | worse or no gain | s1.70b, s1.84d; 0tc, 0u4 |
| Learning rates 5e-5, 3e-4, 5e-4, 6e-4 | 4e-4 stays | s1.71, s1.95a; 0t3 |
| 8 loss samples; EMA without warm-up; departure probability .85; T departure 2.0 | worse in a gated cell | s1.72, s1.73, s1.80, s1.77; 0t2, 0t4, 0tb, 0tf |
| Width 768 in place of 512 | T gets worse; more capacity is not the limit at this data size | s1.91; 0ug |
| Weight averages of seeds or of checkpoints in one run | worse than the ensemble-mean swap | s1.90d, s1.92b, s1.93c; 0ub, 0vu |
| Member pools of 3 seeds, also with recalibrated spread; seed mixture | mean and tails get worse, not the spread | s1.92c, s1.93a, s1.51; 0uc, 0uh, 0sh |
| Vertical convolution head, frozen-base adapter, flow-matching refiner (6 arms) | no gain | s1.96a-c, s1.102a, s1.102b; 0vx, 0vw |
| Multi-scale shear loss; strong weight on low levels | worse | s1.89a, s1.90c |
| Last polish on 2010-21 only; harder weight on hard cases; jitter on the inputs | worse or closed | s1.97c, d, e; 0vv, 0w1, 0w3 |
| 16k or 12k base everywhere; balloon rows in the base | better aloft, worse near the ground | s1.101; 0w9, 0wc, 0wf |
| Sonde type as input; lagged ozone hole as input; QBO and solar flux above 18 km | no gain, or no headroom | s1.104a, s1.105, s1.53; 0wd, 0we, 0se |
| Quasi-random noise at inference | closed | s1.100a |
| Tropopause warp; quantile map for the cold point and the jet; cold-point loss | dead end | s1.43, s1.90e, 0qb; 0sn, 0ud |
| Low-level spread inflation (DI-Cal v2); T departure ramp; stability targets on the small net | T gets worse, or no gain | s1.52, s1.42, s1.44; 0so, 0sg, 0sl |
| Cleaned base targets and layer score; low-mode gain; splice gain; tie of variables in the loss | seeds disagree or a cell gets worse | s1.141, 142, 144, 145; 0wu, 0wx, 0wy, 0x2, 0x6 |
| One base per seed; band map for u and v; spread per height; ridge fix of the mean; Student-t scale per height; bias fix at 19-34 km with trend or QBO lags; dry-static cap variants | closed by a check on the CPU, no training needed | dr.06, dr.09, dr.13, dr.15, dr.16, dr.19, dr.39 |
| Daily tide in v; waves above 34 km; learned T noise shape | one or more rules missed | s1.158 (b), s1.175, s1.179; 0wz, 0x1, 0x4 |
| v mean mixed with F1a above 34 km | better on every truth, but the 90 % range is too narrow | s1.158 (c), (d); 0x0 |
| T height curve above 44 km | large gain on SABER and lidar, side rules missed. Two judgings | s1.177, s1.181; 0x3, 0x5 |
| No jump at month ends, 19-90 km | the full set failed. **Parts (a) QBO and (b) wind table pass** and are an opt-in; the ozone part is closed | s1.188, s1.193; 0x8, 0xc |
| Learned height links 19-34 km | near miss, one of four rules. Judged again as s1.213 | s1.183; 0xe |
| Random numbers that change along a flight above 18 km | sizes wrong when served | s1.184, s1.203; 0xf |
| Real detail between heights at 18-34 km | step size at 500 m too small | s1.186; 0x11 |
| Wider, linked T above 34 km | T improves, steep layers remain. Judged again as s1.212 | s1.187; 0x12 |
| Fine T structure for the recipe | two seeds pass, one port rule failed | s1.191; 0xa |
| Daily tide under the joint draw; belts blended later | rule on belts missed | s1.192, s1.194; 0xb, 0xd |
| Repair of the recipe's re-ordering in the tropics | high part good (1 km shear -14.4 %), low part failed. High part alone is s1.214 | s1.195; 0x13 |
| Corridor likeness per wind pattern | 100-300 km -12.7 %, but landing +1.5 / +1.2 % and u-v link 1.19 (limit 1.1). Near miss | s1.199; 0x17 |
| Fine detail made of pieces of real soundings | failed its strict rule offline | s1.202 |
| Pad winds from recent balloons, also from other stations | gain -6.0 / -9.0 %, but other stations' balloons cost +4.5 / +1.4 %. Own balloons only is s1.216 | s1.205 |
| Straight-line winds in old training balloons, preset form | failed as written offline. A form that masks these values is planned | s1.204 |
| Localised pad update with one length (Gaspari-Cohn) | worse at 1-5 km | 0sa |
| Mode F spread variants and station effects | no gain out of sample | 0pl, 0pm, 0pn |
| Gust law with latitude terms | the hybrid form won | 0pa, 0pb |
| Variogram loss alone; fewer independent members | worse | 0q6, 0qn, 0pq |
| F1a: other shapes, year inputs, full wind weight | no gain | 0qc, 0qe, 0qx |

### Never got a real test

These are not failures. A new argument for or against them is welcome.

- **Skipped or dropped before a run:** discrete regime gate (s1.41), snapshots from learning-rate restarts (s1.93d), a second overlay refit (s1.94f), 2500 steps (s1.95e), weight averaging over training (s1.90h), one set of fine-tunes (s1.143).
- **Closed only by a pre-check:** cold-point and jet-core overlays (s1.94b, c), moisture-inversion overlay (s1.94d, not applicable).
- **No verdict:** terrain head for places without a station (s1.45, s1.45a), split 36-76 km model (s1.47), surface-layer theory as a prior (s1.54), physical-invariant inputs (s1.99), moist lapse coupling (s2.16).
- **Open checks above 18 km:** s1.113, s1.114, s1.116, s1.117 and most of s1.119 to s1.131.
- **Known-station options:** pull toward the station's own past (dr.21, dr.34, s1.139). s1.209 is a related, separate row.
- **Training ideas not run:** dr.07, dr.14, dr.17, dr.24, dr.27, dr.29, dr.30 (rows s1.146 to s1.150). dr.10 and dr.38 are parked. dr.04, dr.05 and dr.08 were replaced by others.
- **Launch-day ideas not run:** a partial sounding fills in the rest (dr.32), lagged flow patterns (dr.33).
- **Forecast fixes:** fc.01 to fc.08.
- **Upper-air rows with a plan only:** s1.160 to s1.168, s1.172, s1.176, s1.178. Passed offline but not built: s1.173, s1.174, s1.180. Waits for the owner: s1.190.
- **Need a download:** sl.08, sl.10. Not started: sl.09, sl.11 to sl.16.
- **Rules set, not run:** wind curve below 50 m (s1.210), one 0-80 km call (s1.211). Proposed on 2026-12-23: daily cycle of the 10 m wind (s1.217), step at the box edge (s1.218).

### Running or queued on 2026-12-23 (not tried yet)

| Idea | Row |
|---|---|
| Launch-day update from one earlier balloon | s1.200, dr.31 |
| Sharpest 100-200 m wind changes in the fine detail | s1.201 |
| Softer limit on steep T layers | s1.206 |
| Strong shear placed where the air is stable | s1.207 |
| Ground inversions | s1.208 |
| Site's own past blended in at 10 m to 1 km | s1.209 |
| Corridor likeness per wind pattern, changed distance laws (second look at the same cases) | s1.199v2 |
| Near misses judged again; the rules were set after the first verdict | s1.212 to s1.216 |
| Cheap screens of bold ideas | sl.01 to sl.07 |

## Generator (0-18 km column)

### Losses and architecture

| Idea | Outcome |
|---|---|
| Variogram, cold-point and jet-extreme loss terms | **adopted**, at a small weight |
| Fair variogram for small ensembles | tie |
| Spectral (along-height) CRPS term | tie |
| Low-rank level-correlated noise instead of FiLM noise | **rejected** |
| 8 samples per row in the loss | tie; tails slightly worse |
| Fully fair CRPS (alpha 1.0) | **adopted**, small gain in spread |
| Longer training (2× steps) | **adopted**; 3× saturates |
| Ballistic-wind loss term | tie |
| Strong-wind tail weight in the loss | **rejected**: trades low-level tails for shear |
| Two-seed member mixing, and a seed pool | tie, not worth the cost |

### Representativeness: balloon minus reanalysis "departure" bank

Adding sampled balloon departures to the training targets.

| Idea | Outcome |
|---|---|
| Whole-profile departures, half and full strength | **adopted** (half strength) |
| State-matched or de-meaned departures | tie |
| Extra temperature spread (scaled departures) | **adopted** only on the anomaly part, with the mean kept; by zone it is a tie |
| Extra wind spread, height-capped at 16 km | **adopted**, at a moderate factor |
| Tropical temperature spread kept at 1× below 4 km | **adopted** |
| Near-surface wind departures switched off | **adopted**: fixes the 0-1 km false-alarm tail |
| Flow-dependent wind departures | **rejected** 2026-12-03 (T47): the 1-5 km wind tail moved the wrong way |

### Inputs

| Idea | Outcome |
|---|---|
| Polar-vortex driver (polar-cap 50 hPa T) | **adopted**: the largest single gain |
| Vortex driver: lagged, sub-monthly, then a faster daily window | each **adopted** in turn |
| Vortex strength (u) and annular modes, monthly | tie |
| Daily AO / AAO input | **adopted** (small) |
| Station wind climatology (mean and SD) as inputs | tie: the information is already in the statics and climatology inputs |

### Balloon fine-tune: start from the best model, train on real IGRA soundings at or before 2021

| Variant | Outcome |
|---|---|
| Balloon u / v / T at all heights | **rejected**. Low-level wind improves, but sonde-minus-reanalysis T above 1 km biases the free-troposphere T. |
| Balloon targets only at or below 1 km | **rejected**. It keeps the low-level wind gain without the T bias, but it narrows the ensemble (under-dispersion) and blurs the tropopause. |
| The same, plus distillation to the frozen best model | **rejected**: does not restore the spread or the tropopause |
| Balloon u / v at all heights, departure bank on T only | **adopted** (first candidate that kept the wind gain without the T bias) |
| Departure-bank scale: wind ×0.5 / ×0.8, T ×1.5 / ×1.7 | wind changes tie; T ×1.7 **adopted** |
| T bank with its extra part smoothed along height (1 km, then 500 m) | **adopted** (500 m): T calibration reaches the finite-ensemble nominal, T vertical spectrum close to the balloons |
| Strong-wind tail weight on the balloon targets | tie (inside seed noise), not adopted |
| Balloon humidity (dew-point depression) departures in the bank | **rejected**: humidity improves only slightly and low-level u / v / T get worse |
| Same recipe trained only to an earlier year and scored on later years | wind gain holds out of time |

### Observation-site heads and inputs (frozen trunk)

| Idea | Outcome |
|---|---|
| Zero-initialised, altitude-decayed terrain head on a frozen trunk, grid elevation only | **rejected**: inert, nothing to learn |
| The same head fed the true station elevation (trunk still sees the grid elevation) | **null**: the head did not move from zero in training; output equals the base model. Not evidence against true elevation; the head needs a start it can learn from |
| k-nearest analog ensemble in the model's input space | diagnostic only: no sharper than the generator, so climate-mode inputs are near their ceiling for 1-5 km wind |

## Mode F (0-10 day forecast head)

| Idea | Outcome |
|---|---|
| Log-score weight in the loss | small weights **adopted**; larger weights plateau |
| Climatology prior as an input | **adopted** |
| Wider network, dropout, cosine schedule, memory-lean inputs | **adopted** |
| Lead-dependent gate toward the climatology prior | small gain; being ported at that time |
| Fine-tune on IGRA balloon residuals | **adopted** as a separate site head; first positive skill for low-level strong winds at short leads |

## Other checks

| Check | Outcome |
|---|---|
| Reference-model climatology (MERRA-2 mean / SD bins) used as a Gaussian ensemble | tie with the older reference version |
| Mode F against "deterministic forecast + reference-model SDs" | Mode F better in every scored cell |
| A station's own 1991-2020 sounding climatology at 0-1 km | the gap is now about halved by the balloon fine-tune, but the station climatology is still ahead for low-level wind and humidity. This is the current focus. |
| NASA Earth-GRAM 2026 (newest public version) against the 2024 version, same bench | about equal everywhere; conclusions from the 2024 comparison carry over |
| Time-correlated draws (noise chained between calls) | **adopted** as an opt-in `chain=` option; better on 6-12 h differences than independent draws |
| Auxiliary profile override (move the mean onto a user profile, keep spread) | **adopted** as an opt-in `aux=` option |
| Vertical power-spectrum score against balloons | built; the reference model is too noisy at 1-3 km wind, ours is within a small margin of the balloons |
| Tropopause-relative height coordinate | **rejected** early: much larger T spread |

## Added 2026-12-06 (experiments from 2026-12-04 to 2026-12-06)

| Idea | Outcome |
|---|---|
| T bank x1.7 capped at 10 km, plus the EESC input (SB2, SB4) | **adopted** (base sb4_ee) |
| Balloon fine-tune on top of the sb4 base (T59 line) | **adopted**. The gain is real out of sample (B5f: trained to 2018, scored on 2019-21) |
| Stratosphere anchor to the pre-fine-tune base from 11 km, 4.5 km taper (SB11b to SB11n, 13 lettered rungs b..n plus seed checks) | **adopted** as SB11n. It fixed the QBO-easterly and polar upper tails |
| Upper RH via the anchor (SB11o, SB11r) | gains on GRUAN, loses on IGRA. The milder form SB11s (mix .25) was **adopted** on 2026-12-06 |
| Terrain statistics, then directional slope at about 8 and 25 km (I5c, I5d, I5e, I5f) | **adopted** as I5f. Rough-terrain u / v 0-1 km improved, all-domain neutral |
| Slope-tensor diagonal plus a 25 km TPI (I5h); upslope wind (I5g) | rejected |
| Terrain second moments with upslope wind (I5i), split by height across two networks (I5n) or by a faded head (I5o) | rejected. I5i gains on rough terrain but costs upper T; I5o failed its gate |
| Shear energy-score term (RA24 at 0.1 / 0.3; RA24c at 1.0 / 3.0) | null at all doses (RA24c: turbulent layers stay at 8.0 %) |
| Area-balanced fine-tune weights (RA40); location-only bias head (RA44) | null; rejected |
| Transfer of the station-specific gain to unseen stations (RA38) | does not transfer; the terrain inputs (RA38c) partly do |
| 1-5 km strong-wind tail: tail loss (T45, T45b, T59q), ballistic loss (T18), spread shrink or bank scale (T59o, WT2 to WT4) | all rejected or not confirmed out of time. The loss to Earth-GRAM 2016 comes from false alarms and sits at the climate-mode input ceiling (H3a) |
| Seed noise on the bench (T40) | at most 0.8 % per cell, so effects under about 1 % are not chased |

## Added 2026-12-07

| Idea | Outcome |
|---|---|
| Upper RH via the anchor at a 0.25 RH mix (SB11s) | **adopted** |
| Post-hoc spread x1.1 for the layer-mean wind above 2 km (RA63b) and density at 5 km (DN1b) | **adopted**; per-season density factors (DN1c) rejected |
| Learned terrain head (RA75a-e: flow state on/off, physics-only inputs, weight decay 1e-2 / 1e-1, held-out-station early stop) | rejected, line parked: on-network gain only, leave-out never better than no head |
| Fair variogram term (RA78c), inversion-tail loss (RA78e) for near-surface inversions | rejected: ERA5 targets lack the inversions |
| Balloon T departures up to 1 km in the fine-tune targets (RA78f) | partial: inversions return, members 0.3-0.55 K warm; the de-biased versions followed: RA78h was the best near-surface arm but only partial |
| Lapse-rate hinge penalties (RA23a-f), dry convective adjustment (RA23g) | rejected as training terms; post-hoc adjustment kept as a score-neutral realism option |
| Launch-day observation head on real obs (RA77b, g, h, i, j); EnKF increment as input (RA77c) | candidates (opt-in): RA77i for real obs, RA77b for exact obs; RA77c deferred |
| BUFR high-resolution 0-2 km soundings in the fine-tune (BUFR1 A/B) | tie, not adopted |

## Added 2026-12-12

| Idea | Outcome |
|---|---|
| Mode F retrain ladder: conv 64, init from plain, T / RH 12-18 km loss weights, bounded RH head, lr 3e-4 / 2e-4 / 1.5e-4 (0n9-0nn) | **adopted**: conv 64 + init + lr 2e-4 + T x3 + bounded RH |
| Weight averaging (SWA) in the ladder (0ni, 0lr B5) | rejected: no change |
| Single full-size recipe net; training from scratch (0no-0ns, 0nq) | rejected: splits across seeds; scratch loses short leads |
| Two-seed ensemble of the recipe net (0nt) | **adopted** (`mf2r_rec_ens2`); 4 members add nothing |
| D5 mix with lead-shared weights (0ny v1, v2); clim arm at 0-2 days, also with the recipe (0nz) | rejected: 24 h aloft cost on GFS inputs. Lead-banded, Q off at 0-2 d (v3) **adopted** |
| Lead-basis inputs (A1), column weight 1-5 km (F2), RH drop above a height (C2), bounded RH alone (B4), explicit shear / lapse inputs (CON-24) | rejected, closed |
| Student-t mix on the CRPS path (I12b) | rejected for CRPS; kept for the 99 % envelope |
| Card pair: convective adjustment x Gaussian reorder (block H, 4 arms) | rejected: low-Ri excess returns |
| Fine-scale time law in coherence (0mf) | rejected; re-tie variant kept opt-in (0mn) |
| Sub-grid T' (0m9) | fails 10-18 km; opt-in below 10 km |
| 18 km seam (0m1, 11 variants), LLJ (0ly), T' GW coupling (0lx), patchy turbulence (0lw), balloon-rank reorder (0lq, 13 variants) | rejected / open |
| Tropopause next-level rule retrain (AUD-105, 0mt K6) | no win; opt-in only |

## Added 2026-12-10

| Idea | Outcome |
|---|---|
| Cross-height coupling target: corr-match loss on pre-splice data (GX22d), spread-skill counterweight (GX22g), u/v-only pairs (GX22h), no frozen-base T splice above 11 km (GX22k) | **adopted** as GX22k (seed 100) |
| Cross-band variogram (GX22 v1), cross_corr on model output (GX22b), cross weight 0.1 (GX22i), low-level cross term (GX22j) | rejected |
| Deep supervision (GX17, weights 0.3 / 0.1 / 0.03, seed twin) | rejected: no cell better, seed twin also fails |
| Station-climate width inputs to the generator (GX-CS1, 2 variants) and its premise check (PX1) | rejected, closed as a dead end: ties everywhere |
| Dispersion by diurnal x season (VS1) and wind regime (VD1) | rejected: no stratum is off on both 2021 and DEV |
| Station-climate member swap below 1 km (VM1 arm B) | pass on v 0-1 km; post-hoc variants (VM2) cost vario and shear, closed. CM1c (whole-profile mix) is the adopted form |
| Mean shrink of u and v at all heights (RV1 V3), whole-profile station-climate mix (CM1c) | **adopted** in the final stack |
| Latitude-aware (WGS84) IGRA heights (C8, opt-in `--lat-aware`) | ready for the freeze retrain; shifts under 0.5 K, signs right |
| Durban warm low-level bias (A8) | closed: specific to 2025, not present on DEV; no fix |

