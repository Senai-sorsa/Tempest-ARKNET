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
| Nov 6-8 | Loops 2-3: Denver transfer, all 24 hours, data-need runs | Stack + shuffle closes Denver ([removed]); all-hours training kept; keep 1991-2025, every hour |
| Nov 8-14 | New_Plan kit | c4w, lapse map, gust law, ERA5 anchor, N1 cross-fit, ENSF2, radar winds kept; fair baseline cut the headline from [removed] to [removed] |
| Nov 14-21 | UR/WD/W/S25/X4 lines, audits, freeze, final test 2 | Most lines KILL/MISS; X4ER became the final model; final test MISS by [removed] on rule (a), coverage PASS |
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

1. **Global mode F (HRES -> ERA5 corrector).** [removed] better than bias-corrected HRES at every lead, [removed] on real balloons, keeps ~[removed] of skill in unseen sectors. (E)
2. **Stratospheric vortex driver input (T34 -> T38).** Largest single gain of the rebuild: T 12-18 km -9.1 %, polar T bias fixed. (F)
3. **Fixing the vertical structure with the shuffle / Schaake reorder.** 22.V0 found the shuffle was the main fix ([removed]); E1/E4 Schaake improved variograms, min T, jet max and shear at no CRPS cost. (B, D, F)
4. **Local-climatology inputs and the climatology blend (G3 v2, G4 v3, blend).** Won all 5 G3 folds; rotate-longitude error [removed] -> 0; failing bands 39 -> 19. (E)
5. **Mixing in station balloon climatology (E3/E4, T56 site head).** Station climatology is the best thing at 0-1 km; mixing it in gave 0 worse cells. (F)
6. **Near-term data: radar winds ([removed]), DP tower (50-150 m CRPS [removed]), NOW2 ([removed]).** (C, D)
7. **Training on all 24 hours and on every year from 1991.** Night skill [removed]; dropping years always hurt (D6). (B, C)
8. **Stack + shuffle and the local Denver fit.** Denver [removed] / [removed]; X4ER Denver [removed]. (B, C, D)
9. **Fairer training targets: departure bank (T6a), fully fair CRPS (T20), 8,000 steps (T19), anomaly-only spread scaling (T24, T59p).** Each 1-3 %, robust across seeds. (F)
10. **Physics-shaped fixes near the ground: gust law (CRPS [removed]), lapse map, c4w, ERA5 ground anchor (-3 to [removed]), site elevation (T [removed]), wind fade at the ground (T46c).** (C, E, F)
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

## Periods A-E (before the Dec 1 rebuild)

Removed from this mirror: 2024+ test-year results (locked years). These periods used 2024-25 as development years and 2026 as the final test.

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
| **T39** | **2024 confirmation, run once** | [removed: test-year result] | |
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
| EG26 | Earth-GRAM 2026 (Suite 2.2.0) DEV bench | done | FINDING |
| H1b | true-Δz observation head | null | FAIL |
| H9a / H9b | CorrMonte-style time-correlated pairs | H9a works; H9b paused (memory) | MIXED |
| H10, SP1, F2, `chain=` | spectral scorer, speed parity, aux override, chained API | built | KEPT |
| H4a | | not run | — |
| Forensic audits 1-2 | 62 claims checked in run 1 | done | FINDING |
