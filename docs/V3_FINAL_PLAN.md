# Tempest-ARKNET V3 final plan: the operating file (started 2026-12-16)

This is the file the work runs from. It joins three sources:

- `tempest_arknet_v3_master_plan.md`, with Pillars 1-5 and releases V3.0, V3.1 and V3.2.
- "Tempest-ARKNET V3 Atmospheric Methods", with tracks 1-7.
- `docs/plans/REBUILD_PLAN.md` (2026-12-01), the R-model design.

It supersedes REBUILD_PLAN.md where they differ. `docs/plans/V3_WORKPLAN.md` stays the row-by-row log of stage 1 items, with their pass rules and results.

Locks are unchanged. `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds them, together with the V3_WORKPLAN header:

- DEV 2022-23 only, and fit on data up to 2021.
- Never read 2026 data, locked_2024_26 or nexrad_nvw_t3.
- No holdout stations.
- Earth-GRAM numbers appear in repo files as ratios only.
- New options are opt-in. Defaults change only when DEV evidence supports the change, and each change has a test.

## 0. The goal

**One final Tempest model.** It runs from the ground to 80 km, joined to NRLMSIS above that. It must:

1. be at least as accurate as V2 everywhere V2 is scored;
2. beat Earth-GRAM 2026 in every manner on the gate in §5;
3. give more outputs than GRAM.

"Every manner" covers CRPS, coverage, profile shape (variogram), tails, trajectory and dispersion tools, species, and documentation.

## 1. Where we stand (2026-12-16)

The comparison in row 0op covers DEV and 2024/25, IGRA, 704 cases and 44 stations. All figures below are ratios.

**Where V2 wins**
- V2 beats both GRAM modes (NCEP and MERRA-2) in 10 of 12 climate cells.
- Its largest margins are u 0-1 km and T 0-1 km, which are GRAM's worst cells.
- GRAM is under-dispersed.

**Where V2 ties or loses**
- v at 5-18 km ties.
- Mode F wind beats GRAM-UF by 17-31 %.
- The served Mode F (modeF_v2_full since 0ot) beats GRAM-UF on T in 2024 ([GRAM value withheld] %); the old [GRAM value withheld] % loss was the earlier net. It is still under-dispersed at 24 h (cov90 ~[GRAM value withheld]). Post-hoc spread fixes failed (V3-15 0p2, V3-15b 0pl), so F-T24 moves to the rebuild (C1, in-model spread).

**V3 stage 1 is done:**
- Gravity, geodesy, frames and solar terms.
- The thermo and transport suite, plus trace gases.
- The MSIS splice above 80 km, and auxiliary-profile fairing.
- tau-DACI.
- The variogram score, VP-kriging and the bundle hash.
- iCE-vMFN and EnGMF observe=.
- The global gust law M1H.
- The GRAM 180-column OUTPUT.csv mirror.
- Mainstream defaults review: balloon_msis, RA28 turning on, M1H.
- The 4D corridor: anchors every 200 km, VP-kriged on MSL.
- Launch windows with a 57 h chain.
- Per-dimension chain tau (V3-21b-d, row 0pg): opt-in only. It passes on u v T, fails once RH is scored.
- Certification API `tempest_arknet.certify` (0ph): frozen code -> member map, q-alpha, subspace IS. Gate failed (p99 fidelity 5.8 %, IS variance reduction < 5), so 3-sigma loads use plain Monte Carlo on the frozen map.
- Pointwise vs block calibration (0pi): a frozen pointwise transfer costs ~0.8 % CRPS, so the rebuild needs C1 in the model.
- Export determinism (0pj): static INT8 on MatMul only is deterministic and within 0.04 % CRPS of FP32. It is the rebuild export (C11).
- Per-variable perturbation scale (T-1 / A9, 0pk): opt-in `scale={"wind": 1.5, ...}`.

The remaining gaps vs GRAM (the A-list in REBUILD_PLAN §[GRAM value withheld]), and their status now:

| Gap | Now | Closed by |
|---|---|---|
| A1 altitude to 80 km | balloon_msis extension: std76/MSIS shape above 18 km, not learned | R-model 0-80 km core (§3) |
| A2 v variogram [GRAM value withheld] % | open | structured noise: level-correlated / EOF head + variogram loss (§[GRAM value withheld], E3) |
| A3 tropopause T +9.9 % | open | 250 m grid to 20 km + cold-point loss term (§3.2, E5) |
| A4 0-1 km shear +2.9 % | open (V3-10 LW blend FAIL) | winds re-read at site elevation + boundary-layer state (E7) |
| A5 jet max +2.9 % tie | open | same root as A2 |
| A6 station clim at 0-1 km winds | open | post-hoc station mean / spread corrections FAIL (0pm, 0pn: 6 variants); gap is regional (S mid u, N mid u/v, N polar u, S polar v, tropics v) -> rebuild: site / terrain inputs + in-model random effect (C9) |
| A7 trajectory mode | **closed**: `Corridor`, `gram_trajectory` (0pd-0pe) | - |
| A8 species | **closed** to 80 km by the trace-gas table + MSIS; O3 / H2O learned in R-model | R-model channels |
| A9 dispersion knobs | done: `scale=` float or per-variable dict (0pk) | T-1 |
| A10 acceptance report | open | VALIDATION_REPORT.md at R6 |
| A11 unseen places (G4 FAIL) | open | site-elevation input + LMMNN / pooled random effects (E9) |
| A12 GRAM version | closed: 2016 runnable + 2026 credited | - |

## 2. Task board

### 2.1 Stage 1: running or open now (local, data <= 2 GB)

| Id | Item | State |
|---|---|---|
| E-series | pre-rebuild bench experiments (§4) | queued in order |

### 2.2 Data-gated, running downloads (restart if cut)

- **ERA5 model levels**: 1991-2023, every 5th year, 2 deg. Feeds V3-17 re-scoring and the R-model upper-level pilot.
- **ERA5 z anchors**: 1991-2023.
- **sshf gap 1991-97**: unlocks the sigma_w gust/turbulence law (D22).

### 2.3 Stage 2: parked

The list is in V3_WORKPLAN.md, "Stage 2". Truth pulls D7 / D8 / D22 global started 2026-12-16 (0pz). In short, every item needs more than 2 GB of data, the cluster, or a large restructure:

- the F1 18-80 km neural core;
- GEFS 31-member inputs;
- the 16-day Mode F retrain;
- JB2008 / HWM14;
- the FlightSIM benchmark;
- libtempest_ort;
- DFTO-NP, RDT-Curl-GMC, OAT, and trajectory-in-the-loop training.

The rebuild in §3 is where most of them land.

## 3. The full rebuild (R-model, final version)

### 3.1 What we keep (it works; don't re-learn it)

- An **engression residual generator**: noise, an MLP and members, trained with energy-score family losses. It beat GRAM in 10 of 12 cells, and the design has no sign of being the limit.
- **Block calibration** in its role as the calibrator, but not its form (see L1).
- The trained tools: the corridor, launch windows, EnGMF observe=, tau-DACI, the gust law, the GRAM mirror, the MSIS splice above 80 km, and the derived-quantity suite. All of them work on any generator that exposes `sample()` and the code chain.

### 3.2 Domain and grid

- **Heights**: 0-80 km in about 130 levels:
  - 50 m steps to 1 km;
  - 100 m to 3 km;
  - **250 m to 20 km**, which closes A3 by resolving the cold point;
  - 500 m to 30 km;
  - 1 km to 50 km;
  - 2 km to 80 km.
- Above 80 km, the existing MSIS cosine fairing over 70-85 km stays.
- **Horizontal**: global HEALPix 32 training points, plus the 44 IGRA station columns and the site-elevation input.
- **Variables per level** (0pv: + **w**, learned 0-20 km from the ERA5 w already in the store, E10; 20-80 km from the w + O3 model-level pull): u, v, T, RH (or q), plus **p** (learned, not derived from a standard atmosphere above 18 km), **O3** from 10 km up, and **H2O** above the tropopause. That adds 2 learned channels.
- Surface outputs: t2m, sp and rh2m, as now.
- **Derived at output time** per member (0pv: rho = p / (R_d Tv) and speed of sound = sqrt(gamma R T), fixed or variable gamma, stay derived, not learned: exact and consistent with T, p, q), using the existing suite: rho, theta, a, mu, N, Mw, the species number densities and gravity. With these, the output covers the full GRAM 180-column set from the model itself.

### 3.3 Architecture changes (each one has a bench test in §4 before it goes in)

| # | Change | Why (evidence) | Bench |
|---|---|---|---|
| C1 | **Pointwise in-model calibration** (monotone spline per height x variable x latitude band, applied per member) instead of the 199-member block calibration | V3-22: block calibration makes a member depend on the other members of the block, which breaks IS, frozen maps, and the 4D code chain bit-for-bit. Pointwise keeps each member a function of its own code | E1 / V3-23 |
| C2 | **Structured noise**: a low-rank vertical-EOF noise head (k ~ 16 modes per variable) plus free residual noise | A2/A5: v too smooth, wrong vertical correlation; R² of q-alpha on the code only ~0.6 (rough code map) | E3 |
| C3 | **Variogram (p = [GRAM value withheld]) + energy score** in the loss, weight tuned on bench | A2 directly; V3-08 shows the score is proper | E3 |
| C4 | **Cold-point / tropopause term**: CRPS on min-T 5-18 km and its height as extra targets | A3 | E5 |
| C5 | **Paired-time loss**: train on (t, t + dt) pairs with shared code rho(dt) per dimension, so the chain memory is learned, not fitted after | V3-21/21b: one tau does not fit all variables (u v T want 150 h slow dims; RH wants less) | E4 |
| C6 | **Paired-space loss** on anchor pairs (d = 200-1000 km) with code correlation c(d) | V3-20: corridor correlation is fitted after training today | E4 |
| C7 | **Conditioning inputs above 18 km**: QBO (30 / [GRAM value withheld] zonal-mean u), SAO, polar-vortex index, F10.7 / Ap, EESC, ENSO | needed for 20-80 km skill; GRAM uses MAP + MSIS climatology only | E6 (on the ERA5 ml pilot) |
| C8 | **Boundary layer state**: site elevation as a wind input too (A4), stability class from sshf | A4, A6 | E7 |
| C9 | **Pooled balloon correction**: a station / region random effect (LMMNN-style), shrunk to 0 at unseen sites | A6, A11 | E8 / E9 |
| C10 | **K = 8 member heads, deliberately correlated by a shared trunk code**, or K = 1 with a bigger code | today the 4 heads are almost uncorrelated, and rows interleave over heads | E2 |
| C11 | **Deterministic export**: static QDQ INT8 on MatMul / Gemm only (last products in FP32), with a fixed per-batch behaviour test; inputs normalised inside the graph so FP16 becomes possible | V3-22: dynamic INT8 rows change with the batch; V3-24 (0pj): s8 det, CRPS |rel| 0.04 % | V3-24 done |

### 3.4 Data (cluster scratch, about 45-70 GB, the same list as REBUILD_PLAN §2.1)

- ERA5: 37 pressure levels and model levels to 0.01 hPa, plus O3, for 1979-2021 to fit and 2022-23 for DEV.
- Above 50 km: MERRA-2.
- Truth: GNSS-RO (5-40 km), MLS (O3, H2O, T to 90 km), SABER (T 20-100 km), and NDACC lidar (T 30-80 km).
- IGRA balloons, as now.
- Local pilot: the ERA5 ml pull now running, at 2 deg every 5th year, is enough to bench C7 and the 20-80 km head locally on a small model.

### 3.5 Stages

These are the REBUILD_PLAN stages, updated.

| Stage | What | Where | Gate |
|---|---|---|---|
| R0 | locks, baselines, data checks; GRAM 2016 every option | local | baselines frozen, written as ratios |
| R1 | store build (all levels, all inputs) | cluster CPU (user step) | store checksums + spot checks vs raw |
| R2 | 0-18 km rebuild on the 250 m grid with C1-C5, C8-C11 | GPU trial (~150 SU), then full | **no V2 cell worse (CI)**, A2-A5 each improved |
| R3 | 0-80 km model (C7, O3 / H2O channels) | GPU | 20-80 km T, wind CRPS beat balloon_msis and GRAM-equivalent vs GNSS-RO / MLS / SABER / lidar |
| R4 | calibration (pointwise), balloon correction (C9), tau-DACI for Mode F | local CPU | cov90 0.88-0.92 every height band |
| R5 | unseen places (G4) and the tools re-wired (corridor, windows, certify, observe) | local | G4 PASS; tool tests green |
| R6 | the §5 gate + VALIDATION_REPORT.md | local | §5 all rows |

Compute is the user's step. The user launches the cluster queue G1-G5. Everything before R1, and every E-series bench in §4, runs locally first.

## 4. Bench experiments before the rebuild (local, run now, in this order)

Each bench uses the existing store (0-18 km, 44 levels) or the ERA5 ml pilot. Most use a **mini model** of about 1/8 width, trained 2016-21 and scored on DEV 2022, on the GPU in at most about 2 h. The rule: a change goes into the R-model design only if it beats the mini baseline on DEV with CI < 0 and makes no cell worse. Otherwise tune it through 5-10 variants before closing it.

| E | Test | Pass rule |
|---|---|---|
| E0 | mini baseline (same recipe as bundle_v3, 1/8 width): reproduce V2 ranking vs station clim | mini within 5 % of bundle_v3 CRPS; ranking kept | **0po PASS** (width 192 vs 512: worst +0.6 %, no flips) |
| E1 / V3-23 | pointwise vs block calibration on bundle_v3 outputs (no retrain) | CRPS loss of pointwise <= 0.5 % every cell, cov90 within 0.02. **Done, FAIL (0pi)**: ~+0.8 %; C1 stays in the rebuild |
| E2 | heads: K = 4 independent vs shared-trunk vs K = 1 big code | energy score not worse; q-alpha code-map R² up | **0pq FAIL** for K = 1 (v +1 %, under-dispersed): K = 4 independent kept |
| E3 | EOF noise head + variogram loss (weights [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld]) | v variogram better CI < 0, CRPS not worse > [GRAM value withheld] % | **0qf PASS** (e3_lr8v03: low-rank smooth noise k 8 + fair variogram [GRAM value withheld], vario u [GRAM value withheld] % / v [GRAM value withheld] %, no cell worse; v01 / v03 / v10 alone FAIL): into the R-model design |
| E4 | paired-time / paired-space loss | launch-window memory err below V3-21b fit, corridor c(d) err below V3-20 fit | **0pr: no pairs in the current set (rows >= 25 h apart); moves into the rebuild build (partner sidecar)**; code ready: build_global --pair-share (0ps), train pair_weight (0pt) |
| E5 | tropopause targets + 250 m levels 8-20 km (IGRA truth, interpolated store) | min-T 5-18 km CRPS better CI < 0 |
| E6 | QBO / SAO / F10.7 conditioning on the ERA5 ml pilot (20-60 km head) | T / u CRPS 20-60 km better than unconditioned CI < 0 |
| E7 | winds re-read at site elevation + stability input | u 0-1 km shear CRPS better CI < 0 | **0pu**: elev_site already an input, BL clim inputs closed (I4c), sshf site-only; variant e7_st (10-100 m alpha / veer climatology) queued after E5 |
| E8 | pooled balloon random effect (fit stations only, shrinkage) | 0-1 km wind CRPS better at fit stations, not worse at others | **0pm FAIL** (post-hoc on gx22le); E8b variants **0pn FAIL** |
| E9 | unseen-place check of E8 (leave-region-out inside the fit set, no holdout stations) | no region below climatology | **0pm FAIL** (u 0-1 km +0.25 %) |
| E10 | **w (vertical wind) as a learned channel** 0-20 km on e0_mini, vs the V2 side head (tempest/output/whead.py): ERA5 w (13 levels, all 7,483 points) is already in data/raw/era5_global_extra, so no download | w CRPS better than the side head at every band, u v T RH CRPS within 0.5 %; else keep the side head conditioned on the sample | running (0pw: w sidecar built, side head re-fit cond_phys vs cond, DEV eval; learned channel moves to R2 since train.py's profile logic is 179-column) ; 20-80 km w + O3 from the era5_ml_wo3 pull (0pv) |
| E11 | **MERRA-2 18-76 km climatology + spread layer** (D6, fit days <= 2021; scripts/global/build_d6_clim.py) vs the shipped balloon_msis extension: T and wind CRPS on 2022-23 D6 days and on NDACC lidar T (D9, 30-76 km, <= 2023) | lidar T CRPS better than balloon_msis CI < 0 in 36-70 km, no 20-34 km cell worse | builder + tests done (0py); full build chained after the D6 pull (v3_d6_chain.sh, chain_d6.log); scorer next |
| V3-24 | export determinism | per-row bit-identical across batch sizes (FP32 / FP16); CRPS change < 0.1 %. **Done (0pj)**: static INT8 MatMul-only det + acc, FP16 blocked by raw-input overflow |

## 5. The gate: "beat Earth-GRAM in every manner"

This is REBUILD_PLAN §5, kept. It is fixed now and scored once, at R6. Every row is a ratio vs the best Earth-GRAM option per check, and every row must pass:

1. **CRPS**: u, v and T in each height band 0-1, 1-5, 5-18, 18-30, 30-50 and 50-80 km. Tempest must be better with CI < 0 or tie, in every cell. Above 18 km the truth is GNSS-RO, MLS, SABER or lidar.
2. **cov90**: [GRAM value withheld]-[GRAM value withheld] in every band, where GRAM is under-dispersed.
3. **Variogram**: u and v better than GRAM (closes A2).
4. **Tropopause min-T** better (A3). **Jet maximum** better (A5).
5. **0-1 km shear** better (A4). Beat station climatology at 0-1 km winds (A6).
6. **Unseen regions**: no region below climatology (A11).
7. **Mode F**: T and wind beat GRAM-UF at every lead to 240 h (fixes F-T24).
8. **Tools**: trajectory/corridor, dispersion knobs and species. The GRAM 180-column output must be complete.
9. **V2 parity**: no V2 DEV cell worse than bundle_v3 with CI > 0.
10. **Report**: VALIDATION_REPORT.md is written, with every failure listed.

## 6. Lessons carried into the rebuild

- **L1**: the block calibration ties members together. Use pointwise calibration (C1).
- **L2**: dynamic INT8 is batch-dependent. Use a deterministic export (C11).
- **L3**: the 4 heads are almost uncorrelated, and rows interleave over heads. Design the heads on purpose (C10).
- **L4**: memory differs per variable. u, v and T want about 200 h on 29 of 32 slow code dims and 24 h on 3 fast dims (V3-21c), while RH memory is short and overshoots with that setting (V3-21d: no code-dim split passes on all four). Learn the memory instead (C5).
- **L5**: the corridor correlation is fitted after training. Train it in (C6).
- **L6**: the q-alpha code map is rough: R² is about 0.6 even with a 40-d quadratic. The rare-event gain from any smooth-surrogate IS is capped at roughly 10x. A smoother code map from C2 raises that cap.
- **L7**: the V3-10 low-level wind clim blend failed after 4 variants and a ceiling check. The 0-1 km fix has to come from the model inputs (C8, C9), not from post-blending.
- **L8**: naive gust refits fail, because METAR no-gust hours are censored. Any new surface-wind tail law must use censored likelihood.
- **L9**: raw inputs reach the graph unnormalised (cond column 10 is about 5e13), so an FP16 export overflows. Normalise inside the exported graph, or scale the columns before it (C11).
- **L10**: a frozen pointwise transfer fitted after training costs ~0.8 % CRPS, and pooling more reference blocks does not help (V3-23b). Calibration must be part of the model (C1).
- **L11**: static INT8 on every op costs +105 % CRPS. Quantise MatMul / Gemm only and keep the last products in FP32.

## 7. Operating rules for this file

- Each finished item gets a row in MASTER_PLAN §7, a section in REBUILD_LOCAL_EXPERIMENTS.md, its status here (§2), and a line in To-do-Concise.md.
- New rows take the next free id after the last one in MASTER_PLAN §7.
- After every check-in: commit by name, run a secret scan first, and add no attribution. Never commit data or models.
