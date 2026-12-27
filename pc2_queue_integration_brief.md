# Tempest-ARKNET PC #2 Results — One-Time Queue & Code Integration Brief

**Purpose:** One-time setup specification for an integration agent on PC #1. Your job is to wire the verified PC #2 breakthroughs into the live repo, test them, prune the remaining redundant queued jobs, and append the new CPU/GPU jobs to `queue.jsonl` in the exact schema used by `scripts/queue/dispatch.py` so the existing Main Queue Manager picks them up automatically. **Do not start a loop and do not run long GPU training yourself.**

---

## 1. Non-Negotiable Locks & Coordination Rules

- **Split locks:** Fit `<= 2021` (screen `<= 2018`), choose `2019–21`, judge once on `DEV 2022–23`. Never touch `2024–26`, `data/raw/locked_2024_26`, `nexrad_nvw_t3`, `2025-11/12 ERA5`, `dl_gruan/*.nc`, or `s6_condition_eval.py`.
- **Pure raw-first rule:** Primary verdicts use pure raw generator output (no `HIDES`, climatology blends, or post-hoc crutches). Deterministic physical transforms (`ln P`, `ln rho`, `T_v`, fixed invertible charts) and train-split scalar/height-only normalization are allowed. Sounding bank at inference (`W1B-09`) is `NON_RAW_ABLATION_ONLY`.
- **Earth-GRAM rule:** Ratios or W/T/L only in any repo-facing text; never write absolute Earth-GRAM values.
- **Privacy:** Never write personal names or local Windows user paths into repo files, logs, or commits.
- **Hardware & accuracy override:** Accuracy > speed/size (multi-second inference and 200 MB–2 GB bundles allowed), within PC #1's single **RTX 5070 12 GB** training cap (`<= 10 GB` peak VRAM, `1–4 M` params until station-holdout gating is active).
- **Adopted Q1–Q10 rulings:** 3-column information ladder with drivers-drawn as Goal 1 headline (Q1); `vf50` 5-day latency or latency-as-input (Q2); ONI last complete season, no future look-ahead (Q3); ERA5 `t-9..t-5` launch-week tier only (Q4); day-of pad/balloon/hourly surface = launch-day mode only (Q5); smooth hemisphere sign + low-degree harmonics in slope path, judged on left-out stations (Q6); rank climate-mode candidates by ES, VS, trajectory-CRPS, and validity rates with a strict `<= 1%` per-level CRPS guard (Q8).
- **Queue concurrency safety:** Check whether `scripts/queue/dispatch.py` or Main is actively writing to `queue.jsonl` before editing it. Always save a timestamped backup (`queue.jsonl.bak_pre_pc2`) first. Never modify any `done` or `running` row. If Main is actively holding a write lock, stage the validated JSONL additions + pruning script in `data/kit/v3/agent_bridge/outbox/` and report that clearly.
- **Human-approval gates:** Do not run `TEMPEST_FINAL_GLOBAL=1`, `--confirm-test`, `G6`, final freeze, 2026 H2 test, Grace kit (`s1.64`, `e39d3c9`) edits, or `git push`/`merge`.

---

## 2. Step 1 — Queue Pruning (Free ~30.2 of 40.4 Queued GPU Hours)

Inspect live `queue.jsonl` and mark/remove ONLY rows that are still `queued` (never touch `done` or `running`) matching these PC #2 `W2-07` verdicts:

- **PRUNE (`COLLISION`, 109 jobs / 18.59 GPU h at snapshot `ee7419bc`):**
  - `mr.84` (72 jobs, `11.67 h`, e.g., `q7_step100_*` dose ladders)
  - `mr.37` (16 jobs, `3.54 h`, `q7_stkC_*`)
  - `mr.42` (11 jobs, `2.15 h`, `mr42_base16k_*`, `q7_base16k_*`)
  - `mr.35` tie subset (10 jobs, `1.23 h`, `q7_v10tie_*`)
- **PRUNE (`PRUNE_LOW_CEILING`, 82 jobs / 11.58 GPU h at snapshot `ee7419bc`):**
  - `mr.84` (44 jobs, `6.66 h`, e.g., `q7_step025_*`)
  - `mr.39` (16 jobs, `2.05 h`, `q7_lw25_*`)
  - `mr.40` (16 jobs, `2.05 h`, `q7_wv20_*`)
  - `mr.35` v03 subset (6 jobs, `0.82 h`, `q7_v03_*`)
- **KEEP (81 jobs / 10.2 GPU h — do not prune):**
  - `mr.32` (`q7_lso_c1_*`, `q7_c1c2_*`), `mr.35` `q7_v10_*`, `mr.33` (`mr33_siteT10_*`, `mr33_lw3_*`), `mr.30` (`q7_c1mask_*`), `s1.146` (`q7_pair_*`), `mr.31` (`q7_lso_c2_*`), `mr.50` (`sl03v3_*`, `mr50_launch`), `mr.17` (`pytest_mid/end`), `mr.14` (`mr14_scores`), `mr.54` (`mr54_v6_w3p0`).

*(If the user's USB/PC #2 dossier is available, exact per-job IDs are in `queue_updates/queue_collisions.jsonl`; otherwise match by `plan_row` and job ID prefixes above.)*

---

## 3. Step 2 — Code Fixes & Scorer Upgrades (Implement & Unit-Test Now)

Verify each anchor against the live repo before editing and add targeted unit tests so every queued job runs cleanly when Main reaches it:

1. **Fix `v3_flow_refiner.py:136-142`:** Fix `UnboundLocalError` when `center=False` (default).
2. **Fix `ONI` future-month look-ahead (`features.py:15-21`):** Use last complete season (no centred 3-month future look-ahead, Q3) and support `vf50` 5-day latency (Q2) behind clean config flags.
3. **Fix biased tail gates (`rebuild_exp.py:74-92`, `iss.13`) & add Rule S2/J2 + `m=1000` scoring:**
   - Compute `q10/q90` tail thresholds strictly from **fit-year (`<= 2018` screen / `<= 2021` DEV)** truth and freeze them—never from scored truth (28/113 historical FAILs were biased `tw`-only).
   - Add option to score with `m = 1,000` (or `10 x 100`) members to eliminate `~0.24%` member-sampling noise.
   - Add Rule S2/J2 verdict helper: `n >= 3` seeds (`n = 2` allowed for structure cells with `e* >= 5 sd`), futility stop if `d_1 >= 0`, S2 PASS if `d <= -2.0 * sd_cell / sqrt(n)`, J2 PASS on seed mean `d <= -1.645 * sd_DEV / sqrt(n)` (no per-seed veto), guard FAIL if any per-level CRPS cell worsens `> 1.0%` (Q8), plus multivariate (scaled 132-D ES + fair U-statistic cross-var VS `p = 0.5`), structure cells (SSR 13–18 km, T seesaw `T(3-9)` vs `T(13-17)`, low-level `v*-T`, `N^2 < 0`, 10–50 m in-range), and left-out-station (`lso`) cells.
4. **Implement M1 Zero-Training Member-Lapse Terrain Shift (`site_shift.py:47-73`, `rebuild_bench.py:359`, `global_atmosphere.py:458-460`):**
   - Behind a clean CLI/config flag (keeping existing default intact until scored), replace the fixed `6.5 K/km` extrapolation below 10 m with each member's own lapse rate:
     `T_site(h) = (1 - w(h)) * [T_m(h) - Gamma_m * dz] + w(h) * T_m(h + dz)`, tapering smoothly from `h1 = 300 m` to `h2 = 1500 m`.
   - Reason: 710/1,538 choose cases currently emit an identical `-0.260 K` 10–50 m step (causing ~93% of the 0–200 m T failure).
5. **Implement Phase 3 Trainer Flags (`train.py:1555-1604,1748-1754`):**
   - Flag to disable the `>= 11 km` taper splice (`level_k = base_k + w_k*(data_28 - base_28)`) and allow masked sonde targets to supervise all 44 levels (including T `> 1 km`, removing the `uvrhT1kdb` 1 km cap).
   - Flag/utility for EMA lag removal: `(EMA_4000 - 0.6064 * EMA_3500) / 0.3936` (and check `keep_last` on base training where ERA5 val monotonically worsens from step 1k -> 8k).
6. **Implement Phase 4 V4 Modules (Clean Opt-In Flags, `<= 10 GB` VRAM on RTX 5070):**
   - **T2 Joint-Identifying Loss:** Per-level trivariate ES + **structured** cross-variable slices (not uniform random slices, which equal ES × const) + **fair U-statistic VS (`p = 0.5`)** (not biased plug-in VS), trainable at `m = 2–3`.
   - **T3 ASH-L Consensus Chart (`W2-02`, closure `< 8e-13`):**
     - Linear dry-static anchors `sigma = T + Gamma * Z` (`Gamma = 9.768 K/km`) at `{10 m, 200 m, 1, 3, 6, 9, 12, 15, 18 km}` (+ `{24, 30, 40, 50, 64, 80 km}` full).
     - Fine increments inside slab `j` (`delta = 0.1 K`):
       `A_j = sum sinh(s_k)`, `B_j = sum cosh(s_k)`, `C_j = (sigma_{A_{j+1}} - sigma_{A_j}) / (2 * delta)`,
       `lambda_j = asinh(C_j / sqrt(B_j^2 - A_j^2)) - atanh(A_j / B_j)`,
       `D_k = 2 * delta * sinh(s_k + lambda_j)`, `sigma_{k+1} = sigma_k + D_k`, `T_k = sigma_k - Gamma * Z_k`.
     - Dequantise truth T with `U(-0.05, +0.05) K` before chart encoding (truth is 100% on a `0.1 K` lattice).
     - Support `chart_loss_weight = 0.0` for the mandatory tie test first.
     - Log-mean-T hypsometric pressure decode: `Delta ln P = -g_0 * Delta Z / (R_d * LM(T_v,k, T_v,k+1))` with geopotential `Z = R_E * z_msl / (R_E + z_msl)`.
   - **N-Scaled Shear Chart (`W2-03`):** `Var(dU) = (a * N^2 + b) * scale` with `stop_gradient(N)` and additive floor `b > 0`.

---

## 4. Step 3 — New Jobs to Append to `queue.jsonl` (Ordered by Priority)

Match the exact JSONL job schema and dependency format already used in `queue.jsonl`. Queue these in priority order so Main runs fast CPU wins first, then V3 fixes, then V4 breakthroughs:

1. **Batch A — Zero-Training CPU Jobs (Run First, 0 GPU h):**
   - `pc2_a1_m1_terrain_shift`: Re-sample 2019–21 choose set with M1 member-lapse terrain shift and score 0–200 m (target: out-of-range `49.5% -> 6–10%`, T ratio `1.036 -> 1.005–1.02`).
   - `pc2_a2_dr25dr20_rescore`: Re-score existing `dr25dr20` vs `dr25` arms on 11–18 km spread + fit-year `q10/q90` tail thresholds.
   - `pc2_a3_drivers_drawn_bench`: Add the drivers-drawn Goal 1 headline column (Q1) on current champion.
   - `pc2_a4_split_half_m1000`: Split-half member-noise check + `m = 1,000` (or `10 x 100`) noise floor calibration.
2. **Batch B — High-ROI V3 Fixes (~4–6 GPU h, 3 Seeds under S2):**
   - `pc2_b1_dr20_nosplice_emafix_s{100,200,300}` (train -> bench -> S2 score): Re-open `dr.20` (u,v) + remove `>= 11 km` taper splice + full-column masked sonde supervision + EMA lag removal (target: 12–15 km wind spread `>= 0.94`, T seesaw `-0.09 -> ~-0.47`, attack `v 12–18 km` RAW-vs-2026 gap).
   - `pc2_b2_same_seed_aa` (~0.8 GPU h): Retrain `mr16_s100` ×2 same-seed to lock `sd_cell` for Rule S2/J2.
3. **Batch C — V4 Breakthroughs (Inside Freed ~24 GPU h, 3 Seeds under S2):**
   - `pc2_c1_t2_joint_loss_s{100,200,300}`: Trivariate per-level ES + structured cross-variable slices + fair U-statistic VS (`p = 0.5`), `m = 2–3` train, `m = 1,000` score (target: `v*-T` `+0.03 -> +0.31`, ES/VS win).
   - `pc2_c2_t3_ashl_w0_tie_s{100,200,300}`: ASH-L head with `chart_loss_weight = 0.0` (must tie all 12 CRPS cells over 3 seeds before enabling chart CRPS).
   - `pc2_c3_t3_ashl_plus_nshear_s{100,200,300}` (depends on `pc2_c2` pass): Enable dequantised chart CRPS + N-scaled shear (`stop_gradient(N)` + floor `b`) (target: `N^2 < 0` `1.76% -> <0.4%`, low-Ri excess reduced without hurting tails).

---

## 5. Dead Ends — Do Not Queue or Re-Implement

- Height warps / tropopause-relative axes (`sl.01`, `s1.43`, `cpab-warp`) — regressed T CRPS `-1.3%` to `-6.1%`.
- Hard per-draw `Ri` or stability projections — distorts calibration.
- `mr.84` dose ladders, batch 16k base, weight/checkpoint soups, `dr.37` loss-weight ties, `sig_weight`, domain-generalization losses (`WILDS`), or unrepaired Wave 1B charts (unanchored `asinh`, `exp` anchors, inference sounding banks).

---

## 6. Verification & Clean Exit (One-Time Worker)

1. Run `pytest -q` (confirm 0 regressions) and validate `queue.jsonl` with the repo's queue validator / `dispatch.py` dry-check.
2. Commit your clean, tested code and queue updates (if Main is paused and safe to write; otherwise stage cleanly in `data/kit/v3/agent_bridge/outbox/`).
3. Report: (a) exact jobs pruned vs. kept, (b) exact new jobs added to `queue.jsonl` and their order, (c) code/test changes verified by `pytest`, and (d) any item that needs Main restarted or human approval. **Then stop—do not loop or start GPU runs.**
