# Tempest-ARKNET: every experiment, 2026-11-04 to 2026-12-04, and how it fared

Compiled 2026-12-04 from the project's own records. Sources, by period:
- **Nov 4-8 (pilot, phases 1-5, final test 1, loops 2-3):** `docs/notes/Improvements-Concise.md`, `docs/notes/Fixes-Concise.md`, `docs/logs/AUTOPILOT.md`, `docs/logs/LOOP3.md`, `docs/logs/SIDELINED.md`, `docs/plans/PLAN.md`, `docs/results/FINAL_REPORT.md`.
- **Nov 8-21 (New_Plan kit, audits, AV/UR/W/S25/X4, final test 2):** `New_Plan.md` sections 9-29, `docs/logs/AUTOPILOT.md` (entries up to 688), `To-do-Concise.md`, `docs/notes/Useful results.md`, handovers in `docs/agent/handovers/`.
- **Nov 22-Dec 1 (global, supercomputer):** `docs/plans/GLOBAL_PLAN.md` section 7, `docs/results/GLOBAL_*.md`, `docs/results/EARTHGRAM_*.md`.
- **Dec 1-4 (rebuild):** `docs/results/REBUILD_LOCAL_EXPERIMENTS.md`, `docs/plans/REBUILD_PLAN.md`, `docs/agent/handovers/HANDOVER_2026-12-04_rebuild_T59.md`.

The raw logs (`data/*.log`, `docs/results/logs/`, about 3,200 files) are what those records were written from; they were spot-checked here, not each re-read. Where a number appears, it is the number the record gives. IDs (IL-n, F-n, L3-n, AV-n, ...) point back to the full entries.

Tags: **KEPT** = in the shipped system or an opt-in asset. **FAIL / KILL / MISS** = tested, no gain or worse. **MIXED** = neutral, inconclusive or traded one thing for another. **FINDING** = a measurement that changed the plan rather than the model.

---

## Contents
1. The project in one page (timeline, what ships, the scorecard)
2. What helped most, ranked
3. Recurring lessons (what kept failing, and why)
4. Period A: pilot build, phases 1-5 and the first final test (Nov 4-6)
5. Period B: loops 2-3, Denver transfer, all hours, data-need runs (Nov 6-8)
6. Period C: New_Plan kit, AV/AU/N/SIGMA lines (Nov 8-14)
7. Period D: UR/NOW/WD/W/S25/X lines, freeze and final test 2 (Nov 14-21)
8. Period E: global extension on the supercomputer (Nov 22 - Dec 1)
9. Period F: local rebuild, E- and T-series, T59 and late items (Dec 1-4)

---

## 1. The project in one page

### Timeline
| Dates | Phase | Outcome |
|---|---|---|
| Nov 4-6 | Pilot generator on the NM/TX box, phases 1-5, final test 1 | Calibrated generator built; sp, step loss, range calibration, balloon leftovers kept |
| Nov 6-8 | Loops 2-3: Denver transfer, all 24 hours, data-need runs | Stack + shuffle closes Denver (+0.0100); all-hours training kept; keep 1991-2025, every hour |
| Nov 8-14 | New_Plan kit | c4w, lapse map, gust law, ERA5 anchor, N1 cross-fit, ENSF2, radar winds kept; fair baseline cut the headline from +0.032 to +0.019 |
| Nov 14-21 | UR/WD/W/S25/X4 lines, audits, freeze, final test 2 | Most lines KILL/MISS; X4ER became the final model; final test MISS by 0.0002 on rule (a), coverage PASS |
| Nov 22 - Dec 1 | Global (G1-G5, mode F, site elevation, strat_v1) | Global generator beats Earth-GRAM 2016 at 35 of 44 stations; G4 unseen-place gate FAIL; global mode F PASS |
| Dec 1-4 | Rebuild (E-, T-, H-series) | Vortex driver, fair CRPS, longer training, departure bank and near-ground fade; T39 beats Earth-GRAM 2016 on untouched 2024 |

### What ships (as of Dec 4)
- **Regional (NM/TX, Denver):** frozen `assets_final_2026h2` (X4ER, ENSF2, WD1, NOW2, DP tower, AV13 switch, O3 launch_week, real_air).
- **Global climate generator:** `bundle_v3` INT8 (72 MB), with the climatology blend and AOA flag; `elevation=` and the strat_v1 extension as opt-ins.
- **Global mode F:** `modeF_v1`, default outside NM/TX for 0-10 days.
- **Rebuild candidates (not yet shipped):** generator T59p (on T46c / T43a / T38 vortex), post-processing E4 (mixture + Schaake), mode F T58 with the T56 balloon site head.

### Scorecard (rough count of verdicts in this file)
Over the 256 table rows: about 96 KEPT (some only as opt-ins or as fixes), 93 KILL / MISS / FAIL / STOP, 30 MIXED, 30 FINDING. A row can hold several related experiments, so the true number of runs is higher. The pattern is the same in every period: small model tweaks rarely beat seed noise; data, inputs and post-processing usually did.

---

## 2. What helped most, ranked

Ranked by size and how widely the gain held. Numbers are the ones the records give.

1. **Global mode F (HRES -> ERA5 corrector).** 7-19 % better than bias-corrected HRES at every lead, 4-12 % on real balloons, keeps ~91 % of skill in unseen sectors. (E)
2. **Stratospheric vortex driver input (T34 -> T38).** Largest single gain of the rebuild: T 12-18 km -9.1 %, polar T bias fixed. (F)
3. **Fixing the vertical structure with the shuffle / Schaake reorder.** 22.V0 found the shuffle was the main fix ([GRAM value withheld]); E1/E4 Schaake improved variograms, min T, jet max and shear at no CRPS cost. (B, D, F)
4. **Local-climatology inputs and the climatology blend (G3 v2, G4 v3, blend).** Won all 5 G3 folds; rotate-longitude error 0.259 -> 0; failing bands 39 -> 19. (E)
5. **Mixing in station balloon climatology (E3/E4, T56 site head).** Station climatology is the best thing at 0-1 km; mixing it in gave 0 worse cells. (F)
6. **Near-term data: radar winds (+31.3 %), DP tower (50-150 m CRPS -48.9 %), NOW2 (+7-8.5 %).** (C, D)
7. **Training on all 24 hours and on every year from 1991.** Night skill -0.0072 -> +0.0274; dropping years always hurt (D6). (B, C)
8. **Stack + shuffle and the local Denver fit.** Denver -0.19 -> +0.010 / +0.017; X4ER Denver +0.142. (B, C, D)
9. **Fairer training targets: departure bank (T6a), fully fair CRPS (T20), 8,000 steps (T19), anomaly-only spread scaling (T24, T59p).** Each 1-3 %, robust across seeds. (F)
10. **Physics-shaped fixes near the ground: gust law (CRPS 1.73 -> 0.61), lapse map, c4w, ERA5 ground anchor (-3 to -11 %), site elevation (T 2.155 -> 2.054), wind fade at the ground (T46c).** (C, E, F)
11. **Bug fixes and leak fixes.** Several moved numbers more than any model change (P-19, IL-76, L3-25, L3-30, the `clim_sp_off` leak, the three final-test pipeline mistakes, two audits). (all)

---

## 3. Recurring lessons

- **Seed noise is bigger than most ideas.** The early 0.0006 tolerance was below real seed noise (0.0025); later the rebuild measured ~1 %. Many "wins" vanished on a seed twin. Three-seed paired checks and seed twins (T20s, T29s, T46d) became the rule.
- **Architecture and optimizer changes almost never paid.** SIREN, harmonics, width/depth, Pairformer cuts, the whole S25 line (GF1/GF2/GF3, GT2, H1), Sobol noise, seed pools, 12k steps: all KILL or flat. The model is input-limited (P-18).
- **New inputs and better data did pay.** Vortex, AO/AAO, local climatology, radar, tower, balloons, all hours, all years.
- **Shape gates catch what CRPS hides.** Many lines improved CRPS but failed vertical shape, Ri<1, superadiabatic share or shear (L3-29, AV21, X4S25, N1C4W, W1/W5/W6).
- **Tail fixes trade against calibration.** Tail losses (T45/T45b), full fades (T46b), TAILCAL (UR1), pooled tail tables (X2) all bought tails with spread or coverage. Only a half dose (T46c) balanced.
- **Leaks flatter results.** The fair baseline cut the headline by ~40 % (AU-1); validation/calibration overlaps and the elevation leak were found only by audits.
- **Climate generators top out at local climatology,** especially far from training data (G2, G4) and for RH and 0-1 km, where a station's own balloon record is hard to beat.
- **Pipelines fail more often than models.** Final test run 1 was "horrible" for three pipeline reasons; GRAM 2024b had three NaN/clamp bugs of its own. Check the plumbing before reading a verdict.

---

## Period A: pilot build and the first final test (Nov 4-6)

The pilot box (31-34 N, 108-101 W; Spaceport America, Santa Teresa, Midland). A probabilistic generator returns whole profiles (u, v, T, RH at 44 heights to 18 km, plus t2m, sp, rh2m), calibrated so a 99 % range holds about 99 % of outcomes.

### A.1 Pilot-phase model items (PLAN.md 1-22 table)
| ID | What | Result | Verdict |
|---|---|---|---|
| P-1 | surface pressure as departure from standard | sp skill -0.072 -> -0.010 | KEPT |
| P-2 | step loss on height-to-height differences | variogram v -0.087 -> -0.034 | KEPT |
| P-3 | range calibration on ERA5 | 99 % coverage 0.980-0.997 per band | KEPT |
| P-4 | balloon range calibration on 2023 | T 1-5 km 0.989 -> 0.979, RH 1-5 km 0.997 -> 0.983 | FAIL |
| P-5 | calibration fitted on 5 years (2019-23) | worst column T 5-12 km 0.963 -> 0.982 | KEPT |
| P-6 | liquid-water ERA5 RH | raw bias -8..-16 % -> -1 %, almost nothing after the station fit | MIXED |
| P-7 | balloon-leftover draws by moisture | RH CRPS 9-13 km 5.78 -> 5.34 | KEPT |
| P-8 | calibration split by season or spread tercile | cov99 0.990-0.991 vs 0.992 | FAIL |
| P-9 | fixed validation noise at early stopping | val loss moved ~0.002 (it was noise) | KEPT (fix) |
| P-10 | station-corrected model (st2) | better than the plain model | KEPT |
| P-11 | moisture-tercile station leftovers | no gain over st2 | FAIL |
| P-12 | balloon calibration on 5 years | RH collapses where one pooled band is off | FAIL |
| P-13 | afCRPS alpha 0.99 | worse than 0.95 | FAIL |
| P-14 | balloon calibration, one map per column | worse; flag removed | FAIL |
| P-15 | ERA5 calibration on latest 3 years only | worse | FAIL |
| P-16 | ERA5 calibration on 150k rows | worse than 60k | FAIL |
| P-17 | month-block bootstrap | no change; every 95 % interval contains 0.99 | MIXED |
| P-18 | overfitting audit | none; the model is input-limited | FINDING |
| P-19 | station correction fitted on 1991-2020 | removed a validation-year leak | KEPT (fix) |
| P-20 | block validation option | no verdict recorded (F-7b later discarded it) | MIXED |
| P-21 | 4 members side by side, 6000 steps | enough | KEPT |
| P-22 | training years 1980-2020 | T worse on both truths | FAIL |
| P3-1 | gust module (Gumbel regression) | built | KEPT |
| P3-2 | vertical wind (w) head | built | KEPT |
| P3-3 | thermals module | built, check blocked | MIXED (off) |
| P3-4 | soak history | built | KEPT |
| P3-5 | 1980-2023 record with global-temperature input | cold bias stays | FAIL |
| P3-7 | regression index forecast (ENSO/QBO/WWV) | ridge beat Chronos and analog | KEPT |
| P3-8 | coupled output file | built | KEPT |
| P5-1..7 | tool exporter and engine, distributions and coupling, four calls, standalone ops, validation | built (P5-4 2 of 5 modes live, P5-6 partial) | KEPT |

### A.2 Review-driven experiments (F-n, after the external code review of Nov 5)
| ID | What | Result | Verdict |
|---|---|---|---|
| F-7 / F-7b | split validation windows | skill15 +0.0277 -> +0.0254 | FAIL |
| F-8 | forecast mode in the tool (0.75-7.5 d) | shipped | KEPT |
| F-9 | u100 / 2 m dew-point ratios | neutral | MIXED (kept for physics) |
| F-10 | ERA5 along the balloon drift path | not worth a retrain | FAIL |
| F-11 p1 | station-correction hybrid, RH 12-18 km (past mode) | CRPS 3.70 vs 4.76 | KEPT |
| F-11 p2 | post-2022 indicator input | no gain | FAIL |
| F-12 | past-date surface spread | t2m CRPS 1.16 -> 0.68 K, sp 48.8 -> 25.9 Pa | KEPT |
| F-13 | ridge-driver scoring for unknown drivers | adopted as the honest scoring mode | KEPT |
| F-14 | driver interactions | skill15 +0.0277 -> +0.0003 | FAIL (far worse) |
| F-15 | m = 8 samples per row in the loss | no gain, vertical correlation slightly worse | FAIL |
| F-16 / IL-91 | Schaake shuffle + whole-distribution shear map | vertical corr 0.08 -> 0.03, shear KS 0.044 -> 0.010 | KEPT |
| F-19 | RH in the loss (weight 0.3) | +0.0277 -> +0.0276 | FAIL |
| F-20 | station-blend dataset | first run invalid (rename bug), redo no better | FAIL |
| F-23 | spread-fit order-statistic fix | inside seed noise | MIXED |
| F-24 | dynamic balloon leftover target | not pursued | MIXED |
| F-25 / F-26 | soak-library wind matching; gust stability inputs | no gain | FAIL |
| F-27 | w-head range map | cov99 0.984 -> 0.990 | KEPT (opt-in) |
| F-29 | float16 vs float32 training rows | no effect | MIXED |

### A.3 Autopilot / improvement-loop items (IL-n)
| ID | What | Result | Verdict |
|---|---|---|---|
| IL-3, IL-10, IL-12, IL-13, IL-54..57 | trust layer, shifts, small width/shift tables | gains under the 0.001 margin | FAIL |
| IL-8 | height-token generator | ~5.6 h per 6000 steps, worse early validation | FAIL (deferred) |
| IL-11 | seasonal widths for RH and surface | cov error 0.0034 -> 0.0025 (ERA5); other variables worsened event coverage | KEPT (flag, RH/surface only) |
| IL-16 | stack A = shuffle with 2-deg templates + refit shear map | dev shear 0.0196 -> 0.0090; 2026 0.0333 -> 0.0274 | KEPT |
| IL-58 | whole-distribution shear map | shape better, headline unchanged | KEPT (flag) |
| IL-66 | shift fitted on 2011-2023 | ERA5 +0.0277 -> +0.0266 | FAIL |
| IL-67 | T 12-18 km target drift check | balloon-ERA5 offset moved from -0.5..-0.9 K to -1.05..-1.10 K around 2020 | FINDING (the known weak spot) |
| IL-72 | recent-years balloon offset (2022-23) | zero for T, RH -3.2 % | FAIL |
| IL-73 | mode F first version | CRPS skill 0.69 / 0.54 / 0.34 / 0.18 at 1/3/5/7 d (2022) | KEPT |
| IL-77 | mode F regularisation (it overfits by step 250) | no gain over existing settings | MIXED |
| IL-80 | mode F 50:50 network + ridge mixture | 0.691 / 0.539 / 0.350 / 0.209 | KEPT |
| IL-82 | Schaake shuffle for mode F | vertical corr error 0.30-0.51 -> 0.04-0.12 | KEPT |
| IL-85 | PIT recalibration for mode F | no gain on 2022 | MIXED |
| IL-86 | PIT recalibration for the climate generator | mixed (first run judged without the shuffle: mistake found) | MIXED |
| IL-92 / IL-93 | noise floor and seed tolerance | ERA5 skill15 0.0006, balloons 0.0013 | FINDING |
| IL-94..96 | tool version of the shape stack, template resolution, refit shear map | built | KEPT |
| IL-97 | restricted ONI x QBO interactions | +0.0277 -> +0.0274, shape worse | FAIL |
| IL-98 B | online EWMA bias tracker for the live feed | surface MAE lower in nearly every cell, never worse | KEPT |
| IL-101 | station-scale widening of the 10 m wind | 90 % interval 59-80 % -> 88-89 % | KEPT |
| H5 (loop 2) | shear map per season | shear distance already inside noise | sidelined |

### A.4 First final test: 2026 January-June (run once, Nov 6)
Truth: ERA5-type targets (85,734 rows) and real balloons (Santa Teresa ~290, Midland ~264). Baselines with the same code: E12 (previous adopted model), recent 15-year climatology, an Earth-GRAM-style Gaussian (monthly mean and spread; real Earth-GRAM was not available then).

| | ERA5-type | Balloons |
|---|---|---|
| Skill vs 15-yr climatology | +0.0209 (E12 +0.0204; dev +0.0278) | +0.0187 (E12 +0.0160; dev +0.0084) |
| Mean distance of 99 % range from 99 % | 0.0049 (E12 0.0047) | 0.0064 (E12 0.0063) |
| CRPS skill vs Gaussian (GRAM-style) | +5.6 %, 13/19 cells | +2.2 %, 12/19 cells |

How it fared: all 38 cells tied with E12; large wins over the Gaussian for temperature and surface (T 0-12 km +13..16 %, t2m +25 % ERA5), **none for wind** (u 1-5 km -3 %); T 12-18 km negative vs recent climatology (-0.030 / -0.039, the IL-67 drift). The shape stack helped on 2026 too (shear 0.0333 -> 0.0274, vertical corr 0.0697 -> 0.0606). Tail-rate error ~3-4 nominal rates vs goal 0.2 (judged unattainable at these sample sizes).

---

## Period B: loops 2-3, Denver transfer, all hours, data-need runs (Nov 6-8)

### B.1 Loop 3 (Denver as an unseen box, then all 24 hours; `docs/logs/LOOP3.md`)
| ID | What | Result | Verdict |
|---|---|---|---|
| L3-0b / 0c | baselines | never-seen box -0.1764 vs local +0.0162 | FINDING |
| L3-1 | drop raw lat/lon | NM/TX -0.010; Denver T 12-18 km breaks | FAIL |
| L3-2 / L3-3 | spherical harmonics L = 10 / 20 | shape fails | FAIL |
| L3-4 | SH L=10 + SIREN | NM/TX and shape pass, Denver only 22 % of gap, T 12-18 km fails | MIXED |
| L3-5 | terrain statics | Denver -0.207 vs -0.192; shape fails | FAIL |
| L3-12 | width 768, depth 6 | no gain | FAIL |
| L3-23 | ctxsep (Gemini fix) | +0.0250 vs +0.0277; shape fails | FAIL |
| L3-24 | SIREN w0 = 15 (Gemini fix) | shape fails, Denver -0.182 | FAIL |
| L3-25 | Denver `--fill-top` (mountain columns had lost 23 % of rows) | -0.1764 -> -0.1918: Denver is harder than measured | FINDING (fix) |
| L3-26 / L3-30 | Student-t noise and its clip | vertical corr 0.076 -> 0.109 (a shadowing bug broke the first runs) | FAIL |
| L3-29 | DI-gated trust blend | Denver -0.1918 -> +0.0099, but superadiabatic share 0.283 -> 0.474 | MIXED |
| L3-31 / 32 | calibration diagnostics | calibration adds the surface jumps and superadiabatic layers; Denver inversion error is the model's | FINDING |
| L3-33 | stack + shuffle | NM/TX +0.0278; Denver +0.0100, every band > 0 | KEPT |
| L3-34 / 36 | debias | alone Denver -0.1918 -> -0.0313; fails stacked and ruins RH coverage; without RH inside noise | MIXED |
| L3-35 | shuffle blocks on the real 9x9 grid (bug: assumed 29 longitudes) | fixed; c8 kept | KEPT |
| L3-37 | Sobol noise | -0.0002 over 3 seeds | MIXED (dropped) |
| L3-38 / 39 | train on all 24 hours | night -0.0072 -> +0.0274, day unchanged over 3 seeds | KEPT |
| L3-40 / 41 | Denver all-hours stack | night +0.0088 -> +0.0102, day inside tolerance | KEPT |
| L3-42 | NM/TX stack on all hours (base `l3_h_all24`) | adopted | KEPT |
| L3-43 | `fill_mask` loss | +0.0154 = +0.0154; may have been scored on filled truth (IL-143) | MIXED |
| L3-45 | day seed 0 | PASS | KEPT |
| Loop-3 cuts | clocks, clim inputs, context FiLM, terrain head, SAMOS target space, variogram loss, calibration transfer, ONNX, Pairformer trunk | cut by the user to keep only a few items | sidelined |

### B.2 Data-need runs D1-D7 (Nov 7)
| ID | What | Result | Verdict |
|---|---|---|---|
| D1-D4 | lattice thinning | 0.5 deg lattice loses nothing | FINDING |
| D5 | thin points and hours together (pts2hcyc16) | +0.0125 worse: thinnings compound | FAIL |
| D6 | start training at 2001 instead of 1991 | +0.0221 worse; skill still rises with years (13 yrs +0.0050, 23 +0.0221, 33 +0.0277) | FAIL -> keep 1991-2025, every hour |
| D7 | global store as a broad prior | broad prior only | FINDING |

### B.3 Bug fixes that changed numbers (Nov 5-8; full list in `docs/notes/Fixes-Concise.md`)
- **Leaks / windows:** P-19 station correction fitted on validation years; IL-76 validation and calibration windows overlapped (2021-23); P-9 changing validation noise at early stopping.
- **Model code:** `noise_t` clip shadowed a tensor and broke every Student-t model (L3-30); shuffle `cell_keys` assumed 29 longitudes (L3-35); Denver mountain columns dropped the top heights (L3-25).
- **Tool:** F-1 u/v evaluated twice; F-5 near-term ensemble skipped `liquid_rh`; F-6 nearest-grid snapping (stair steps) -> bilinear; F-21 w head fed site-shifted values; F-22 `to_site` missed the 10 m temperature; F-30 NaN validation could save an empty checkpoint.
- **Gemini review of `tempest_weather` (Nov 6-9):** copula `_cdf/_ppf` clamp made shear spikes (IL-129); `w` not updated after reordering (IL-133); Dryden N^2 31-45 % low aloft and boundary-layer floor leaking turbulence to 18 km (IL-130); pad node took 10 m values (IL-131); sp had zero spread in past/forecast modes (IL-134).
- **Gates:** the 0.0006 "within seed tolerance" rule was below the real seed noise of 0.0025 (IL-109) -> 3-seed paired tolerance; tail gates on too few events (IL-110); "skill > 0 vs climatology" too weak (IL-111).


---

## Period C: New_Plan kit, the AV/AU/N/SIGMA lines (Nov 8-14)

### C.1 Final-report items (FINAL_REPORT sections 10-12)
| What | Result | Verdict |
|---|---|---|
| c4w near-ground wind fix | skill +0.0013 to +0.0024 | KEPT |
| L21b lapse map | too-steep layers 33.8 % -> 23.6 % | KEPT |
| Gust law | gust CRPS 1.73 -> 0.61 | KEPT |
| ERA5 ground anchor | CRPS -3 to -11 % | KEPT |
| Serve all 24 hours | NM/TX +0.033 / +0.025 | KEPT |
| Replace the Denver model (local fit) | Denver -0.115 -> +0.017 | KEPT |
| ENSF2 near-term ensemble fix | CRPS -1.9 to -3.1 % | KEPT |
| Radar winds (near-term) | +31.3 % | KEPT |

### C.2 New_Plan section 9 (rows 1-120, the main idea table)
| ID | What | Result | Verdict |
|---|---|---|---|
| IL-207b | tropopause-coordinate shape (TCS) test | passes | KEPT |
| N1 | cross-fitted station correction | +0.0020 to +0.0026 | KEPT |
| AU-1 | fair (leak-free) baseline | headline +0.032 -> +0.019: the old number was flattered | FINDING |
| SIGMA | spread scaling by lead | passes | KEPT (opt-in) |
| AV6, AV7, AV16/35, AV31, AV34 | assorted calibration / input items | pass | KEPT |
| AV36 | (near-term) | +7.37 % | KEPT (later out of the final port) |
| AV13 | switch item | +1.09 % (+1.28 % on the port) | KEPT |
| AV21 | Denver item | Denver -0.19 -> -0.0007, shape fails | MISS |
| C2, O1-O5, S1-S3, N4-N6 | other C/O/S/N lines | no gain or shape failure | KILL / MISS |
| AV1, AV5, AV9, AV11, AV15 (+ others) | other AV lines | no gain | KILL / MISS |

---

## Period D: UR/NOW/WD/W/S25/X lines, freeze and final test 2 (Nov 14-21)

### D.1 Calibration, nowcast and wind items
| ID | What | Result | Verdict |
|---|---|---|---|
| UR5 | (calibration change) | cov90 at 10 m moved | KILL |
| NOW1 | nowcast v1 | no gain | MISS |
| NOW2 | nowcast v2 | +8.3 / 8.5 / 8.2 / 7.0 % vs observe() | KEPT |
| UR4 | | | MISS |
| UR1 TAILCAL | tail calibration | year-to-year factor gap 0.38-0.995 | KILL |
| AV19 | Student-t stack | Denver +0.0189 | KEPT |
| WD1 | wind-direction / shear fix | missed its bar; taken in with a shear fix (10->50 m p50 115 -> 18.9) | KEPT (technicality) |
| UR9 | IL-207b seed 2 | TCS -0.102 | KEPT |
| UR3 | grid-to-point gap table | passes (a, b) | FINDING / KEPT |
| WD4 | v spread check | v too narrow | FINDING |
| UR6 / E4 | tropopause coordinate | no gain | KILL |
| UR8 | where the N1 gain comes from | cross-fitting: +0.0041 / +0.0047 over control | FINDING |
| UR2 stages 3-5 | | 0.2-0.8 %, under the 0.5 % bar | not kept |
| R1 | cov99 rescore | still about 0.98 | MISS |
| WD2 | calm-wind map | | MISS |
| WD6 / WD7 / WD8 | wind follow-ups | stopped / no fix | MISS |
| WD11 | | measured | FINDING |
| AV38 | | direction agrees, bar missed | MISS |
| UR10 / UR12 | | | KILL / MISS |
| UR14 | TCS + ELP | TCS helped, ELP hurt | MISS |
| SV stage 1 | | | MISS |
| VS library | | bar missed | MIXED (opt-in) |
| VS stage 2 | | | KILL |
| IT step 0 | | passes | KEPT |
| DP tower replay | tower data at 50-150 m | CRPS -48.9 % | KEPT |
| MF | | blocked | not run |

### D.2 Vertical structure, time coherence, radar (sections 22-23, E3)
| ID | What | Result | Verdict |
|---|---|---|---|
| 22.V6 | GRAM-like stand-in vs the tool | stand-in far worse (vertical-corr error 0.149 vs 0.056) | FINDING |
| 22.V0 | what fixes vertical structure | the shuffle is the main fix (-0.047) | FINDING |
| 22.V1 | | | MISS |
| 22.V5 | copula | best of section 22 (error 0.044), missed one limit | MISS |
| 23.T3 | time coherence | lag-1 0.81 vs observed 0.96; nugget fix passes at MAF, not HDX | MISS |
| 16-day extension | forecast to 16 days | skill at 8-9 d too low | STOP |
| E3 | radar pairs | CRPS -28.8 % at 1 h, coverage fails; widened B2 passes at 1-2 h only | MISS (later OUT) |
| WD10 | | blocked | not run |
| W2 | u,v copula | Ri<1 aloft fails | MISS |
| W3 | | | KILL |
| W1 / W5 / W6 | shear stretch | 1-5 km p99 spill | MISS |
| 26.1 | reruns of old verdicts | old verdicts stand | FINDING |
| 26.2 | copula + stretch combined | | MISS |
| X2 | pooled tail table | | KILL |
| 27.5 | | | MISS |
| X1 | locked copula | | MISS |
| X5 | | | KILL |

### D.3 S25 generator rebuild attempts
| ID | What | Result | Verdict |
|---|---|---|---|
| GF2 | optimizer change | | KILL |
| GF1 | loss mix | | KILL |
| GT2 | token pool | -0.032 | KILL |
| GF3 | rectified flow | | KILL |
| H1 | prior input | | KILL (H4 not run) |
| UR15 | third period 2023-24 | gate passes; SIGMA holds | KEPT |
| UR13 / AV24 | | | MISS |

### D.4 Section 28.3 stack and the X4 line (what became the final model)
| ID | What | Result | Verdict |
|---|---|---|---|
| N1C4W | N1 + c4w | shape fails | KILL |
| AV34S25, AV19S25 | AV items on S25 | | KILL |
| X4S25 | X4 on S25 | Denver +0.154, shape fails | KILL |
| X4B, X4C | variants | | KILL |
| X4R | | preclip +0.000503 | MISS |
| **X4ER (k = 3)** | | **Denver +0.142 / +0.146, NM/TX 0** | **KEPT: final model** |
| AV35 re-check | | passes | KEPT |

### D.5 Section 28.11 ports into the final build
- **IN:** WD1 (fixed), O3 launch_week, AV13 switch (+1.28 %), RA 1a real_air, DP tower, NOW2, ENSF2.
- **OUT:** AV36 / AV12, E3, SIGMA d8-10, G2-2 (its port rerun failed).
- **Audits:** Gemini (15 real bugs fixed) and a second audit (about 30 fixes); 547 tests passed.

### D.6 Freeze and final test 2 (2026H2)
- **Freeze 28.5:** 2026-11-21 02:40, `assets_final_2026h2` (X4-R e, ENSF2, WD1 ur5).
- **Run 1 "horrible":** three pipeline mistakes, none of them the model. Fixed and rerun.
- **Run 2: MISS.** skill15 +0.0288; on the same rows +0.0322 vs p2f +0.0324, so rule (a) failed by 0.0002. No band worse, coverage passes, +0.124 over the Gaussian, balloons +0.0266, cov90 0.904.
- **Per band vs ERA5:** u/v at 0-1 and 1-5 km improved (+0.006 / +0.013 / +0.006); u at 5-18 km worse (-0.010 / -0.017).
- **28.6 G0 prep:** holdout guard, statics, harmonic climatology, store check, bundle list, launch scripts; G2-G5 code built Nov 21.

---

## Period E: global extension on the supercomputer (Nov 22 - Dec 1)

| Stage | What | Result | Verdict |
|---|---|---|---|
| G1 | Denver as an unseen box | met only with a local fit (skill15 +0.0100, about 97 % of the gap closed) | MIXED |
| G2 | leave-one-box-out, 8 North American boxes | fails at all 8 (Hilo -0.8 to -1.3); Student-t most robust | FAIL (studt kept as G3 base) |
| G3 | continent: block CV + unseen IGRA | unseen stations pass (T -0.02 K, wind <= 0.12 m/s); block CV fails | MIXED |
| G3 v2 | add local-climatology inputs | wins all 5 folds (fold 0: -0.17 -> -0.06) | KEPT |
| G4 v2 | Köppen / continent / kNNDM / rotate-longitude holdouts | fails; passes Köppen C, D, North America, Europe, kNNDM | FAIL |
| G4 v3 | drop raw lat/lon, add climatology surface inputs (after fixing an elevation leak in `clim_sp_off`) | better in every failing fold; rotate-longitude 0.259 -> 0; Antarctica -0.91 -> -0.56; gate still fails | KEPT (still FAIL on the gate) |
| Climatology blend | DI-gated blend toward the 2° table | bands below climatology 39 -> 19; mean skill 0.037 -> 0.075; Antarctic T 0-1 km -1.20 -> -0.004 | KEPT |
| Bias shift | | not run: signs differ by region, it cannot help | FINDING |
| G5 | INT8 ONNX bundle | 72.4 MB, 2.8 ms per 100 members, CRPS +0.003 % vs FP32 | KEPT |
| Runtime smoke | laptop vs cluster | matches | KEPT |
| Earth-GRAM 2016, global | 44 stations, 704 cases, 2024-25 | model u/v/T [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] vs GRAM [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld]; better at 35 of 44 stations; ties station climatology above 1 km, loses at 0-1 km (grid-ground height mismatch) | KEPT |
| Earth-GRAM, regional (EPZ/MAF, 800 cases) | | tool beats GRAM NCEP on CRPS by +4.4 / +1.5 / +14.5 % and on vertical-corr error ([GRAM value withheld] vs [GRAM value withheld]); not blind | FINDING |
| Global mode F (Dec 1) | HRES -> ERA5 MLP corrector, 0-10 days | all gates pass: vs bias-corrected HRES 7.6 / 6.9 / 8.8 % better at day 1, 15.5 / 18.8 / 14.8 % at day 10; balloons 4-12 % better; unseen sectors keep a median 91 % of skill; short-lead free troposphere slightly over-corrects vs balloons | KEPT (default outside NM/TX) |
| Site elevation | `elevation=` input | T CRPS 2.155 -> 2.054; Durban worse | KEPT (opt-in) |
| strat_v1 | balloon-trained extension 18-34 km | beats the old extension everywhere and GRAM in u; release gate fails (T 19-22 km cov90 0.793, inherits a +1.86 K warm 18 km bias) | MIXED (opt-in only) |
| G6 | final 2026 holdout | not run, by design | — |

Cost: about 10,400 of the 20,000 SU.

---

## Period F: local rebuild (V2 below 18 km), Dec 1-4

All on DEV 2022-23 (n = 1,056 cases) against `t1_base` unless noted; ±1 % is about seed noise (T40). Full entries in `REBUILD_LOCAL_EXPERIMENTS.md`.

### F.1 Post-processing on top of the model (E-series)
| ID | What | Result | Verdict |
|---|---|---|---|
| E1 | Schaake reorder (nothing fitted) | CRPS unchanged by construction; variograms, min T, jet max and 0-1 km shear all better (significant) | KEPT |
| E2 | isotonic PIT recalibration | coverage miss improved, but some cells worse | MIXED |
| E3 | mixture with station balloon climatology | weights fitted per var × band | KEPT (part of E4) |
| E4 | stacks | **mixture + Schaake**: 0 worse cells; confirmed once on 2024 | KEPT |
| E5 | Schaake with templates borrowed from another station | still helps (median donor 1,520 km away) | KEPT |
| E6 | E4 at sites with no balloon record | borrowed climatology mixture | MIXED |

### F.2 Generator training arms (T-series)
| ID | What | Result | Verdict |
|---|---|---|---|
| T1 | loss-term arms | `t1_derived03` picked as the base for later arms | KEPT (part) |
| T3 | low-rank level-correlated noise | no clear gain | FAIL |
| T6a | departure-bank target augmentation (balloon − ERA5 departures) | dose p07 adopted | KEPT |
| T6b, T16 | stronger doses / 2× inference | no gain | FAIL |
| T15 | earlier snapshots | none wins | FAIL |
| Diagnostic | spread check | model about 20 % under-dispersed | FINDING |
| T19 | 8,000 steps | best so far, worse nowhere (T 0-1 km -1.1 %) | KEPT |
| T20 / T20s | 8,000 steps + fully fair CRPS | new best (T 12-18 km -2.7 %), robust across seeds | KEPT |
| T21 | 12,000 steps | gains flatten | FAIL |
| T22 -> T24 | T departures ×1.4 (T24 scales anomalies only, keeps the cell mean) | calibration win | KEPT |
| T6f | T ×1.4 | mild win | KEPT |
| T1c | spectral CRPS along height | | MIXED |
| T23 | wind departure anomalies ×1.2 | | MIXED |
| T5 | 8 samples per row in the loss | every CRPS cell ties | FAIL |
| T26, T27, T29 / T29s | follow-ups | T29 confirmed by its seed twin | KEPT |
| T30 | 16 km cap on u, v | ties; tropics over-spread | FAIL |
| Finding | | 1-99 tail problem is mostly a sampling artifact; polar T bias is a 2022-23 anomaly | FINDING |
| T31 / T31s | | adopted as reference (calibration win) | KEPT |
| T32 | years <= 2021, block validation | ties T31: DEV early stopping was worth nothing; adopted as the clean setup | KEPT |
| T33 | wind ×1.3 | provisional | KEPT (provisional) |
| **T34** | **stratospheric vortex driver input** | **largest single gain of the T-series** (T 12-18 km -9.1 %) | **KEPT** |
| T34b | lagged vortex (usable at forecast time) | keeps about 77 % of the gain | KEPT |
| T36 | T34b vs Earth-GRAM 2016 on DEV | beats GRAM | FINDING |
| T37 | | neutral (22 of 23 cells tie) | FAIL |
| T35 | mode F vs emulated GRAM `UseForecast` (GFS-like mean + climatological spread) | mode F wins 48 of 48 cells | FINDING |
| T38 | sub-monthly vortex | 23 of 23 tie, T 12-18 km -2.7 %, polar bias better | KEPT |
| **T39** | **2024 confirmation, run once** | **beats Earth-GRAM 2016: 11 better, 12 ties, 0 losses** (T 0-1 km -14.5 %) | **KEPT** |
| T40 | seed pool | all tie; seed noise < 1 % | FAIL (FINDING: 1 % is the smallest effect worth chasing) |
| T18 | ballistic-wind loss | ties | FAIL |
| T42 | faster vortex input | ties; adopted as the running base | KEPT |
| T44 | tail-weighted CRPS scoring vs GRAM | ordinary cells beat GRAM by up to 12.6 %; low-level strong-wind tail still behind | FINDING |
| T41 | mode F with a log-score term | plateau at weight 0.6 | MIXED |
| T45 / T45b | strong-wind tail loss | small tail gain, costs grow faster (miss gate fails) | FAIL |
| T43a | daily AO / AAO input | 3 cells better, none worse | KEPT (base) |
| T43b | daily jet index | neutral | FAIL |
| T46 | wind departures faded near the ground | halves the 0-1 km tail gap | MIXED |
| T46b | full fade | fixes the tail, over-corrects the spread | FAIL |
| **T46c / T46d** | **half dose at the ground, seed-checked** | **adopted as the generator base** | **KEPT** |
| T47 | flow-dependent departures | 1-5 km tail gate fails | FAIL |
| T52 | GRAM 2024b's MERRA-2 climatology as a plain Gaussian ensemble | ties GRAM 2016 | FINDING |
| T54 / T55b | T46c vs Earth-GRAM 2024b (MERRA-2) | ties or wins every cell after the seed check; thinnest margin v 12-18 km | FINDING |

### F.3 Mode F (forecast) arms
| ID | What | Result | Verdict |
|---|---|---|---|
| T50 / T50b | wind tail at balloons | | MIXED |
| T49 / T57 | climatology prior as input | | KEPT (in T58) |
| **T58** | p300 + climatology + log score 0.3 | **production candidate** | **KEPT** |
| T57c | lead gate | small win | KEPT |
| **T56a / b** | fine-tune on IGRA balloon residuals | 0-1 km BSS > 0 at 0-6 d | **KEPT (site head)** |
| Finding | station balloon climatology | beats T46c and GRAM at 0-1 km | FINDING |

### F.4 Final T59 series and late items (Dec 3-4)
| ID | What | Result | Verdict |
|---|---|---|---|
| T54, T59a, T59a_long, T59c, T59d, T59e | | no gain | FAIL |
| T59h -> **T59j** | | adopted in turn | KEPT |
| T59i / T59k / T59l | | mixed / tie / no | MIXED / FAIL |
| T59n -> **T59p** | T bank ×1.7, smoothing σ 500 m | 0-1 km vs T43a -3.1 / -1.0 / -1.6 %; vs GRAM 2016 -6.3 / -5.8 / -14.5 %; miss .114 / .125 / .118 vs nominal .118 | **KEPT (current base)** |
| T59o, T59q, T59r | | no gain | FAIL |
| B5-lite | out-of-time check | wind passes, T inconclusive | MIXED |
| RH bench | | RH is the weakest variable; station climatology beats every model by 3-12 % | FINDING |
| T59s | RH dew-point-depression bank | fails; T59p stays | FAIL |
| EG26 | Earth-GRAM 2026 (Suite [GRAM value withheld].0) DEV bench | done | FINDING |
| H1b | true-Δz observation head | null | FAIL |
| H9a / H9b | CorrMonte-style time-correlated pairs | H9a works; H9b paused (memory) | MIXED |
| H10, SP1, F2, `chain=` | spectral scorer, speed parity, aux override, chained API | built | KEPT |
| H4a | | not run | — |
| Forensic audits 1-2 | 62 claims checked in run 1 | done | FINDING |
