# Tempest-ARKNET V4/V5 — One-Time Queue & Code Integration Brief (Pass 1: Zero-Download Core)

**Purpose:** One-time setup & integration pass on PC #1. You are implementing and queueing the **audited, zero-external-download V4/V5 core** (`B0-HYGIENE` + `B4-01` + `B1-01` + `B6-01` + `B2-01`) so the existing Main Queue Manager (`scripts/queue/dispatch.py`) picks them up cleanly. **Do not start a loop, do not run long GPU training, and do not enqueue `DEV 2022–23` auto-judge or external-data jobs (`B3-01`, `B5-01`) yet.**

---

## 1. Non-Negotiable Locks & Audit Corrections (Read Before Touching Code)

- **Temporal Split Lock (CRITICAL FIX vs. raw V4/V5 portfolio):**
  - Every S2 screen job evaluated on the `2019–21` choose set MUST train with **`--max-year 2018`** (NEVER `--max-year 2021`, which leaks `2019–21` into training!).
  - Reserve `--max-year 2021` strictly for the final one-shot `DEV 2022–23` judge retrain after the user manually reviews S2 screen winners. **Do NOT enqueue `v4_dev_2022_23_judge_once` automatically.**
  - Never touch `2024–26`, `data/raw/locked_2024_26`, `nexrad_nvw_t3`, `2025-11/12 ERA5`, `dl_gruan/*.nc`, or `s6_condition_eval.py`.
- **Pure Raw-First & Earth-GRAM Locks:** Pure raw output only (no `HIDES`, climatology blends, or inference sounding banks; `rh_spread = 1.0` default in `--raw`). Earth-GRAM strictly as ratios or W/T/L (zero absolute values). Zero personal names or local Windows paths in any file/commit.
- **Hardware & Accuracy-First Override:** Single **RTX 5070 12 GB** (`<= 10.0 GiB` peak VRAM). Multi-second inference and 200 MB–2 GB bundles are allowed.
- **Strict Zero-CFG Lock:** `cfg = 1.0` permanently (`w > 1.0` is falsified — breaks SSR and degrades `M_maxQ p99` by `+12.36%` and `Ri < 0.25` by `+31.9%`).
- **ASH-L Math Lock (Combining V4/V5 + PC #2 `W2-02`):** Use BOTH `|s| <= 7.5` clamp (`max|m| = 90.4021 K` at `delta = 0.1 K`, prevents FP32 overflow) **AND** the linear dry-static anchor closure (`lambda_j = asinh(C_j / sqrt(B_j^2 - A_j^2)) - atanh(A_j / B_j)`) + `U(-0.05, +0.05) K` truth dequantisation (prevents `-3.5 K` Jensen cold bias at 18 km). Keep a `chart_loss_weight = 0.0` tie test option.
- **Multi-Seed Rule S2/J2:** Every GPU screen uses **3 seeds (`101, 202, 303`)** with seed-1 futility stop (`d_1 >= 0`) and `m = 1000` evaluation (either via explicit dependent jobs `s101 -> s202, s303` or a `--seeds 101,202,303` flag in the train/eval wrapper). Never treat a single `--seed 101` run as an S2 verdict.
- **Concurrency Safety:** Check if `scripts/queue/dispatch.py` or Main is actively writing to `queue.jsonl`. Always back up `queue.jsonl -> queue.jsonl.bak_pre_v4` first. Never modify any `done` or `running` row. If Main holds a write lock, stage the validated JSONL additions in `data/kit/v3/agent_bridge/outbox/` and report clearly.
- **Multi-Parent Dependencies:** Write `queue.jsonl` entries directly (preserving full `depends_on` arrays) rather than using single-parent `enqueue.sh` calls that drop dependencies.

---

## 2. Step 1 — Implement `B0-HYGIENE` (`HYG-01..HYG-10`) & Shared Constants

Verify every `file:line` anchor against the live repo before editing:

1. **Create `tempest/physics/constants.py`** (sole canonical SI source):
   - `CP = 1004.68`, `R_D = 287.058`, `R_V = 461.5`, `G0 = 9.80665`, `P0 = 100000.0`, `R_EARTH = 6371000.0`, `OMEGA = 7.2921159e-5`.
2. **`HYG-01` (`tempest_arknet/api.py:1115-1137`):** In `_t_steep_limit`, after clamping `T[:, b]` at `9.8 K/km`, re-integrate `ln(p)` bottom-up with double-`where` log-mean `T`, then recompute `rho = p / (R_D * T_v)` and speed of sound (assert EOS `< 1e-6`, hydro `< 1e-4`).
3. **`HYG-02` (`tempest/output/global_atmosphere.py:29,373-374`):** Default `rh_spread = 1.0` for `--raw` runs (`1.30` strictly opt-in).
4. **`HYG-03` (`tempest_arknet/rocketry.py:43-68`):** Forward `strat`, `shape`, `f1a` kwargs to `api._columns`; union `[10, 50, 100, 150, 200] m` AGL onto `alt_m`.
5. **`HYG-04` (`tempest/generator/train.py:1695-1721`):** Default `ema_warmup = True` (`d = min(0.999, (1+step)/(10+step))`) and `keep_last = False`.
6. **`HYG-05` (`tempest/generator/features.py:13-21`; `tempest/ingest/indices.py:3,10-15`):** Causal last-complete-season ONI (no future-month lookahead); 5-day lag on `vf50`; support drivers-drawn eval column (Q1).
7. **`HYG-06` (`tempest/output/site_shift.py:47-91`):** Default `t_below = "own"` (M1 member lapse from 10–500 m, replacing fixed `6.5 K/km` `-0.260 K` step artefact) and `sp_t = "column"`.
8. **`HYG-07` (`tempest_arknet/api.py:1237-1248`; `tempest/output/strat_ext.py:96`; `tempest/output/upper_f1a.py:114,153`):** Replace fixed `seed = 0` with `SeedSequence(SHA256(case_time_utc || lat_lon_hash || member_id || base_seed)[:16])`.
9. **`HYG-08` (`scripts/global/v3_flow_refiner.py:136-143`):** Define `tr` and `vi` unconditionally outside `if center:` to fix `UnboundLocalError`.
10. **`HYG-09` (`scripts/global/rebuild_exp.py:74-92`):** Compute and freeze `q10/q90` tail thresholds strictly on fit years (`<= 2018` screen / `<= 2021` DEV) with SHA-256 sidecar; add `m = 1000` scoring + Rule S2/J2 helper.
11. **`HYG-10` (`tempest/geo/clim_global.py:216-217`; `tempest/geo/tropo_clim.py:19-36,85-87`):** Enforce `--last-year 2018` (screen) / `2021` (DEV) when fitting `clim_2deg.npz` and `ztrop_clim` (never `2023`).

---

## 3. Step 2 — Implement Core V4 Modules (Zero External Downloads)

Implement each module cleanly behind opt-in CLI flags in `python3 -m tempest.generator.train` (leaving existing V3 behavior byte-identical when flags are off):

1. **`B4-01` Unified Log-Pressure Spine, Clamped Anchored ASH-L & AM-GM-Free MSIS (`tempest/physics/spine_hydro_ashl.py`, `tempest/output/upper_msis.py:64-82`):**
   - Log-pressure spine `Z_k = -ln(p_k / P0) in [0, 11.5]` (`L = 256`, `p_top = 1.013 Pa`, `z_geom_top = 82.06 km`).
   - Double-`where` log-mean-$T_v$ hydrostatic quadrature (`|dT| > 1e-4` guard, tie gradient `[0.5, 0.5]`, `W` FP32 `0.25 MiB`).
   - **Clamped Anchored ASH-L:** Linear anchors `{10 m, 200 m, 1, 3, 6, 9, 12, 15, 18, 24, 30, 40, 50, 64, 80 km}`, clamped fine increments `|s_k| <= 7.5` (`delta = 0.1 K`), exact closed-form `lambda_j = asinh(C_j / sqrt(B_j^2 - A_j^2)) - atanh(A_j / B_j)`, `U(-0.05, +0.05) K` truth dequantisation, and `--chart-loss-weight` (`0.0` tie test mode supported).
   - AM-GM-free `70–85 km` MSIS blend in `upper_msis.py:78`: blend `(T_v, p_s)` only, then hydrostatically integrate `p` and compute `rho = p / (R_D * T_v)` (eliminates `1.65%–9.03%` EOS break).
   - `AT-SM-CRPS` gravity-wave closure (`35–80.5 km`, `lambda_z in [1.5, 8.0] km` 1-D FFT band-pass).
2. **`B1-01` Composite Trajectory-Functional & Joint Proper Score (`tempest/generator/s25_losses.py:37-61,137-153,174-265`):**
   - `L_B101 = alpha_0 * fES_1/sqrt(D) + w_tf * fES_1(T_6dof) + w_gvs * fGVS_lin(p=0.5, k=16) + w_csig * CSig_MMD_KO_norm^2` (defaults `1.0, 0.25, 0.50, 0.25`).
   - `T_6dof`: differentiable radial wind drift (`m`), Max-Q bending moment proxy (`kPa*deg`, `8–16 km`), hydrostatic apogee density integral (`kg/m^2`).
   - Linear-time `O(M|E|)` fair banded graph VS (`k = 16` log-spaced vertical lags + same-level cross-var edges, `fair = True`).
   - Cosine-normalized FP32/FP64 Király–Oberhauser dyadic CSig-MMD (`W=4, L_w=11` for `L=44`; `W=8, L_w=32` for `L=256`; BF16 autocast disabled; bounded `[0, 2]`).
   - Keep `twES` strictly diagnostic-only using fit-year frozen `q90`.
3. **`B6-01` Coupled State, `HeteroFiLM1D`, `Ri`-Shear & Joseph Kalman SDA (`tempest/generator/film_sa07.py`, `tempest/generator/coupled_simformer_sda.py`, `tempest/output/global_atmosphere.py:368-382`):**
   - Shared `HeteroFiLM1D` modulating scale & shift (`exp(clip(W_s c, -1.5, 1.5))`) across 7 climate drivers (`year, oni, wwv, qbo30, qbo50, vf50, eesc`) + continuous latency `tau = log(1 + dt_h)` + Simformer structured dropout.
   - `Ri`-aware shear variance: `Var(dU/dz) = (0.4 * stop_gradient(max(N^2, 0)) + 4e-5) * s_theta`.
   - Latitude-damped thermal wind: `w_lat(phi) = f(phi) / sqrt(f(phi)^2 + f_ref^2)` (`f_ref = 2*OMEGA*sin(15 deg)`).
   - Exact Joseph-form observation-space Kalman SDA (`P_post = (I - K H) P (I - K H)^T + K R K^T`) preserving `top_var_ratio = 1.0` above partial-`H` DOLILU soundings.
4. **`B2-01` 1-D Anti-Aliased CNO-U-Net + Tempered Haar Student-$t$ + ERDM (`tempest/generator/model.py:73-346`):**
   - 4-stage 1-D CNO-U-Net (`base_ch = 128`, `~5.05M` params, `GroupNorm(8, affine=False)`, 12-tap Hamming sinc low-pass cutoff `s/2.0001`).
   - Matérn-1/2 OU (`L_z = 2.5 km`) + orthonormal Haar DWT Student-$t$ (`nu = 3.75`, `max_mult = 20.0`, `25*tanh(t/25)`) on detail bands `j in {0, 1}`.
   - Normalized ERDM (`sigma_max = 341.565`, `sigma_min = 0.002`, `rho = -10.0`), 20-step Heun sampler, **strict `cfg = 1.0`** lock, shared `HeteroFiLM1D`.
5. **Create `tests/test_v4v5_invariants.py`** verifying all 10 invariants (`INV-01..INV-10`: `log_mean_T` tie gradient `[0.5, 0.5]`, clamped anchored ASH-L overflow/round-trip, KO CSig-MMD PSD & `[0, 2]` bound, linear `fGVS` exact match to U-stat, `cfg == 1.0`, Haar Student-$t$ `<= 25.0` cap, canonical constants, Joseph SDA `top_var_ratio == 1.0`, peak VRAM `<= 10.0 GiB`).

---

## 4. Step 3 — Queue Surgery & Appending Pass-1 Jobs (`queue.jsonl`)

1. **Back up `queue.jsonl`** (`cp queue.jsonl queue.jsonl.bak_pre_v4`).
2. **Prune only still-`queued` redundant/low-ceiling V3 rows** (`mr.84` dose ladders, `mr.37` `q7_stkC_*`, `mr.42` `base16k`, `mr.39` `q7_lw25_*`, `mr.40` `q7_wv20_*`, `mr.35` `q7_v10tie_*`/`q7_v03_*`; never touch `done`, `running`, or kept jobs `mr.30/31/32/33/35-v10/50/54/14/17/s1.146`).
3. **Create `configs/v4/{b4_01,b1_01,b6_01,b2_01,stack_core_s2}.toml`** with balanced data-loss weights (`b1 = 1.0`, `b4 = 0.05`, `b6 = 0.85`).
4. **Append Pass-1 S2 Screen Jobs directly to `queue.jsonl`** (exact live schema, **all S2 screens use `--max-year 2018`**, 3 seeds `101, 202, 303` with seed-1 futility stop, `m = 1000` eval):
   - `v4_b0_hygiene_gate`: runs `pytest -q tests/test_v4v5_invariants.py` + `HYG-10` `clim_2deg_fit2018.npz` refit (`0.0 GPU-h`, `depends_on: []`).
   - `v4_b4_01_spine_ashl_s2` (`depends_on: ["v4_b0_hygiene_gate"]`, `--max-year 2018`, `--seeds 101,202,303`, first verifying `chart_loss_weight = 0.0` tie then `AT-SM-CRPS` + full ASH-L).
   - `v4_b1_01_joint_loss_s2` (`depends_on: ["v4_b0_hygiene_gate"]`, `--max-year 2018`, `--seeds 101,202,303`).
   - `v4_b6_01_coupled_kalman_s2` (`depends_on: ["v4_b4_01_spine_ashl_s2"]`, `--max-year 2018`, `--seeds 101,202,303`).
   - `v4_b2_01_cno_haart_s2` (`depends_on: ["v4_b0_hygiene_gate"]`, `--max-year 2018`, `--cfg 1.0`, `--seeds 101,202,303`).
   - `v4_stack_core_s2` (`depends_on: ["v4_b1_01_joint_loss_s2", "v4_b2_01_cno_haart_s2", "v4_b4_01_spine_ashl_s2", "v4_b6_01_coupled_kalman_s2"]`, `--max-year 2018`, `--seeds 101,202,303`, peak VRAM `<= 8.5 GiB`).
5. **Explicitly HOLD for Pass 2 (do NOT enqueue yet):** `v4_b3_01_obs_tok_{p1,full}` (needs COSMIC-2 GNSS-RO & MLS downloads), `v4_b5_01_raw{1,0}_cgls` (needs CGLS-LC100 & SatCLIP-L10 downloads), and `v4_dev_2022_23_judge_once` (manual user-go gate after S2 review).

---

## 5. Verification & Clean Exit (One-Time Worker)

1. Run `pytest -q` (both existing V3 suite and `tests/test_v4v5_invariants.py` must pass with 0 regressions).
2. Run a 1-step CPU/GPU smoke check of `python3 -m tempest.generator.train` on each new config (`--steps 1`) to prove zero import/CLI/shape crashes before Main touches them.
3. Validate `queue.jsonl` JSONL syntax, dependency DAG acyclicity, and `dispatch.py` dry-check.
4. Commit clean green state (if Main is paused) or stage in `data/kit/v3/agent_bridge/outbox/`, report exact files created/edited, jobs pruned/added, and `pytest` results, and **STOP cleanly — do not loop**.
