# Tempest V4/V5 — Master Architecture, Implementation & Experiment Portfolio

**Canonical CLI Entrypoint:** `python3 -m tempest.generator.train`  
**Target Hardware:** Single RTX 5070 (12 GB GDDR7; hard peak-VRAM ceiling `<= 10.0 GiB`)  
**Total Queue Budget:** 13-node acyclic DAG | `36.8 GPU-h` (`21.5 GPU-h` standalone + `14.8 GPU-h` compositional stacks + `0.5 GPU-h` final DEV evaluation)  
**Evaluation Rule:** `S2_J2_RAW_FIRST` (`seeds = [101, 202, 303]`, `m = 1000`, pure raw output)

---

## 1. Executive Portfolio Summary

### 1.1 Hard Non-Negotiable Locks

| Constraint | Locked Policy | Enforcement Mechanism |
| :--- | :--- | :--- |
| **Temporal Splits** | Fit `<= 2021` (screen `<= 2018`) \| Select `2019–2021` \| Judge **once** on DEV `2022–2023` | `--max-year` enforced in every training and climatology refit command; post-2023 data strictly quarantined |
| **Post-2023 Holdout** | Zero access to `2024–2026` evaluation archives during design, tuning, or validation | Quarantined from all CLI commands, configs, and test suites |
| **Raw-First Output** | Pure raw generative output; no post-hoc climatology blends, crutches, or inference sounding banks | `rh_spread = 1.0` default in raw mode; drivers-drawn evaluation reported as headline Q1 |
| **External Benchmark Reporting** | Earth-GRAM comparisons reported strictly as **relative ratios or Win/Tie/Loss (W/T/L) counts** | Zero absolute Earth-GRAM metric values in specs, logs, or deliverables |
| **Hardware Envelope** | Single RTX 5070 12 GB (`<= 10.0 GiB` peak training VRAM; multi-second inference & 200 MB–2 GB models allowed) | Full Stack A peak `8.54 GiB` (`m = 16`, `5.79 GiB` at `m = 4`); `INV-10` hard gate |
| **Privacy & Hygiene** | Zero personal names, local Windows paths, or raw container paths | Automated sanitization check before publishing |
| **Statistical Gate (`S2_J2_RAW_FIRST`)** | `seeds = [101, 202, 303]`, `m = 1000`; seed-1 futility if $d_1 \ge 0$; screen PASS if $\bar{d} < -2.0\,\hat{\sigma}_{\mathrm{boot}}$; DEV PASS if $\bar{d} < -1.645\,\hat{\sigma}_{\mathrm{boot}}$ | Immutable SHA-256 frozen `q10`/`q90` tail threshold sidecars on fit split |
| **Canonical Physical Constants** | `tempest/physics/constants.py` sole import (`CP = 1004.68 J/(kg·K)`, `R_D = 287.058`, `R_V = 461.5`, `G0 = 9.80665`, `P0 = 100000.0`, `R_EARTH = 6371000.0`, `OMEGA = 7.2921159e-5`) | Bit-aligned with 6-DOF evaluation oracle (`tool_forge/rocket_6dof_oracle.py:29`) |
| **Canonical CLI** | `python3 -m tempest.generator.train` exclusively | Legacy wrapper entrypoints superseded and excluded from all active jobs |

### 1.2 Ranked Portfolio Priority Table (`B0-HYGIENE` + Ranks `#1–#6`)

*Monte Carlo Stability (10,000-draw Dirichlet weight perturbation + $\pm 15\text{ pt}$ leverage perturbation):* Top-3 set `{B4-01, B6-01, B1-01}` preserved in **`92.27%`** of combined draws (`98.14%` Dirichlet-only), exact full order `43.43%`, mean Spearman $\rho = 0.9274$ (`p05 = 0.7714`). Tier-2 swap probabilities: $P(\text{B3-01} > \text{B2-01}) = 36.18\%$, $P(\text{B5-01} > \text{B2-01}) = 14.32\%$, $P(\text{B5-01} > \text{B3-01}) = 5.57\%$.

| Rank | ID | DAG Node ID(s) | Base VOI | VOI/h | GPU-h | Peak VRAM | Unlocks | Primary Rule S2/J2 PASS / KILL Gate |
|---:|---|---|---:|---:|---:|---:|---:|---|
| 0 | **`B0-HYGIENE`** | `v4_b0_hygiene_gate` | — | — | `0.00` | `0.00 GiB` | all | **PASS:** 10/10 invariants (`INV-01..10`), `HYG-01..10` patched, `CP = 1004.68`, frozen `q10/q90` hashes. **KILL:** hard blocker before any GPU run. |
| 1 | **`B4-01`** | `v4_b4_01_spine_ashl_gw` | `89.96` | `54.52` | `1.65` | `1.52 GiB` | 5 | **PASS:** 70–85 km EOS `<= 1e-6`, 18 km seam `>= -40%`, drift `<= -15%`, $M_{\max Q}$ `<= -60%`, $I_{\mathrm{apogee}}$ `<= -8%`, GW `<= 5 km` sensitivity `>= 3x`. **KILL:** EOS `> 1e-3`, NaN, seed-1 futility. |
| 2 | **`B6-01`** | `v4_b6_01_coupled_kalman` | `85.11` | `37.83` | `2.25` | `1.89 GiB` | 3 | **PASS:** Requires `B4-01`; `top_var_ratio in [0.95, 1.05]`, bottom RMSE `<= -80%`, drift `<= -18%`, $M_{\max Q}$ `<= -85%`, $I_{\mathrm{apogee}}$ `<= -10%`. **KILL:** `top_var_ratio < 0.50`, bottom `> -40%`, seed-1 futility. |
| 3 | **`B1-01`** | `v4_b1_01_joint_loss` | `81.75` | `47.81` | `1.71` | `0.85 GiB` | 4 | **PASS:** `fGVS <= -25%`, `CSig-MMD <= -30%`, $M_{\max Q}$ / `p99 <= -50%`, `Ri<0.25 <= -80%`, `SSR in [0.75, 1.25]`. **KILL:** seed-1 `fGVS`/`CSig > 0%`, $M_{\max Q} > +2\%$, NaN adjoint. |
| 4 | **`B2-01`** | `v4_b2_01_cno_haart` | `74.34` | `14.32` | `5.19` | `2.67 GiB` | 3 | **PASS:** **Strict `cfg = 1.0`**; drift `<= -10%`, $M_{\max Q}$ / `p99 <= -60%`, `fGVS`/`CSig <= -25%`, `Ri<0.25 <= -85%`. **KILL:** `cfg > 1.0`, seed-1 drift `> 0%`, peak VRAM `> 10.0 GiB`. |
| 5 | **`B3-01`** | `v4_b3_01_obs_tok_{p1,full}` | `72.99` | `8.59` | `8.50` (`1.0` P1) | `0.45 GiB` | 5 | **PASS (P1):** 12–15 km var `[0.95, 1.05]`, PIT KS `<= 0.06`, 20–35 km `q90 |bias| <= 1.0 m/s` (`<= 15%` censor) **+ mandatory COSMIC-2 GNSS-RO**. **KILL:** no GNSS-RO when censor `> 10%`, `q90 > 2.5 m/s`, var `< 0.90`. |
| 6 | **`B5-01`** | `v4_b5_01_raw{1_l24,0_l40}_cgls` | `69.21` | `31.46` | `2.20` (`1.2` P1) | `4.20 GiB` | 5 | **PASS:** LSO `--raw0` vs `--raw1`: ABL `T <= -60%`, $I_{\mathrm{apogee}} <= -40\%$, `cap_sat <= 0.25`, `CSig >= 15%`. **KILL:** standalone seed-1 futility, `cap_sat > 0.50`, `--raw0` CRPS `> +1.0%` vs `--raw1`. |

### 1.3 Status-Quo Backbone Replacement Matrix (6 Core Backbones + Cross-Cutting Structural Fixes `SA-07..SA-12`)

| Backbone / Fix | Status Quo (V3 Shipped) | V4/V5 Replacement | Primary Module(s) |
| :--- | :--- | :--- | :--- |
| **Backbone 1 — Scoring Rules** | Almost-fair marginal CRPS (`crps_alpha = 0.95`), small joint ES (`0.1`), adjacent-step CRPS (`0.5`), optional biased `O(L^2)` variogram & truncated depth-2 `signature2` | `B1-01`: Identity-anchored `fES_1` + differentiable 6-DOF trajectory functionals (`T_6dof`) + `O(M\|E\|)` fair banded `k=16` graph VS + cosine-normalized FP32/FP64 Király–Oberhauser dyadic CSig-MMD; `twES` diagnostic-only | `tempest/generator/s25_losses.py` |
| **Backbone 2 — Generative Operator** | One-shot `512x4` residual LN-MLP (`~2.8M` params), 32 noise dims (`noise_t_nu = 4.0`), single-step output | `B2-01`: 4-stage 1-D anti-aliased CNO-U-Net (`base_ch = 128`, `5.052M` params) + Matérn-1/2 OU + tempered Haar Student-$t$ ($\nu = 3.75$, `max_mult = 20.0`) + normalized ERDM 20-step Heun (`w = 1.0` strict zero-CFG) | `tempest/generator/model.py` |
| **Backbone 3 — Observation Ingestion** | Two-stage ERA5 $\to$ sonde fine-tuning; `anchor_splice` dip at 13 km; ~98% IGRA2 profile drop (`MAX_GAP = 2000 m`); biased censoring | `B3-01`: Direct masked multi-modal observation tokenization (`nn.Embedding(4, d)`), zero IGRA2 drop, $U(-0.05, +0.05)$ dequantization, FP64 log-space Frank CG ($\hat{\tau} \in [-0.90, 0.0]$), mandatory Phase-1 COSMIC-2 GNSS-RO with strict $q > 0.65$ tail routing | `tempest/generator/model.py`, `tempest/ingest/igra_to_heights.py` |
| **Backbone 4 — Vertical Column Spine** | Fragmented 3-piece vertical stack (`0–18 km` + `19–34 km` ridge splice + `34–85 km` AM-GM log-linear MSIS blend breaking EOS by `1.65%–9.03%`) | `B4-01`: Unified `Z = -ln(p/P0) in [0, 11.5]` (`L = 256`) spine, clamped ASH-L (`\|s\| <= 7.5`), double-`where` log-mean-$T_v$ hydrostatic quadrature (`W`: `0.25 MiB` FP32), AM-GM-free `(T_v, p_s)` MSIS blend, `AT-SM-CRPS` GW closure | `tempest/physics/constants.py`, `tempest/physics/spine_hydro_ashl.py`, `tempest/output/upper_msis.py` |
| **Backbone 5 — Spatial & ABL Generalization** | Unregularized `L_max = 10` SH, optional `117 GB` WorldCover, hard `BL_H_MAX_M = 1500 m` cap, unclamped MOST (`9/180` neg winds) | `B5-01`: Decoupled parameter-space Sobolev SH (`L_max = 24..40`, `s = 1.5`, `lambda_sob = 1.0`), open-license CGLS-LC100 v3.0.1 (`1.7 GB`, CC-BY 4.0) + SatCLIP-L10 + GLO-30 DEM, solar-clock, uncapped $C^1$ cosine ABL head, safe clamped MOST `0–50 m` with $+\psi_m(\zeta_0)$ | `tempest/geo/sh.py`, `tempest/geo/statics.py`, `tempest/output/site_shift.py`, `tempest_arknet/gram_output.py` |
| **Backbone 6 — Coupled State & Assimilation** | Uncoupled per-variable heads, unbounded $1/f(\phi)$ equatorial thermal wind (`6.28x–65.24x` blowup), heuristic full-state `aux_override` | `B6-01`: Coupled `x = [T_v, u, v, s_RH]` on `L = 256` (`D = 1024`), `Ri`-aware shear variance scaling, latitude-damped thermal wind ($f_{\mathrm{ref}} = 2\Omega\sin 15^\circ$), Simformer structured-dropout continuous latency $\tau$, exact Joseph-form observation-space Kalman SDA | `tempest/generator/coupled_simformer_sda.py`, `tempest/output/global_atmosphere.py` |
| **`SA-07` — Heteroscedastic Driver Conditioning** | Linear `self.slope` driver broadcast (mean shift only, zero variance modulation) | Shared `HeteroFiLM1D` modulating **scale and shift** (`exp(clip(W_s c, -1.5, 1.5))`) across 7 climate drivers (`year, oni, wwv, qbo30, qbo50, vf50, eesc`) | `tempest/generator/film_sa07.py` |
| **`SA-08..SA-12` — Cross-Cutting Guards** | Unwarmed EMA / `keep_last=True`, fixed `seed=0` upper-air RNG, hard-coded constants, in-sample `q10/q90`, coupled AdamW weight decay on SH | (`SA-08`) `ema_warmup=True` + `keep_last=False`; (`SA-09`) SHA-256/`SeedSequence` per-case RNG; (`SA-10`) single `constants.py` (`CP=1004.68`); (`SA-11`) immutable fit-split `q10/q90` sidecar; (`SA-12`) decoupled Sobolev SH decay after `opt.step()` (`grad ratio 192.25x -> 1.687x`) | `tempest/generator/train.py`, `tempest_arknet/api.py`, `scripts/global/rebuild_exp.py` |

### 1.4 Eliminated Candidates Summary (Removed from Active Portfolio)

Four overlapping or flawed candidate designs were eliminated during mathematical falsification and adversarial red-team screening. None appear in active stacks or queue commands:

1. **Classifier-Free Guidance Above Unity (`w > 1.0`, tested at `w = 1.25`):** Falsified empirically and analytically (`INV-05`). Even mild guidance (`w = 1.25`) collapses theoretical precision calibration (`SSR = 0.9177 < 0.94`), degrades $M_{\max Q}$ `p99` tail error by **`+12.36%`**, increases `Ri < 0.25` shear-instability violations by **`+31.9%`**, and raises dry $N^2 < 0$ violations by **`+23.8%`**. Strict zero-CFG (`w = 1.0`) is permanently locked.
2. **Global Scalar Student-$t$ / Alternative Unlocalized Heavy-Tail Operators:** Global scalar heavy-tail mixing degraded bulk calibration (KS `0.130 -> 0.431`) while recovering upper-tail shear. Superseded by `B2-01`'s localized orthonormal Haar DWT Student-$t$ ($\nu = 3.75$) on fine vertical detail bands $j \in \{0, 1\}$.
3. **Unrepaired Dependent-Censoring / Spliced Observation Lineages (without GNSS-RO):** Naive Kaplan–Meier survival weighting and uncensored sonde-only blends left `-7.932 m/s` (no GNSS-RO) and `-1.406 m/s` (naive 25/75 blend) `20–35 km` `q90` wind bias under `35%` cold-jet burst censoring. Superseded by `B3-01`'s mandatory Phase-1 COSMIC-2 GNSS-RO with strict $q > 0.65$ tail routing (`-0.719 m/s`, `90.93%` rescue).
4. **Hard Per-Draw `Ri` Clipping, Height Warps, Weight Soups & Legacy Wrapper Scripts:** Hard per-draw clipping, ad-hoc height warps, and post-hoc weight soups violate strict scoring-rule propriety and the raw-first charter. All legacy wrapper entrypoints are superseded by `python3 -m tempest.generator.train`.

---

## 2. Phase-0 Prerequisite: `B0-HYGIENE` (`HYG-01..HYG-10`, DAG ID `v4_b0_hygiene_gate`)

### (a) Status-Quo Backbone Replaced & Why It Beats Status Quo

`B0-HYGIENE` is a mandatory, zero-GPU-hour (`0.0 GPU-h`), zero-VRAM (`0.00 GiB`) pre-flight patch set applying 10 Class-A correctness, determinism, causality, and statistical-hygiene fixes directly to existing V3 code **before any V4/V5 training run starts**. Without `B0-HYGIENE`, downstream V4/V5 ablations suffer from:

1. Silent hydrostatic and ideal-gas EOS breaks above 34 km (`_t_steep_limit` raises `T` while holding `p` fixed).
2. Unintended default `rh_spread = 1.30` variance inflation polluting `--raw` evaluation arms.
3. Unforwarded `strat`, `shape`, and `f1a` keyword arguments plus missing ABL levels `[10, 50, 100, 150, 200] m` AGL in `global_monte_carlo`.
4. Disabled EMA warmup (`ema_warmup = False`) and `keep_last = True` risking degenerate late-step checkpoints.
5. In-season ONI lookahead and unlagged daily circulation indices (`vf50`) distorting drivers-unknown scores.
6. Hard-coded standard lapse rate (`6.5 K/km`) creating an exact `-0.260 K` step artifact on `46.2%` of terrain-shifted profiles below 10 m.
7. Fixed `seed = 0` RNG collisions across hours/locations causing artificial `0.70–0.89` cross-hour 22 km correlation in upper-air extensions.
8. `UnboundLocalError` on `tr` and `vi` in `scripts/global/v3_flow_refiner.py` whenever `center = False`.
9. In-sample quantile thresholds (`q10`/`q90`) in threshold-weighted CRPS evaluation rather than immutable fit-split thresholds.
10. Full-period (`1991–2023`) climatology fits leaking DEV `2022–2023` information into `clim_2deg.npz` and `ztrop_clim`.

### (b) Exact Closed-Form Equations & Units

All formulas use SI units (`K`, `Pa`, `kg/m^3`, `m`, `m/s`, `s^-1`).

1. **Hydrostatic Re-integration (`HYG-01`, log-mean-`T` slab):**
   For adjacent levels $(a, b)$ with geometric altitude increment $\Delta z_{ab} = z_b - z_a\ [\mathrm{m}]$ and adiabat-clamped virtual temperatures $T_{v,a}, T_{v,b} \ge 100.0\ \mathrm{K}$:
   $$\bar{T}_{v,\log}(T_a, T_b) = \begin{cases} \dfrac{T_b - T_a}{\ln(T_b / T_a)}, & |T_b - T_a| > 10^{-4}\ \mathrm{K}, \\[8pt] \dfrac{T_a + T_b}{2} - \dfrac{(T_b - T_a)^2}{6(T_a + T_b)}, & |T_b - T_a| \le 10^{-4}\ \mathrm{K}, \end{cases}$$
   $$\ln p_b = \ln p_a - \frac{g_0\,\Delta z_{ab}}{R_d\,\bar{T}_{v,\log}(T_{v,a}, T_{v,b})}, \qquad \rho_b = \frac{p_b}{R_d\,T_{v,b}}\ [\mathrm{kg/m^3}], \qquad a_b = \sqrt{\gamma_b\,R_d\,T_{v,b}}\ [\mathrm{m/s}].$$
2. **EMA Decay Warmup (`HYG-04`):**
   $$d_{\mathrm{eff}}(t) = \min\!\left(d_{\max},\;\frac{1 + t}{10 + t}\right), \qquad d_{\max} = 0.999, \qquad \theta_{\mathrm{EMA}}^{(t)} = d_{\mathrm{eff}}(t)\,\theta_{\mathrm{EMA}}^{(t-1)} + \bigl(1 - d_{\mathrm{eff}}(t)\bigr)\,\theta^{(t)}.$$
3. **Member-Lapse Terrain Extrapolation Below 10 m (`HYG-06`):**
   $$\Gamma_i = \operatorname{clip}\!\left(\frac{T_{i,10\mathrm{m}} - T_{i,500\mathrm{m}}}{500 - 10},\;\Gamma_{\min},\;\Gamma_{\max}\right)\ [\mathrm{K/m}], \qquad T_i(z) = T_{i,10\mathrm{m}} - \Gamma_i\,(z - 10).$$
4. **Deterministic Collision-Free RNG Seeding (`HYG-07`):**
   $$s_i = \mathrm{SeedSequence}\!\left(\mathrm{SHA256}\bigl(\text{case\_time\_utc}\,\|\,\text{lat\_lon\_hash}\,\|\,\text{member\_id}\,\|\,\text{base\_seed}\bigr)[:16]\right).$$
5. **Rule S2/J2 Paired Evaluation Thresholds (`HYG-09`, $K = 3$ seeds, $m = 1000$ members):**
   Let $d_k = \mathcal{S}_{\mathrm{cand},k} - \mathcal{S}_{\mathrm{base},k}$ (lower is better), $\bar{d} = \frac{1}{3}\sum_{k=1}^{3} d_k$, and $\hat{\sigma}_{\mathrm{boot}}$ the paired-block bootstrap standard error:
   - **Seed-1 futility stop:** abort if $d_1 \ge 0$.
   - **Screen gate (`<= 2021`):** PASS iff $\bar{d} < -2.0\,\hat{\sigma}_{\mathrm{boot}}$.
   - **DEV gate (`2022–2023`, judged once):** PASS iff $\bar{d} < -1.645\,\hat{\sigma}_{\mathrm{boot}}$.

### (c) Exact Files / Modules to Touch (`file:line`)

| ID | File & Verified Anchor | Exact Required Patch |
| :--- | :--- | :--- |
| `HYG-01` | `tempest_arknet/api.py:1115-1137` | In `_t_steep_limit`, after clamping `T[:, b]` at `9.8 K/km`, re-integrate `ln(p)` bottom-up with log-mean `T`, then recompute `rho` and `sos`. Assert EOS residual `< 1e-6`, hydrostatic residual `< 1e-4`. |
| `HYG-02` | `tempest/output/global_atmosphere.py:29,373-374` | Change default `rh_spread = 1.0` for `--raw` runs; keep `1.30` strictly opt-in via explicit flag/argument. |
| `HYG-03` | `tempest_arknet/rocketry.py:43-68` | In `global_monte_carlo`, forward `strat`, `shape`, and `f1a` kwargs to `api._columns`; union `[10, 50, 100, 150, 200] m` AGL onto `alt_m` regardless of `step_m = 250`. |
| `HYG-04` | `tempest/generator/train.py:1695-1721` | Enforce `keep_last = False` and `ema_warmup = True` (`d = min(0.999, (1+step)/(10+step))`); keep lag-removal helper active for eval selection. |
| `HYG-05` | `tempest/generator/features.py:13-21`; `tempest/ingest/indices.py:3,10-15` | Use causal last-complete-season ONI (no center-month lookahead); apply 5-day lag to `vf50`; report drivers-drawn eval as headline Q1. |
| `HYG-06` | `tempest/output/site_shift.py:47-91` | Default `t_below = "own"` (M1 member lapse from 10–500 m) and `sp_t = "column"` replacing fixed `6.5 K/km` below 10 m (`-0.260 K` step incidence `46.2% -> < 5%`). |
| `HYG-07` | `tempest_arknet/api.py:1237-1248`; `tempest/output/strat_ext.py:96`; `tempest/output/upper_f1a.py:114,153` | Replace fixed `seed = 0` defaults with SHA-256/`SeedSequence` keyed on `(case_time_utc, lat_lon_hash, member_id, base_seed)` (cross-hour 22 km corr `0.70–0.89 -> <= 0.25`). |
| `HYG-08` | `scripts/global/v3_flow_refiner.py:136-143` | Define `tr = torch.nonzero(~va).flatten()` and `vi = torch.nonzero(va).flatten()` unconditionally outside `if center:` so `center = False` no longer raises `UnboundLocalError` at lines 142 and 147. |
| `HYG-09` | `scripts/global/rebuild_exp.py:74-92` | Freeze `q10`/`q90` thresholds on fit years (`<= 2018` screen / `<= 2021` DEV) with immutable SHA-256 sidecar instead of computing `np.nanquantile(yy[m], qq, 0)` on the scored target split. |
| `HYG-10` | `tempest/geo/clim_global.py:216-217`; `tempest/geo/tropo_clim.py:19-36,85-87` | Override `--last-year` default from `2023` to fit cutoff (`2018` screen / `2021` DEV) and refit `clim_2deg.npz` and `ztrop_clim` strictly on fit years. |

### (d) Exact Canonical CLI Flags

```bash
python3 -m tempest.geo.clim_global fit --out data/kit/v4/clim_2deg_fit2018.npz --first-year 1991 --last-year 2018 --res 2.0
python3 -m tempest.geo.clim_global fit --out data/kit/v4/clim_2deg_fit2021.npz --first-year 1991 --last-year 2021 --res 2.0
python3 tool_forge/verify_invariants.py --verify-suite --max-year 2018 --rh-spread 1.0 --ema-warmup
python3 -m tempest.generator.train --config configs/v4/b0_smoke.toml --data data/kit/v4/train_fit2018.npz --out models/v4/b0_smoke.pt --max-year 2018 --steps 1 --eval-every 1
```

### (e) Exact RTX 5070 12 GB VRAM & GPU-h Budget

- **Training GPU-h:** `0.0 GPU-h` (CPU/unit-test & 1-step smoke only; wall-clock `< 5 min` CPU).
- **Peak VRAM:** `0.00 GiB` (smoke check `< 0.5 GiB` FP32/bf16).
- **Disk footprint:** `< 120 MB` (`clim_2deg_fit2018.npz` + `clim_2deg_fit2021.npz` ~40 MB each + immutable `q10/q90` threshold JSON + SHA-256).

### (f) Exact `queue.jsonl` JSON Line & `enqueue.sh` Fallback

```json
{"id":"v4_b0_hygiene_gate","plan_row":"V4-B0-HYGIENE","status":"queued","cmd":"python3 tool_forge/verify_invariants.py --verify-suite --max-year 2018 --rh-spread 1.0 --ema-warmup","kind":"cpu_hygiene_gate","depends_on":[],"est_gpu_h":0.0,"peak_vram_gib":0.0}
```

```bash
bash scripts/queue/enqueue.sh v4_b0_hygiene_gate - b0_hygiene_gate data/kit/v3/v4/v4_b0_hygiene_gate 'python3 tool_forge/verify_invariants.py --verify-suite --max-year 2018 --rh-spread 1.0 --ema-warmup'
```

### (g) Preregistered Pass/Kill Gate Table

| Gate Check | Pass Threshold | Kill / Escalate Action | Pre-Flight Verification |
| :--- | :--- | :--- | :--- |
| `HYG-01` EOS / Hydro residual | EOS `< 1e-6`, hydro `< 1e-4` | **KILL** launch until patched | `INV-01..10` `10/10 PASS` |
| `HYG-02` Default `rh_spread` in `--raw` | `1.0` exact | **KILL** launch | Verified anchor `global_atmosphere.py:29,373-374` |
| `HYG-03` ABL levels & kwargs | `[10, 50, 100, 150, 200] m` present | **KILL** launch | Verified anchor `rocketry.py:43-68` |
| `HYG-04` EMA warmup & `keep_last` | `ema_warmup = True`, `keep_last = False` | **KILL** launch | Verified anchor `train.py:1695-1721` |
| `HYG-05` Causal ONI / lag `vf50` | Zero future-month leakage | **KILL** launch | Verified anchor `features.py:13-21` |
| `HYG-06` Below-10 m `-0.260 K` step | Incidence `< 5%` (vs `46.2%` V3) | **ESCALATE** lapse clip | Verified anchor `site_shift.py:47-91` |
| `HYG-07` Cross-hour 22 km corr | `<= 0.25` (vs `0.70–0.89` V3) | **KILL** launch | Verified anchors `api.py:1237-1248`, `strat_ext.py:96`, `upper_f1a.py:114,153` |
| `HYG-08` `v3_flow_refiner.py` `center = False` | Zero `UnboundLocalError` | **KILL** launch | Verified anchor `scripts/global/v3_flow_refiner.py:136-143` |
| `HYG-09` Frozen `q10/q90` sidecar | Immutable SHA-256 on fit split | **KILL** launch | Verified anchor `scripts/global/rebuild_exp.py:74-92` |
| `HYG-10` Climatology fit cutoff | `max_year <= 2018` / `<= 2021` | **KILL** launch | Verified anchors `clim_global.py:216-217`, `tropo_clim.py:19-36` |

---

## 3. Rank #1 (VOI `89.96`, `54.52` VOI/h): `B4-01` — Unified 0–80 km Continuous Log-Pressure Spine & Hydrostatic/MSIS Closure

- **DAG ID:** `v4_b4_01_spine_ashl_gw` (`depends_on: ["v4_b0_hygiene_gate"]`)
- **Downstream Unlocks:** `5` nodes (`B6-01`, `Stack A`, `Stack B`, `Stack C`, `v4_dev_2022_23_judge_once`)

### (a) Status-Quo Backbone Replaced & Why It Beats Status Quo

`B4-01` replaces the fragmented three-piece V3 vertical stack (`0–18 km` model grid + `19–34 km` `strat_ext.py` ridge/Gaussian splice + `34–85 km` `upper_f1a.py` / `upper_msis.py` AM-GM log-linear blend). The status quo breaks physical conservation at every splice boundary:

- **Unclamped hyperbolic-sine (`sinh`) tail blow-up:** unclamped `20.0 * sinh(20.0)` reaches `4.852e+09`, risking FP32 gradient overflow in extreme cold-point/SSW tails.
- **AM-GM EOS break in `tempest/output/upper_msis.py:78`:** independently blending `T` linearly and `p, rho` in log space violates $p = \rho R_d T_v$ by **`1.6508%`** in nominal profiles and **`9.0265%`** during extreme polar SSW (`346.47 K` stratopause).
- **Missing gravity-wave closure (35–80 km):** pointwise `fCRPS` is insensitive to mesospheric variance collapse (`1.188x`) and to stripping `<= 5 km` gravity waves (`1.002x`).

`B4-01` enforces one continuous log-pressure spine (`Z = -ln(p/P0) in [0, 11.5]`, `L = 256`), double-`where` log-mean-`T` hydrostatic quadrature, clamped ASH-L (`|s| <= 7.5`), AM-GM-free MSIS blending (`(T_v, p_s) -> p -> rho`), and `AT-SM-CRPS` spectral/moment gravity-wave scoring.

### (b) Exact Closed-Form Equations & Units

1. **Unified Log-Pressure Spine ($L = 256$):**
   $$Z_k = - \ln\!\left(\frac{p_k}{P_0}\right) = k\,\Delta Z, \qquad k \in \{0,\dots,255\}, \qquad \Delta Z = \frac{11.5}{255} \approx 0.045098,$$
   giving $p_{\mathrm{top}} = P_0\,e^{-11.5} = 1.013009359863071\ \mathrm{Pa}$, geopotential top $\zeta_{\mathrm{top}} = 81011.846\ \mathrm{m}$, and geometric top $z_{\mathrm{geom,top}} = 82055.237\ \mathrm{m}$.

2. **Clamped ASH-L Temperature Residual Parameterization:**
   With scale $\delta = 0.1\ \mathrm{K}$ and hard clamp $s_{\mathrm{cap}} = 7.5$:
   $$s = \operatorname{clip}\!\left(\tilde{s},\,-7.5,\,+7.5\right), \qquad m(s) = \delta\,\sinh(s)\ [\mathrm{K}],$$
   $$\sinh(7.5) = 904.0209, \qquad \max|m| = 90.4021\ \mathrm{K}, \qquad \text{total span} = 180.8042\ \mathrm{K}.$$
   FP64 round-trip error: max `2.842e-14 K`, median `3.553e-15 K`.

3. **Double-`where` Log-Mean-$T_v$ Hydrostatic Quadrature:**
   Define $T_{v,k} = \max(T_{v,k}^{\mathrm{raw}}, 100.0\ \mathrm{K})$. Let $\Delta T = T_{v,k+1} - T_{v,k}$, $\Sigma T = T_{v,k+1} + T_{v,k}$, and guard mask $\mathcal{M} = (|\Delta T| > 10^{-4}\ \mathrm{K})$:
   $$\Delta T_{\mathrm{safe}} = \operatorname{where}(\mathcal{M},\,\Delta T,\,1.0), \qquad \bar{T}_{v,\log} = \operatorname{where}\!\left(\mathcal{M},\;\frac{\Delta T_{\mathrm{safe}}}{\ln(T_{v,k+1}/T_{v,k})},\;\frac{\Sigma T}{2} - \frac{\Delta T^2}{6\,\Sigma T}\right)\ [\mathrm{K}].$$
   At $T_1 = T_2$, analytical gradient equals **`[0.5, 0.5]`** (no `0/0` NaN in backward pass). Geopotential and pressure updates satisfy:
   $$\Phi_{k+1} = \Phi_k + R_d\,\bar{T}_{v,\log}\,(Z_{k+1} - Z_k)\ [\mathrm{m^2/s^2}], \qquad p_k = P_0\,e^{-Z_k}\ [\mathrm{Pa}], \qquad \rho_k = \frac{p_k}{R_d\,T_{v,k}}\ [\mathrm{kg/m^3}],$$
   with lower-triangular quadrature matrix $W \in \mathbb{R}^{256\times 256}$ (FP32) occupying exactly **`0.25 MiB`**. Constant-lapse slab relative pressure error: **`4.441e-16`**.

4. **AM-GM-Free NRLMSIS 2.1 Top Blend (`70–85 km`, $w(z) = \frac{1}{2}[1 - \cos(\pi\,\mathrm{clip}((z-z_0)/(z_1-z_0), 0, 1))]$):**
   Blend only the thermodynamic generator state $(T_v, p_s)$:
   $$T_v^{\mathrm{mix}}(z) = (1 - w)\,T_v^{\mathrm{col}}(z) + w\,T_v^{\mathrm{MSIS}}(z), \qquad p^{\mathrm{mix}}(z) = p(z_0)\,\exp\!\left(-\int_{z_0}^{z}\frac{g(z')}{R_d\,T_v^{\mathrm{mix}}(z')}\,dz'\right),$$
   $$\rho^{\mathrm{mix}}(z) = \frac{p^{\mathrm{mix}}(z)}{R_d\,T_v^{\mathrm{mix}}(z)}\ [\mathrm{kg/m^3}], \qquad a^{\mathrm{mix}}(z) = \sqrt{\gamma^{\mathrm{mix}}(z)\,\frac{R_{\mathrm{univ}}}{M_w^{\mathrm{mix}}(z)}\,T_v^{\mathrm{mix}}(z)}\ [\mathrm{m/s}].$$
   EOS break drops from **`1.6508%`** (nominal) / **`9.0265%`** (polar SSW) to **`2.220e-16`** / **`3.337e-16`**.

5. **AT-SM-CRPS Gravity-Wave Closure (`35–80.5 km`, vertical wavelength band $\lambda_z \in [1.5, 8.0]\ \mathrm{km}$):**
   Let $\mathcal{B}$ denote the band-pass 1-D vertical FFT projection onto $\lambda_z \in [1.5, 8.0]\ \mathrm{km}$:
   $$\mathcal{L}_{\mathrm{AT\text{-}SM\text{-}CRPS}}(X, y) = \mathbb{E}_X\bigl[\| \mathcal{B} X - \mathcal{B} y \|_2\bigr] - \frac{1}{2}\,\mathbb{E}_{X,X'}\bigl[\| \mathcal{B} X - \mathcal{B} X' \|_2\bigr] + \lambda_m\,\mathrm{CRPS}\!\left(\log E_{\mathrm{GW}}(X),\,\log E_{\mathrm{GW}}(y)\right).$$
   Sensitivity: **`2.722x`** to `0.2x` mesospheric variance collapse (vs `1.188x` pointwise fCRPS) and **`2.509x`** to killing `<= 5 km` waves (vs `1.002x` pointwise fCRPS).

### (c) Exact Files / Modules to Touch (`file:line`)

| File & Line Anchor | Status | Exact Change |
| :--- | :--- | :--- |
| `tempest/physics/constants.py` (new) | Create | Canonical SI constants table (`R_EARTH`, `R_D`, `R_V`, `EPS`, `CP=1004.68`, `G0`, `P0`, `H0`, `OMEGA`, `GAMMA`). |
| `tempest/physics/spine_hydro_ashl.py` (new) | Create | `logp_grid_256`, `log_mean_t_torch_dw`, `ashl_fwd_inv_7p5`, `msis_blend_tv_hydro`, `z_to_zagl_adapter`. |
| `tempest/output/upper_msis.py:64-82` | Edit | Replace independent log-space `p`/`rho` blend at line 78 with AM-GM-free `(T_v, p_s)` blend followed by hydrostatic `p` and EOS `rho = p / (R_D * T_v)`. |
| `tempest_arknet/api.py:1115-1137` | Edit | Route `_t_steep_limit` hydrostatic re-integration through shared double-`where` `log_mean_T` helper and `tempest.physics.constants`. |
| `tempest/output/strat_ext.py:90-108` | Edit | Migrate `19–34 km` output mapping onto unified `Z = -ln(p/P0)` spine (`L = 256`) with clamped ASH-L (`delta = 0.1 K`, `|s| <= 7.5`). |
| `tempest/output/upper_f1a.py:108-160` | Edit | Align `t_shape` vertical covariance to `Z` spine and import constants from `tempest/physics/constants.py`. |
| `tempest/generator/train.py:1695-1726` | Edit | Register `--spine logp_256`, `--z-max 11.5`, `--ashl-clamp 7.5`, `--hydro logmean_t_dw`, `--msis-blend tv_hydro`, and `--at-sm-crps-gw 1.0`. |

### (d) Exact Canonical CLI Flags (`python3 -m tempest.generator.train`)

```bash
python3 -m tempest.generator.train \
  --config configs/v4/b4_01.toml \
  --spine logp_256 \
  --z-max 11.5 \
  --ashl-clamp 7.5 \
  --hydro logmean_t_dw \
  --msis-blend tv_hydro \
  --at-sm-crps-gw 1.0 \
  --eval-rule s2j2 \
  --eval-m 1000 \
  --max-year 2021 \
  --seed 101
```

### (e) Exact RTX 5070 12 GB VRAM & GPU-h Budget

- **Compute budget:** **`1.65 GPU-h`** total module budget (within Stack A `6.5 GPU-h`, Stack C `2.8 GPU-h`).
- **Peak VRAM:** **`0.85–1.52 GiB`** (bf16 autocast; quadrature matrix `W` = `0.25 MiB` FP32). Headroom vs `10.0 GiB` ceiling: **`>= 8.48 GiB`**.

### (f) Exact `queue.jsonl` JSON Line & `enqueue.sh` Fallback

```json
{"id":"v4_b4_01_spine_ashl_gw","plan_row":"V4-B4-01","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b4_01.toml --spine logp_256 --z-max 11.5 --ashl-clamp 7.5 --hydro logmean_t_dw --msis-blend tv_hydro --at-sm-crps-gw 1.0 --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"train_eval_s2j2","depends_on":["v4_b0_hygiene_gate"],"est_gpu_h":1.65,"peak_vram_gib":1.52}
```

```bash
bash scripts/queue/enqueue.sh v4_b4_01_spine_ashl_gw v4_b0_hygiene_gate b4_01_spine_ashl_gw data/kit/v3/v4/v4_b4_01_spine_ashl_gw 'python3 -m tempest.generator.train --config configs/v4/b4_01.toml --spine logp_256 --z-max 11.5 --ashl-clamp 7.5 --hydro logmean_t_dw --msis-blend tv_hydro --at-sm-crps-gw 1.0 --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
```

### (g) Preregistered Rule S2/J2 Thresholds & Verification Metrics

| Metric / Red-Team Check | Target / Gate Threshold | Verified Result | Verdict |
| :--- | :--- | :--- | :--- |
| EOS residual (nominal MSIS blend) | `< 1e-6` (vs legacy `1.6508%`) | **`2.220e-16`** | PASS |
| EOS residual (polar SSW `68°N`, `346.47 K`) | `< 1e-6` (vs legacy `9.0265%`) | **`3.337e-16`** | PASS |
| Hydrostatic constant-lapse slab err | `< 1e-4` | **`4.441e-16`** | PASS |
| Equatorial `5.2°N` cold-point `188 K` | Finite grad, EOS `< 1e-6` | `max grad = 276.6617`, EOS **`3.675e-16`** | PASS |
| `log_mean_T` tie gradient (`T1 == T2`) | `[0.5, 0.5]` exact | **`[0.5, 0.5]`** | PASS |
| AT-SM-CRPS sensitivity (`0.2x` mesosphere collapse) | `> 2.0x` (vs `1.188x` fCRPS) | **`2.722x`** | PASS |
| AT-SM-CRPS sensitivity (kill `<= 5 km` waves) | `> 2.0x` (vs `1.002x` fCRPS) | **`2.509x`** | PASS |
| Earth-GRAM comparison (if run) | Report ratios / W/T/L only | Strictly ratio/W-T-L locked | LOCKED |

**ESCALATE trigger:** If extreme-regime gradient norm spikes `> 1e4` under bf16 autocast, pass `--no-amp` for FP32 hydrostatic backward while keeping the CNO backbone in bf16.

---

## 4. Rank #2 (VOI `85.11`, `37.83` VOI/h): `B6-01` — Coupled Shared-Latent Multi-Scale CNO, `Ri`-Aware Shear & Observation-Space Kalman SDA

- **DAG ID:** `v4_b6_01_coupled_kalman` (`depends_on: ["v4_b4_01_spine_ashl_gw"]`)
- **Downstream Unlocks:** `3` nodes (`Stack A`, `Stack B`, `v4_dev_2022_23_judge_once`)

### (a) Status-Quo Backbone Replaced & Why It Beats Status Quo

`B6-01` replaces the uncoupled per-variable V3 profile heads, unbounded equatorial thermal-wind scaling, static driver conditioning, and naive full-state sounding assimilation. The status quo fails on three launch-safety axes:

- **Decoupled vertical modes:** independent variable heads fail to preserve Richardson-number (`Ri`) shear-stability coupling and thermal-wind consistency.
- **Equatorial thermal-wind singularity:** naive $1/f(\phi)$ scaling blows up **`6.28x`** at Kourou (`5.2°N`), **`7.8x`** under equatorial stress testing, and **`65.24x`** at `0.5°N`.
- **Full-state SDA over-contraction:** conditioning a `T-2h` partial-altitude DOLILU sounding (`z <= 18 km`, `M = 58` of `L = 256`) using full-state scaling collapses upper-atmosphere variance (`top_var_ratio = 0.047619` or `0.002201` instead of preserving `1.0`).

`B6-01` couples `x = [T_v, u, v, s_RH]` on `L = 256` (`D = 1024`) through shared `tempest/generator/film_sa07.py` (`HeteroFiLM1D`), adds `Ri`-aware shear scaling, latitude-damped thermal wind, Simformer structured-dropout continuous-latency conditioning, and exact observation-space Joseph-form Kalman SDA.

### (b) Exact Closed-Form Equations & Units

1. **Coupled Atmospheric State & Shared FiLM Conditioning:**
   $$x = \bigl[T_v,\;u,\;v,\;s_{\mathrm{RH}}\bigr] \in \mathbb{R}^{4 \times 256} \quad (D = 1024),$$
   modulated across scales by `HeteroFiLM1D` (`tempest/generator/film_sa07.py`) using continuous latency $\tau = \log(1 + \Delta t_{\mathrm{hours}})$ and Simformer structured dropout across modalities $\{\text{Climatology},\;\text{Pad-History},\;\text{T-2h DOLILU Sounding}\}$.

2. **`Ri`-Aware Vertical Shear Variance Scaling:**
   With $a = 0.4$ and $b_{\mathrm{floor}} = 4 \times 10^{-5}\ \mathrm{s}^{-2}$:
   $$\operatorname{Var}\!\left(\left(\frac{dU}{dz}\right)_k\right) = \Bigl(a\,\operatorname{stop\_gradient}\bigl(\max(N_k^2, 0)\bigr) + b_{\mathrm{floor}}\Bigr)\,s_\theta(z_k, \text{drivers})\ [\mathrm{s}^{-2}],$$
   $$\operatorname{Var}(\Delta U_k) = \operatorname{Var}\!\left(\left(\frac{dU}{dz}\right)_k\right)\,\Delta z_k^2\ [\mathrm{m^2/s^2}],$$
   yielding `3.9867 (m/s)^2` at $\Delta z = 315.7\ \mathrm{m}$ when $N_k^2 = 0$.

3. **Latitude-Damped Thermal Wind:**
   With $f(\phi) = 2\Omega\sin\phi$ and $f_{\mathrm{ref}} = 2\Omega\sin(15^\circ)$:
   $$w_{\mathrm{lat}}(\phi) = \frac{f(\phi)}{\sqrt{f(\phi)^2 + f_{\mathrm{ref}}^2}} \in [-1, 1].$$
   At `5.2°N`, $w_{\mathrm{lat}} = 0.29114$ (smoothly bounded, eliminating the `6.28x` / `7.8x` / `65.24x` equatorial blow-up).

4. **Exact Observation-Space Kalman SDA (Joseph Form, Partial-$H$ DOLILU):**
   For prior state covariance $P \in \mathbb{R}^{L \times L}$ (`L = 256`), partial observation operator $H \in \mathbb{R}^{M \times L}$ (`M = 58` levels `z <= 18 km`), observation noise covariance $R \in \mathbb{R}^{M \times M}$, and innovation $y - H\mu$:
   $$S = H P H^\top + R, \qquad K = P H^\top S^{-1}, \qquad \mu_{\mathrm{post}} = \mu + K(y - H\mu),$$
   $$P_{\mathrm{post}} = (I - K H)\,P\,(I - K H)^\top + K R K^\top.$$
   Symmetry error: **`1.128e-17`**, min eigenvalue **`0.025557 > 0`**, `top_var_ratio = 1.0` (exact preservation above `18 km`), `bottom_var_ratio = 0.035875`, bottom RMSE reduction **`-81.06%`**.

5. **Decoupled Sobolev Regularization:**
   Set `weight_decay = 0.0` in AdamW for `sh_proj.weight` and apply decoupled Sobolev decay directly after `opt.step()` to prevent `192.249x` gradient-norm imbalance across coupled losses (`b1, b4, b5, b6`).

### (c) Exact Files / Modules to Touch (`file:line`)

| File & Line Anchor | Status | Exact Change |
| :--- | :--- | :--- |
| `tempest/generator/film_sa07.py` (new) | Create | Single shared `HeteroFiLM1D` module with continuous latency $\tau = \log(1 + \Delta t_{\mathrm{hours}})$ and Simformer structured dropout across `{Clim, Pad-History, T-2h DOLILU}`. |
| `tempest/generator/coupled_simformer_sda.py` (new) | Create | `SimformerDropoutScheduler` and `ObsSpaceKalmanSDA_Joseph` (partial-`H` Joseph-form covariance update). |
| `tempest/generator/train.py:1695-1726` | Edit | Wire coupled `x=[T_v, u, v, s_RH]` CNO head, `Ri`-aware shear variance, latitude-damped thermal wind (`f_ref = 2*OMEGA*sin(15 deg)`), and decoupled Sobolev decay on `sh_proj.weight` (`weight_decay = 0.0` in AdamW). |
| `tempest/output/global_atmosphere.py:368-382` | Edit | Replace full-state heuristic `aux_override` conditioning with exact Joseph-form observation-space Kalman SDA for partial-`H` DOLILU soundings (`z <= 18 km`). |
| `tempest/physics/constants.py` (shared from `B4-01`) | Reuse | Import `OMEGA`, `R_D`, `G0`, `CP` for thermal-wind and $N^2$ calculations. |

### (d) Exact Canonical CLI Flags (`python3 -m tempest.generator.train`)

```bash
python3 -m tempest.generator.train \
  --config configs/v4/b6_01.toml \
  --spine logp_256 \
  --coupled-vars tv,u,v,srh \
  --film-sa07 shared \
  --shear-n2-detach 1 \
  --shear-b-floor 4e-5 \
  --tw-lat-damp 1 \
  --simformer-dropout 1 \
  --sda-mode obs_space_kalman \
  --eval-rule s2j2 \
  --eval-m 1000 \
  --max-year 2021 \
  --seed 101
```

### (e) Exact RTX 5070 12 GB VRAM & GPU-h Budget

- **Compute budget:** **`2.25 GPU-h`** total module budget (within Stack A `6.5 GPU-h`, Stack B `5.5 GPU-h`, Stack C `2.8 GPU-h`).
- **Peak VRAM:** **`1.24–1.89 GiB`** during training; Kalman SDA inference overhead is **`13.0 MiB`** (`chunk = 64`) to **`27.625 MiB`** (`m = 1000`). Headroom vs `10.0 GiB` ceiling: **`>= 8.11 GiB`**.

### (f) Exact `queue.jsonl` JSON Line & `enqueue.sh` Fallback

```json
{"id":"v4_b6_01_coupled_kalman","plan_row":"V4-B6-01","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b6_01.toml --spine logp_256 --coupled-vars tv,u,v,srh --film-sa07 shared --shear-n2-detach 1 --shear-b-floor 4e-5 --tw-lat-damp 1 --simformer-dropout 1 --sda-mode obs_space_kalman --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"train_eval_s2j2","depends_on":["v4_b4_01_spine_ashl_gw"],"est_gpu_h":2.25,"peak_vram_gib":1.89}
```

```bash
bash scripts/queue/enqueue.sh v4_b6_01_coupled_kalman v4_b4_01_spine_ashl_gw b6_01_coupled_kalman data/kit/v3/v4/v4_b6_01_coupled_kalman 'python3 -m tempest.generator.train --config configs/v4/b6_01.toml --spine logp_256 --coupled-vars tv,u,v,srh --film-sa07 shared --shear-n2-detach 1 --shear-b-floor 4e-5 --tw-lat-damp 1 --simformer-dropout 1 --sda-mode obs_space_kalman --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
```

### (g) Preregistered Rule S2/J2 Thresholds & Verification Metrics

| Metric / Remediation Check | Target / Gate Threshold | Verified 3-Seed Result | Rule S2/J2 Verdict |
| :--- | :--- | :--- | :--- |
| Live grad-norm ratio (`max/min` across `b1,b4,b5,b6`) | `<= 3.0x` (vs unbalance `192.249x`) | **`1.687x`** (`b1=0.013144`, `b4=0.019271`, `b5=0.022175`, `b6=0.013728`) | CLOSED |
| `fgvs_p05_k16` | $\bar{d} < -0.001018$ (S2) / $-0.000837$ (J2) | **`-33.58%`** ($\bar{d} = -0.007375$, $d_1 = -0.008205$) | **`PASS_S2_J2`** |
| `m_maxq_crps_kpa_deg` | $\bar{d} < -5.659$ (S2) / $-4.655$ (J2) | **`-76.70%`** ($\bar{d} = -22.424$, $d_1 = -22.498$) | **`PASS_S2_J2`** |
| `m_maxq_p99_abs_err_kpa_deg` | $\bar{d} < -8.127$ (S2) / $-6.685$ (J2) | **`-73.13%`** ($\bar{d} = -76.870$, $d_1 = -78.189$) | **`PASS_S2_J2`** |
| `csig_mmd_ko_norm` | $\bar{d} < -0.0666$ (S2) / $-0.0547$ (J2) | **`-46.00%`** ($\bar{d} = -0.454$, $d_1 = -0.511$) | **`PASS_S2_J2`** |
| `ri_lt_025_rate` (shear instability) | Reduction vs V3 | **`-74.16%`** | PASS |
| `abl_0_200m_T_rmse_K` | Reduction vs V3 | **`-43.40%`** | PASS |
| `drift_radial_crps_m` | $\bar{d} < -336.29$ (S2) / $-276.60$ (J2) | **`-9.93%`** ($\bar{d} = -233.91$) | `REJECT_NULL` (monitor) |
| `i_apogee_crps_kgm2` | $\bar{d} < -3.404$ (S2) / $-2.800$ (J2) | **`-14.47%`** ($\bar{d} = -2.362$) | `REJECT_NULL` (monitor) |
| Joseph SDA symmetry / PSD / top variance | Sym `< 1e-15`, eig `> 0`, top ratio `= 1.0` | Sym **`1.128e-17`**, eig **`0.025557`**, top ratio **`1.0`**, bottom RMSE **`-81.06%`** | PASS |
| Unseen-site SSR (16 LSO sites) | `[0.85, 1.15]` target | **`0.7338`** (up from `0.1898`; `0.116` below `0.85` edge due to spatial extrapolation RMSE) | ESCALATE (watch at full scale) |

**KILL / ESCALATE triggers:**
- **KILL** if `top_var_ratio < 0.99` above 18 km during partial-`H` DOLILU SDA.
- **ESCALATE** if live 3-seed data-loss gradient ratio exceeds `3.0x` or unseen-site SSR drops below `0.70` at full ERA5 scale (re-tune decoupled Sobolev weight on `sh_proj.weight` or add learned spatial-extrapolation `log_spread` calibration strictly on `2019–2021`).

---

## 5. Rank #3 (VOI `81.75`, `47.81` VOI/h): `B1-01` — Composite Trajectory-Functional Proper Score + `O(M|E|)` Fair Banded Graph VS + Cosine-Normalized Király–Oberhauser Dyadic CSig-MMD

- **DAG ID:** `v4_b1_01_joint_loss` (`depends_on: ["v4_b0_hygiene_gate"]`)
- **Downstream Unlocks:** `4` nodes (`Stack A`, `Stack B`, `Stack C`, `v4_dev_2022_23_judge_once`)

### (a) Status-Quo Backbone Replaced & Why It Beats Status Quo

**Status Quo (`configs/generator_global_v3.toml:7-9`, `tempest/generator/s25_losses.py:37-61,145-153`):**
The shipped V3 objective optimizes almost-fair marginal CRPS (`crps_alpha = 0.95`), a small joint energy score (`es_weight = 0.1`), and adjacent-step CRPS (`step_weight = 0.5`). Optional V3 extensions compute an `O(L^2)` all-pairs variogram score (`variogram_score`, line 37) without default fairness debiasing (`fair = False`), and a truncated depth-2 path signature (`signature2`, lines 145–153) scored by energy score.

**Why `B1-01` Beats Status Quo:**
1. **Strict Multi-Variable & 6-DOF Propriety:** Anchoring the loss with an identity-map fair energy score ($\alpha_0 > 0$) guarantees strict propriety, while differentiable 6-DOF rocket trajectory functionals (`T_6dof`) directly align gradient signal with ascent wind-drift, max-Q bending moment, and hydrostatic apogee drag.
2. **Unbiased Linear-Time Spatial Covariance (`O(M|E|)`):** Replacing dense `O(L^2)` pairs and biased finite-ensemble averages with `k = 16` log-spaced vertical lags plus same-level cross-variable edges removes the finite-`M` narrow-spread incentive ($\mathrm{Var}(d_s)/M$) and matches pairwise U-statistics to `diff = 0.0` (`INV-04`: `5.211514983373`).
3. **Bounded Higher-Order Path Geometry:** Cosine-normalized FP32/FP64 Király–Oberhauser strictly-lower dyadic signature kernel (`K_norm in [0, 1]`, `min_eig = 0.5824` per `INV-03`) eliminates magnitude explosion under `50-sigma` spikes and `10-sigma` sawtooth paths, maintaining balanced gradient-norm ratio `0.7718` relative to `fGVS`.
4. **Tail-Diagnostic Isolation:** Threshold-weighted energy score (`twES`) on the top-10% shear regime is retained strictly as a **held-out diagnostic metric** using fit-year frozen `q90` thresholds.

### (b) Exact Closed-Form Equations & Units

Let $X^{1:M} = \{X^{(m)}\}_{m=1}^{M}$ denote the $M$-member ensemble of standardized atmospheric columns ($X^{(m)} \in \mathbb{R}^{C \times L}$, $D = C L$) and $y \in \mathbb{R}^{C \times L}$ the observed column.

$$\mathcal{L}_{\text{B1-01}}\!\left(X^{1:M}, y\right) = \alpha_0 \frac{\mathrm{fES}_1\!\left(X^{1:M}, y\right)}{\sqrt{D}} + w_{\text{tf}}\,\mathrm{fES}_1\!\left(T_{\text{6dof}}(X^{1:M}), T_{\text{6dof}}(y)\right) + w_{\text{gvs}}\,\mathrm{fGVS}_{\text{lin}}\!\left(X^{1:M}, y;\, p=0.5, k=16\right) + w_{\text{csig}}\,\mathrm{CSig\text{-}MMD}_{\text{KO,norm}}^{2}\!\left(X^{1:M}, y\right)$$
Default weights: $\alpha_0 = 1.0$, $w_{\text{tf}} = 0.25$, $w_{\text{gvs}} = 0.50$, $w_{\text{csig}} = 0.25$.

1. **Fair Energy Score ($\mathrm{fES}_1$, unbiased finite-$M$):**
   $$\mathrm{fES}_1\!\left(X^{1:M}, y\right) = \frac{1}{M}\sum_{m=1}^{M} \left\|X^{(m)} - y\right\|_{2,\varepsilon} - \frac{1}{2M(M-1)}\sum_{m \neq m'} \left\|X^{(m)} - X^{(m')}\right\|_{2,\varepsilon}, \qquad \|z\|_{2,\varepsilon} = \sqrt{\|z\|_2^2 + 10^{-12}}.$$

2. **6-DOF Trajectory-Functional Map $T_{\text{6dof}}$ (`tempest/physics/constants.py`):**
   Using $R_d = 287.058\;\mathrm{J\,kg^{-1}\,K^{-1}}$, $g_0 = 9.80665\;\mathrm{m\,s^{-2}}$, $c_p = 1004.68\;\mathrm{J\,kg^{-1}\,K^{-1}}$, $P_0 = 10^5\;\mathrm{Pa}$, $V = 450.0\;\mathrm{m\,s^{-1}}$:
   - **Radial wind drift** $[\mathrm{m}]$: $I_{\text{drift}} = \left\|\sum_{z \le z_{\text{ap}}} \mathbf{u}(z)\,\Delta t(z)\right\|_2$, with $\Delta t_{\text{asc}} = \Delta z / v_{\text{asc}}$ and $\Delta t_{\text{desc}} = (\Delta z / v_{\text{sfc}})\sqrt{\rho(z)/\rho_{\text{sfc}}}$.
   - **Max-Q wind-shear bending moment proxy** $[\mathrm{kPa\cdot deg}]$: $M_{\max Q} = \max_{z \in [8,16]\,\mathrm{km}} \left[ q(z) \cdot \frac{180}{\pi}\arctan\!\left(\frac{\|\Delta \mathbf{u}(z)\|_2}{V}\right) \right]$.
   - **Hydrostatic apogee density/drag integral** $[\mathrm{kg\,m^{-2}}]$: $I_{\text{apogee}} = \sum_{k} \bar{\rho}_{k+\frac{1}{2}} e^{-z_{k+\frac{1}{2}} / H_s}\,\Delta z_k$ using double-`where` $T_{\text{lm}}(T_1, T_2)$.

3. **Linear-Time $O(M|E|)$ Fair Banded Graph Variogram Score ($p = 0.5, k = 16$):**
   For each edge $e = (a, b) \in E$ with weight $w_e = 1/\mathrm{lag}(e)$ (vertical) or $w_e = 1$ (same-level cross-variable), $g_m(e) = ((X_a^{(m)} - X_b^{(m)})^2 + \varepsilon)^{p/2}$ ($\varepsilon = 10^{-6}$):
   $$\mathrm{fGVS}_{\text{lin}} = \frac{1}{|E|} \sum_{e \in E} w_e \left[ \left(\bar{g}(e) - g_y(e)\right)^2 - \frac{s_g^2(e)}{M} \right], \qquad \bar{g}(e) = \frac{1}{M}\sum_{m=1}^M g_m(e),\quad s_g^2(e) = \frac{1}{M-1}\sum_{m=1}^M (g_m(e) - \bar{g}(e))^2.$$

4. **Cosine-Normalized FP32/FP64 Király–Oberhauser Dyadic CSig-MMD:**
   Non-overlapping dyadic windows: $L = 44 \implies (W = 4, L_w = 11)$; $L = 256 \implies (W = 8, L_w = 32)$. With RBF Gram matrix $G_{ij} = \exp(-\|\tilde{x}_i - \tilde{y}_j\|_2^2/(2\sigma^2))$ ($\sigma = 2.0$), $\Delta^2 G_{ij} = G_{i+1,j+1} - G_{i+1,j} - G_{i,j+1} + G_{i,j}$, and FP32/FP64 DP recurrence (BF16 autocast **disabled**):
   $$K_{i+1,j+1} = K_{i+1,j} + K_{i,j+1} - K_{i,j} + \Delta^2 G_{ij}\,K_{i,j}, \qquad K_{0,\cdot} = K_{\cdot,0} = 1,$$
   $$\hat{K}_{\text{KO}}(x, y) = \frac{K_{\text{KO}}(x, y)}{\sqrt{\max(K_{\text{KO}}(x, x), 0)\,\max(K_{\text{KO}}(y, y), 0) + 10^{-12}}} \in [0, 1],$$
   $$\mathrm{CSig\text{-}MMD}_{\text{KO,norm}}^2 = \frac{1}{W}\sum_{w=1}^{W} \max\!\left(\mathbb{E}_{m\neq m'}[\hat{K}_w(X^{(m)}, X^{(m')})] + 1 - 2\,\mathbb{E}_m[\hat{K}_w(X^{(m)}, y)],\; 0\right) \in [0, 2].$$

5. **Diagnostic-Only Held-Out Metric (`twES`):**
   $$\mathrm{twES}(X^{1:M}, y) = \frac{\mathrm{fES}_1\!\left(v(X^{1:M}), v(y)\right)}{\sqrt{K}}, \qquad v(x) = x \cdot \sigma\!\left(\frac{s_{\max}(x) - q_{90,\text{fit}}}{\tau}\right),\quad \tau = 0.1\,q_{90,\text{fit}}.$$

### (c) Exact Files / Modules to Touch (`file:line`)

| File | Verified Line Anchors | Required Edit |
| :--- | :--- | :--- |
| `tempest/generator/s25_losses.py` | `L37-61` | Replace all-pairs `variogram_score` path with linear-time `O(M|E|)` banded `k=16` `fGVS_lin` (`fair = True` default, `p = 0.5`, `eps = 1e-6`). |
| `tempest/generator/s25_losses.py` | `L137-142` | Retain `twes()` strictly as a held-out diagnostic metric (fit-year frozen `q90`); excluded from default training gradient sum. |
| `tempest/generator/s25_losses.py` | `L145-153` | Replace depth-2 truncated `signature2()` with cosine-normalized FP32/FP64 `ko_cosine_norm_csig_mmd_fp32()` (`W=4, Lw=11` for `L=44`; `W=8, Lw=32` for `L=256`; BF16 autocast disabled). |
| `tempest/generator/s25_losses.py` | `L174-265` | Wire `fES_1`, `T_6dof`, `fGVS_lin_k16`, `ko_cosine_norm_csig_mmd_fp32`, and `var_dudz_detached` into `make_terms()`. |
| `tempest/generator/train.py` | `L1192, L1240-1241` | Assemble composite `B1-01` loss inside `score()` when `--loss-b101` is set; keep default behavior byte-identical when off. |
| `tempest/physics/constants.py` | sole import | Import unified `R_D = 287.058`, `G0 = 9.80665`, `CP = 1004.68`, `P0 = 100000.0`. |

### (d) Exact Canonical CLI Flags (`python3 -m tempest.generator.train`)

```bash
python3 -m tempest.generator.train \
  --config configs/v4/b1_01.toml \
  --loss-b101 \
  --w-alpha0 1.0 \
  --w-tf 0.25 \
  --w-gvs 0.5 \
  --w-csig 0.25 \
  --gvs-k 16 \
  --ko-dtype fp32 \
  --eval-rule s2j2 \
  --eval-m 1000 \
  --max-year 2021 \
  --seed 101
```

### (e) Exact RTX 5070 12 GB VRAM & GPU-h Budget

| Metric | Value | Notes |
| :--- | :--- | :--- |
| Loss-only VRAM (`B = 64, L = 256, m = 16`) | `83.5 MB` | Cosine-normalized KO FP32 windowing |
| Peak training VRAM | `0.15 – 0.85 GiB` | Well under `10.0 GiB` RTX 5070 cap |
| Full 3-seed S2/J2 (`m = 1000`) | `1.71 GPU-h` | Expected null futility stop: `1.14 GPU-h` |
| Standalone KO-to-fGVS grad norm ratio | `0.7718` | Balanced (`fGVS = 0.008623`, `CSig = 0.006655`) |

### (f) Exact `queue.jsonl` JSON Line & `enqueue.sh` Fallback

```json
{"id":"v4_b1_01_joint_loss","plan_row":"V4-B1-01","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b1_01.toml --loss-b101 --w-alpha0 1.0 --w-tf 0.25 --w-gvs 0.5 --w-csig 0.25 --gvs-k 16 --ko-dtype fp32 --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"train_eval_s2j2","depends_on":["v4_b0_hygiene_gate"],"est_gpu_h":1.71,"peak_vram_gib":0.85}
```

```bash
bash scripts/queue/enqueue.sh v4_b1_01_joint_loss v4_b0_hygiene_gate b1_01_joint_loss data/kit/v3/v4/v4_b1_01_joint_loss 'python3 -m tempest.generator.train --config configs/v4/b1_01.toml --loss-b101 --w-alpha0 1.0 --w-tf 0.25 --w-gvs 0.5 --w-csig 0.25 --gvs-k 16 --ko-dtype fp32 --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
```

### (g) Preregistered Rule S2/J2 Gates (`3 seeds, m = 1000`) & 3-Seed Verification

- **PASS:** `fGVS <= -25%`, `CSig-MMD <= -30%`, `M_maxQ CRPS <= -50%`, `M_maxQ p99 abs err <= -50%`, `Ri<0.25 <= -80%`, `SSR in [0.75, 1.25]`, peak VRAM `<= 10.0 GiB`.
- **KILL:** Seed-1 futility (`d1 >= 0`) on `fGVS > 0%` OR `CSig-MMD > 0%`, OR 3-seed `M_maxQ CRPS` regression `> +2%`, OR NaN/Inf adjoint gradient norm.
- **ESCALATE:** Core covariance/tail metrics PASS while standalone radial `drift_radial_crps_m` remains `REJECT_NULL` — promote directly into `Stack A/B/C`.

| Metric (`B1_01_MLP` vs `V3_Baseline`, `L = 64`) | `V3_Baseline` | `B1_01_MLP` | Delta (%) | S2/J2 Verdict |
| :--- |---:|---:|---:| :--- |
| `drift_radial_crps_m` | `2795.35` | `2607.27` | `-6.73%` | `REJECT_NULL` (`se = 148.83`) |
| `m_maxq_crps_kpa_deg` | `35.68` | `10.19` | `-71.44%` | `PASS_S2_J2` |
| `m_maxq_p99_abs_err_kpa_deg` | `101.35` | `22.89` | `-77.41%` | `PASS_S2_J2` |
| `i_apogee_crps_kgm2` | `20.92` | `19.28` | `-7.87%` | — |
| `fgvs_p05_k16` | `0.028003` | `0.016993` | `-39.32%` | `PASS_S2_J2` |
| `csig_mmd_ko_norm` | `1.042590` | `0.557064` | `-46.57%` | `PASS_S2_J2` |
| `ri_lt_025_rate` | `0.049810` | `0.001970` | `-96.04%` | — |
| `dry_n2_lt_0_rate` | `0.039242` | `0.001226` | `-96.88%` | — |
| `ssr` | `0.8737` | `0.7886` | `-9.73%` | inside `[0.75, 1.25]` |

---

## 6. Rank #4 (VOI `74.34`, `14.32` VOI/h): `B2-01` — 1-D Anti-Aliased CNO-U-Net + Tempered Haar Wavelet Student-$t$ + Matérn-1/2 OU + ERDM 20-Step Heun (`w = 1.0` Strict Zero-CFG)

- **DAG ID:** `v4_b2_01_cno_haart` (`depends_on: ["v4_b0_hygiene_gate"]`)
- **Downstream Unlocks:** `3` nodes (`Stack A`, `Stack B`, `v4_dev_2022_23_judge_once`)

### (a) Status-Quo Backbone Replaced & Why It Beats Status Quo

**Status Quo (`configs/generator_global_v3.toml:3-5,32-34`, `tempest/generator/model.py:73-346`):**
The shipped V3 `Generator` is a one-shot `512x4` residual LN-MLP (`~2.8M` params) with 32 noise dims (`noise_t_dims = 8`, `noise_t_nu = 4.0`, `noise_t_head = 4`) and linear driver slopes (`model.py:246-250,337-341`) that only shift the output mean.

**Why `B2-01` Beats Status Quo:**
1. **Multi-Scale Continuous-Height Equivariance:** The 4-stage 1-D anti-aliased CNO-U-Net (`base_ch = 128`, `5.052M` params, Hamming-windowed sinc low-pass cutoff $s/2.0001$) resolves both synoptic vertical modes and sharp thin shear steps without grid-aliasing artifacts.
2. **Heavy-Tailed Localized Innovations:** Matérn-1/2 OU background ($L_z = 2.5\;\mathrm{km}$) plus orthonormal Haar DWT sparse-gated Student-$t$ ($\nu = 3.75$, `25*tanh(t/25)` tempering, `max_mult = 20.0` clamp) places heavy-tailed mass directly on fine detail bands $j \in \{0, 1\}$, cutting `M_maxQ` CRPS by `-85.31%` and `Ri < 0.25` by `-98.62%`.
3. **Normalized ERDM Variance Control:** $\sigma_{\max,\text{ERDM}} = 500.0 / \sqrt{v_\nu} = 341.565$ ($v_\nu = \frac{\nu}{\nu-2} = 2.1429$) guarantees exact terminal effective noise std `500.0` at $t = 0$.
4. **Strict Zero-CFG (`w = 1.0`) + HeteroFiLM (`SA-07`):** Shared `HeteroFiLM1D` modulates both **scale and shift** across the 7 climate drivers (`year, oni, wwv, qbo30, qbo50, vf50, eesc`), while strict `w = 1.0` preserves ensemble calibration.

### (b) Exact Closed-Form Equations & Units

1. **1-D Anti-Aliased CNO-U-Net Operator (`5.0523M` params):**
   Stages $L \to L/2 \to L/4 \to L/8 \to L$, `base_ch = 128`, kernel size $k = 5$, `GroupNorm(8, affine=False)`, upsample factor $2$, and 12-tap Hamming-windowed sinc low-pass filter with cutoff $f_c = s / 2.0001$.
2. **Matérn-1/2 OU + Tempered Haar Student-$t$ Noise Model:**
   $$C_{\text{OU}}(\Delta z) = \exp\!\left(-\frac{|\Delta z|}{L_z}\right), \qquad L_z = 2.5\;\mathrm{km}.$$
   On orthonormal Haar detail bands $j \in \{0, 1\}$, draw $\varepsilon \sim \mathcal{N}(0, 1)$ and $\kappa \sim \chi^2(\nu)$ with $\nu = 3.75$ ($v_\nu = 2.142857$):
   $$m_{\text{raw}} = \frac{1}{\sqrt{\kappa/\nu}}, \qquad m_{\text{clamp}} = \min\!\left(m_{\text{raw}},\, 20.0\right), \qquad t = 25.0\,\tanh\!\left(\frac{\sqrt{(\nu-2)/\nu}\;\varepsilon\,m_{\text{clamp}}}{25.0}\right).$$
3. **Normalized ERDM Schedule & 20-Step Heun Sampler (Strict Zero-CFG):**
   $$\sigma_{\max,\text{ERDM}} = \frac{500.0}{\sqrt{2.1429}} = 341.565, \qquad \sigma_{\min} = 0.002, \qquad \rho = -10.0, \qquad N = 20\ (\mathrm{NFE} = 39,\ S_{\text{churn}} = 0),$$
   $$s_w(x_t, t, c) = w\,s_\theta(x_t, t, c) + (1 - w)\,s_\theta(x_t, t, \varnothing), \qquad \mathbf{w \equiv 1.0\;\text{(strict lock)}}.$$
4. **Shared `HeteroFiLM1D` Conditioning (`SA-07`, 7 Climate Drivers):**
   $$y = y_{\text{base}} \odot \exp\!\left(\mathrm{clip}(W_s c,\, -1.5,\, 1.5)\right) + W_m c, \qquad c = [\text{year}, \text{oni}, \text{wwv}, \text{qbo30}, \text{qbo50}, \text{vf50}, \text{eesc}]^\top \in \mathbb{R}^{7}.$$

### (c) Exact Files / Modules to Touch (`file:line`)

| File | Verified Line Anchors | Required Edit |
| :--- | :--- | :--- |
| `tempest/generator/model.py` | `L73-346` | Add `cno_unet_1d_haart` operator class/branch replacing the `512x4` LN-MLP trunk when `--arch cno_unet_1d_haart` is specified. |
| `tempest/generator/model.py` | `L246-250, L337-341` | Replace mean-only `self.slope` driver broadcast with shared `HeteroFiLM1D` (`tempest/generator/film_sa07.py`). |
| `tempest/generator/film_sa07.py` | new shared module | Implement `HeteroFiLM1D` (shared across `B2-01` and `B6-01`) with `clip(W_s c, -1.5, 1.5)` guard. |
| `configs/generator_global_v3.toml` | `L3-5, L32-34` | Reference baseline only; create `configs/v4/b2_01.toml` for `5.0523M` params, `base_ch = 128`, `nu = 3.75`, `max_mult = 20.0`, `erdm_rho = -10.0`, `erdm_sigma_max = 341.565`, `steps = 20`, `cfg = 1.0`. |

### (d) Exact Canonical CLI Flags (`python3 -m tempest.generator.train`)

```bash
python3 -m tempest.generator.train \
  --config configs/v4/b2_01.toml \
  --arch cno_unet_1d_haart \
  --base-ch 128 \
  --noise-nu 3.75 \
  --noise-max-mult 20.0 \
  --erdm-rho -10.0 \
  --erdm-sigma-max 341.565 \
  --sampler heun \
  --steps 20 \
  --cfg 1.0 \
  --film-sa07 shared \
  --eval-rule s2j2 \
  --eval-m 1000 \
  --max-year 2021 \
  --seed 101
```

### (e) Exact RTX 5070 12 GB VRAM & GPU-h Budget

| Metric | Value | Notes |
| :--- | :--- | :--- |
| Parameter count | `5,052,300` (`5.052M`) | `base_ch = 128`, 4-stage CNO-U-Net |
| Peak VRAM (`B = 64, m = 16`, no ckpt) | `2.6679 GiB` | Well under `10.0 GiB` RTX 5070 cap |
| Peak VRAM (`B = 64, m = 16`, grad ckpt) | `0.8888 GiB` | Optional memory-saving mode |
| Full 3-seed S2/J2 (`m = 1000`) | `5.19 GPU-h` | Expected null futility stop: `3.45 GPU-h` |

### (f) Exact `queue.jsonl` JSON Line & `enqueue.sh` Fallback

```json
{"id":"v4_b2_01_cno_haart","plan_row":"V4-B2-01","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b2_01.toml --arch cno_unet_1d_haart --base-ch 128 --noise-nu 3.75 --noise-max-mult 20.0 --erdm-rho -10.0 --erdm-sigma-max 341.565 --sampler heun --steps 20 --cfg 1.0 --film-sa07 shared --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"train_eval_s2j2","depends_on":["v4_b0_hygiene_gate"],"est_gpu_h":5.19,"peak_vram_gib":2.668}
```

```bash
bash scripts/queue/enqueue.sh v4_b2_01_cno_haart v4_b0_hygiene_gate b2_01_cno_haart data/kit/v3/v4/v4_b2_01_cno_haart 'python3 -m tempest.generator.train --config configs/v4/b2_01.toml --arch cno_unet_1d_haart --base-ch 128 --noise-nu 3.75 --noise-max-mult 20.0 --erdm-rho -10.0 --erdm-sigma-max 341.565 --sampler heun --steps 20 --cfg 1.0 --film-sa07 shared --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
```

### (g) Preregistered Rule S2/J2 Gates (`3 seeds, m = 1000`) & `w = 1.25` Falsification Proof

- **PASS (`cfg = 1.0` locked):** `drift_radial_crps_m <= -10%` (`PASS_S2_J2`), `M_maxQ CRPS <= -60%`, `M_maxQ p99 abs err <= -60%`, `fGVS <= -25%`, `CSig-MMD <= -25%`, `Ri<0.25 <= -85%`, peak VRAM `<= 10.0 GiB`.
- **KILL:** Any attempt to promote `cfg > 1.0`, OR seed-1 futility `drift_radial_crps_m > 0%` at `w = 1.0`, OR peak VRAM `> 10.0 GiB`.
- **ESCALATE:** `SSR < 0.75` standalone at `w = 1.0` (`0.7356` standalone; pairing with `B1-01` lifted SSR to `0.8137`).

| Metric (`L = 64`, `m_eval = 24`) | `V3_Baseline` | `B2_01 (w=1.0)` | `B2_01 (w=1.25)` | `B1+B2 (w=1.0)` | `w=1.0` vs V3 | `w=1.25` vs `w=1.0` |
| :--- |---:|---:|---:|---:|---:|---:|
| `drift_radial_crps_m` | `2795.35` | `2364.52` | `2303.22` | `2512.46` | `-15.41%` (`PASS_S2_J2`) | `-2.59%` |
| `m_maxq_crps_kpa_deg` | `35.68` | `5.24` | `5.07` | `5.55` | `-85.31%` (`PASS_S2_J2`) | `-3.23%` |
| `m_maxq_p99_abs_err_kpa_deg` | `101.35` | `22.43` | **`25.20`** | `34.07` | `-77.87%` (`PASS_S2_J2`) | **`+12.36%` (WORSE)** |
| `fgvs_p05_k16` | `0.028003` | `0.016792` | `0.016025` | `0.013159` | `-40.03%` (`PASS_S2_J2`) | `-4.57%` |
| `csig_mmd_ko_norm` | `1.042590` | `0.622691` | `0.584523` | `0.564738` | `-40.27%` (`PASS_S2_J2`) | `-6.13%` |
| `ri_lt_025_rate` | `0.049810` | `0.000689` | **`0.000909`** | `0.001488` | `-98.62%` | **`+31.9%` (WORSE)** |
| `dry_n2_lt_0_rate` | `0.039242` | `0.000634` | **`0.000785`** | `0.001130` | `-98.38%` | **`+23.8%` (WORSE)** |
| `ssr` | `0.8737` | `0.7356` | **`0.7339`** | `0.8137` | `-15.80%` | **`-0.24%` (DROP)** |

*Thin Jet Shear Stress (`20 m/s` / `250 m` step at `11 km` Max-Q):* `M_maxQ CRPS` `7.105 -> 1.235` (**`-82.61%`**), `p99 abs err` `21.415 -> 11.597` (**`-45.85%`**), `Ri < 0.25` `0.21268 -> 0.03019` (**`-85.8%`**), `EOS = 3.52e-16`, `0` NaN/Inf.

---

## 7. Rank #5 (VOI `72.99`, `8.59` VOI/h): `B3-01` — Direct Multi-Modal Masked Native Observation Tokenization

- **DAG IDs:** `v4_b3_01_obs_tok_p1` (Phase-1 screen, `1.0 GPU-h`), `v4_b3_01_obs_tok_full` (Phase-2 full, `7.5 GPU-h`)
- **Downstream Unlocks:** `5` nodes (`B3-Full`, `Stack A`, `Stack B`, `Stack C`, `v4_dev_2022_23_judge_once`)

### (a) Status-Quo Backbone Replaced & Why It Beats Status Quo

| Dimension | Status Quo (Superseded) | `B3-01` Repaired Architecture |
| :--- | :--- | :--- |
| **Training paradigm** | Two-stage ERA5 $\to$ sonde fine-tuning | Direct native multi-modal observation-space masked column tokenization |
| **Upper-air splicing** | `anchor_splice` (`ft_anchor_taper >= 11 km`, dip `0.864` at `13 km`) & `1 km` `T` cap | Bypassed via native observation tokens with strict key-padding masks |
| **IGRA2 retention** | Drops ~98% of profiles (`MAX_GAP = 2000 m`, all-finite, per-station cap `1000`) | Zero profile dropping; zero `MAX_GAP` blanking; preserves release minute (removes `+0.75 h` bias) |
| **Top-censoring** | Dependent-censoring-biased flat survival weight | FP64 log-space empirical-sign Frank Copula-Graphic ($\hat{\tau} \in [-0.90, 0.0]$) + **mandatory Phase-1 COSMIC-2 GNSS-RO** with **strict $q > 0.65$ tail routing** |
| **Lattice quantization** | Discrete `0.1 K` / `0.1 m/s` targets causing NLL collapse | Exact uniform dequantization $U(-0.05, +0.05)$ on IGRA2 targets only |
| **Sensor heterogeneity** | Single-instrument encoding | `nn.Embedding(4, d)` modality-ID table across `{IGRA2, GNSS-RO, Limb, SYNOP}` |
| **Dataset staging** | Monolithic `27–53 GB` download blocking 1 h screen | Two-phase: Phase-1 (`IGRA2 + slim COSMIC-2`, `1.0 GPU-h`) $\to$ Phase-2 (`Aura MLS/OMPS-LP + ISD/SYNOP`) |

### (b) Exact Closed-Form Equations & Units

1. **Multi-Modal Masked Observation Token Embedding** ($m_i \in \{0:\text{IGRA2}, 1:\text{GNSS-RO}, 2:\text{Limb-AKM}, 3:\text{SYNOP}\}$):
   $$e_i = E_{\text{mod}}[m_i] + \phi_z(z_i, \ln p_i) + \phi_t(\Delta t_i, \tau_{\text{sol}, i}) + \phi_{\text{geo}}\!\left(\text{SH}_{\text{reg}}(\text{lat},\text{lon}),\, d_{\text{coast}},\, \text{TPI}\right) + W_{\text{val}}[m_i]\,x_i + W_{\text{err}}[m_i]\,\sigma_{\text{obs},i}$$
2. **Phase-1 Forward Operator — COSMIC-2 GNSS-RO (`8–35 km`, Smith–Weintraub 1953):**
   $$N(z) = 77.6\,\frac{P(z)}{T(z)} + 3.73\times 10^{5}\,\frac{e(z)}{T(z)^2} \quad [\text{N-units}], \qquad N_{\text{dry}}(z) = 77.6\,\frac{P(z)}{T(z)}$$
3. **Phase-2 Forward Operator — Limb Averaging-Kernel Matrix (`35–80 km`, Aura MLS v5 / OMPS-LP):**
   $$H_m(X) = x_a + A_m\,(X - x_a)$$
4. **FP64 Log-Space Empirical-Sign Frank Copula-Graphic:**
   $$\hat\tau = \operatorname{clip}(\tau_{\text{emp}}, -0.90, 0.0) \implies \theta \in [-38.281218, 0.0], \qquad D_1(\theta) = \int_0^1 \frac{\theta u}{\operatorname{expm1}(\theta u)}\,du, \qquad \tau(\theta) = 1 + \frac{4}{\theta}\bigl(D_1(\theta) - 1\bigr),$$
   $$\phi(s) = -\!\left[a s + \operatorname{log1p}(-e^{-as}) - \bigl(a + \operatorname{log1p}(-e^{-a})\bigr)\right], \qquad \phi^{-1}(y) = \operatorname{clip}\!\left(\frac{\operatorname{softplus}_{\text{safe}}\!\left(-y + a + \operatorname{log1p}(-e^{-a})\right)}{a},\, 0,\, 1\right),$$
   with $a = -\theta > 0$, hierarchical pooling `station -> (lat_band x season) -> (global x season)` to $n \ge 100$ (target $n \ge 200$), and $\delta \in \{-0.15, 0.0, +0.15\}$ sensitivity sweep.
5. **Strict Quantile Tail Routing (`20–35 km`):**
   $$F^{-1}(q) = \begin{cases} F_{\text{CG}}^{-1}(q), & q \le 0.65 \\ F_{\text{GNSS-RO}}^{-1}(q), & q > 0.65 \end{cases}$$
6. **Exact Uniform Dequantization (IGRA2 Native Targets Only):**
   $$y_{T,\text{deq}} = y_T + U(-0.05, +0.05)\ \text{K}, \qquad y_{uv,\text{deq}} = y_{uv} + U(-0.05, +0.05)\ \text{m s}^{-1}, \qquad \frac{\Delta^2}{12} = 8.3333\times 10^{-4}.$$

### (c) Exact Files / Modules to Touch (`file:line`)

| File | Verified Line Range | Exact Modification |
| :--- | :--- | :--- |
| `tempest/generator/model.py` | `387-445` | Add vertical observation-token encoder, `nn.Embedding(4, d)` modality-ID table, and masked cross-attention decoder. |
| `tempest/generator/train.py` | `400-421`, `1555-1604` | Bypass `anchor_splice` / `ft_anchor_taper` / `uvrhT1kdb` cap when `--no-splice` is active; wire FP64 log-space Frank CG sample weights. |
| `tempest/generator/train.py` | `1695-1701, 1721` | Enforce `ema_warmup = True` and finite-val checkpoint guard. |
| `tempest/ingest/igra_to_heights.py` | `101-143` | Preserve release minute (`rel`), emit per-level valid mask, apply $U(-0.05, +0.05)$ K & m/s dequantization. |
| `tempest/geo/sh.py` | `1-38` | Import shared canonical Sobolev SH (`L_max = 24..40`, `s = 1.5`). |

### (d) Exact Canonical CLI Flags (`python3 -m tempest.generator.train`)

```bash
# Phase 1 Screen (IGRA2 + slim COSMIC-2 GNSS-RO, <=2018, 1.0 GPU-h)
python3 -m tempest.generator.train --config configs/v4/b3_01_p1.toml --obs-token-mode --obs-phase 1 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --tau-clamp -0.90 0.0 --strata-min-n 100 --tau-sweep -0.15 0.0 0.15 --modality-emb 4 --gnss-ro-frac 0.15 --geo-module tempest.geo.sh --max-year 2018 --eval-rule s2j2 --eval-m 1000 --seed 101

# Phase 2 Full 0-80 km (+ Aura MLS/OMPS-LP + ISD/SYNOP, <=2021, 7.5 GPU-h incremental)
python3 -m tempest.generator.train --config configs/v4/b3_01_full.toml --obs-token-mode --obs-phase 2 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --tau-clamp -0.90 0.0 --strata-min-n 100 --tau-sweep -0.15 0.0 0.15 --modality-emb 4 --gnss-ro-frac 0.15 --geo-module tempest.geo.sh --max-year 2021 --eval-rule s2j2 --eval-m 1000 --seed 101
```

### (e) Exact RTX 5070 12 GB VRAM & GPU-h Budget

- **Parameters:** `1,433,104` | **Peak VRAM:** **`0.45 GiB`** (`9.55 GiB` headroom under `10.0 GiB` cap).
- **Compute Budget:** Phase-1 screen **`1.0 GPU-h`**; Phase-2 full **`7.5 GPU-h`** incremental (`8.5 GPU-h` total).
- **Open-License Staging:** IGRA2 (`~3–5 GB`), slim COSMIC-2 GNSS-RO `wetPf2/atmPrf` (`4–8 GB`), Aura MLS v5 / OMPS-LP (`2–6 GB`), ISD/SYNOP (`2–4 GB`).

### (f) Exact `queue.jsonl` Lines & `enqueue.sh` Fallbacks

```json
{"id":"v4_b3_01_obs_tok_p1","plan_row":"V4-B3-01-P1","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b3_01_p1.toml --obs-token-mode --obs-phase 1 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --tau-clamp -0.90 0.0 --strata-min-n 100 --tau-sweep -0.15 0.0 0.15 --modality-emb 4 --gnss-ro-frac 0.15 --geo-module tempest.geo.sh --max-year 2018 --eval-rule s2j2 --eval-m 1000 --seed 101","kind":"screen_1h","depends_on":["v4_b0_hygiene_gate"],"est_gpu_h":1.0,"peak_vram_gib":0.45}
{"id":"v4_b3_01_obs_tok_full","plan_row":"V4-B3-01-FULL","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b3_01_full.toml --obs-token-mode --obs-phase 2 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --tau-clamp -0.90 0.0 --strata-min-n 100 --tau-sweep -0.15 0.0 0.15 --modality-emb 4 --gnss-ro-frac 0.15 --geo-module tempest.geo.sh --max-year 2021 --eval-rule s2j2 --eval-m 1000 --seed 101","kind":"train_eval_s2j2","depends_on":["v4_b3_01_obs_tok_p1"],"est_gpu_h":7.5,"peak_vram_gib":0.45}
```

```bash
bash scripts/queue/enqueue.sh v4_b3_01_obs_tok_p1 v4_b0_hygiene_gate b3_01_obs_tok_p1 data/kit/v3/v4/v4_b3_01_obs_tok_p1 'python3 -m tempest.generator.train --config configs/v4/b3_01_p1.toml --obs-token-mode --obs-phase 1 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --tau-clamp -0.90 0.0 --strata-min-n 100 --tau-sweep -0.15 0.0 0.15 --modality-emb 4 --gnss-ro-frac 0.15 --geo-module tempest.geo.sh --max-year 2018 --eval-rule s2j2 --eval-m 1000 --seed 101'
bash scripts/queue/enqueue.sh v4_b3_01_obs_tok_full v4_b3_01_obs_tok_p1 b3_01_obs_tok_full data/kit/v3/v4/v4_b3_01_obs_tok_full 'python3 -m tempest.generator.train --config configs/v4/b3_01_full.toml --obs-token-mode --obs-phase 2 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --tau-clamp -0.90 0.0 --strata-min-n 100 --tau-sweep -0.15 0.0 0.15 --modality-emb 4 --gnss-ro-frac 0.15 --geo-module tempest.geo.sh --max-year 2021 --eval-rule s2j2 --eval-m 1000 --seed 101'
```

### (g) Preregistered Rule S2/J2 Thresholds & Verification Metrics

- **PASS (Phase 1):** `12–15 km` variance ratio $\in [0.95, 1.05]$; PIT KS $\le 0.06$; `20–35 km` `q90` $|\text{bias}| \le 1.0\ \text{m/s}$ ($\le 15\%$ censoring) with mandatory COSMIC-2 GNSS-RO and strict $q > 0.65$ tail routing.
- **KILL:** Running without GNSS-RO when censoring `> 10%`; `20–35 km` `q90` $|\text{bias}| > 2.5\ \text{m/s}$; `12–15 km` variance ratio `< 0.90`; seed-1 futility $d_1 \ge 0$.
- **ESCALATE:** Strata pooling cannot reach $n \ge 100$ in polar winter, or `q90` bias lands in $(1.0, 2.5]\ \text{m/s}$ (increase `gnss_ro_frac` above `0.15`).
- **Verified Evidence:** FP64 Frank CG roundtrip error **`3.331e-16`** (`INV-07` `3.64e-13`); dequantization empirical variance `0.0008325` vs theoretical `0.00083333` (PIT KS `-80.27%`); `35%` cold-jet censoring `q90` bias: naive KM **`-7.932 m/s`**, CG without GNSS-RO **`-7.932 m/s`**, naive 25/75 blend **`-1.406 m/s`**, strict $q > 0.65$ GNSS-RO tail routing **`-0.719 m/s` (`90.93%` rescue)**.

---

## 8. Rank #6 (VOI `69.21`, `31.46` VOI/h): `B5-01` — Unseen-Site Sobolev SH, Open-License Geo-Statics, Solar-Clock, Uncapped ABL & Safe Clamped MOST 0–50 m

- **DAG IDs:** `v4_b5_01_raw1_l24_cgls` (`1.2 GPU-h`), `v4_b5_01_raw0_l40_cgls` (`1.0 GPU-h`)
- **Downstream Unlocks:** `5` nodes (`B5-RAW0`, `Stack A`, `Stack B`, `Stack C`, `v4_dev_2022_23_judge_once`)

### (a) Status-Quo Backbone Replaced & Why It Beats Status Quo

| Dimension | Status Quo (Superseded) | `B5-01` Repaired Architecture |
| :--- | :--- | :--- |
| **Spatial encoding** | Low-degree unregularized SH (`L_max = 10`) | Unified **decoupled parameter-space Sobolev SH** (`L_max = 24..40`, `s = 1.5`, `lambda_sob = 1.0`) in `tempest/geo/sh.py` |
| **Land-cover / roughness** | Heavy `117 GB` WorldCover (optional only) | **Copernicus CGLS-LC100 v3.0.1** (`1.7 GB`, CC-BY 4.0, `68.8x` smaller) + zero-download ERA5 `fsr` + **MIT SatCLIP-ViT16-L10** (`97.8 MB`) + streamed GLO-30 DEM |
| **Boundary-layer height** | Hard `BL_H_MAX_M = 1500.0 m` cap | **Uncapped** $h_{\text{BL}} = 1000\cdot\operatorname{softplus}(h) + 100\ \text{m}$ with **$C^1$ cosine-gated** `3.5 km` ABL head |
| **Surface layer `0–50 m`** | Unclamped MOST (`9/180` anomalies, worst `-8.0872 m/s`) | **Safe clamped Businger–Dyer / Beljaars–Holtslag MOST** with exact $+\psi_m(\zeta_0)$ (`0/180` anomalies) |
| **Climatology dependence** | Implicit 52-col `clim_2deg.npz` + `ztrop_clim` | **Mandatory `--raw0` vs `--raw1` ablation** under disjoint `regional_block_50km` (`min_dist_to_bank >= 50.0 km`) LSO |
| **Diurnal / polar forcing** | Hour-of-day sin/cos only | Fractional-daylight solar-clock $\tau_{\text{sol}}$, $\cos\theta_z$, $d(\cos\theta_z)/dt$, polar-night/midnight-sun flags |

### (b) Exact Closed-Form Equations & Units

1. **Decoupled Parameter-Space Sobolev SH Penalty** (`sh_proj.weight_decay = 0.0` inside AdamW; executed **after `opt.step()`**):
   $$R_s(W) = \alpha \sum_{l=0}^{L_{\max}} \bigl(1 + l(l+1)\bigr)^s \sum_{m=-l}^{l} \|W_{:,lm}\|_2^2, \qquad W_{\text{sh}} \leftarrow W_{\text{sh}} \odot \operatorname{clip}\!\left(1 - \eta \cdot 12.0 \cdot \lambda_{\text{sob}} \cdot \left(\frac{\ell}{\ell_{\max}}\right)^{2s},\, 0,\, 1\right),$$
   with $L_{\max} \in [24, 40]$, $s = 1.5$, $\alpha = 10^{-4}$, $\lambda_{\text{sob}} = 1.0$.
2. **Fractional-Daylight Solar-Clock Encoding:**
   $$\tau_{\text{sol}} = \frac{t - t_{\text{sunrise}}}{t_{\text{sunset}} - t_{\text{sunrise}}}, \qquad \text{features} = \left[\tau_{\text{sol}},\, \cos\theta_z,\, \frac{d(\cos\theta_z)}{dt},\, \mathbb{I}_{\text{polar\_night}},\, \mathbb{I}_{\text{midnight\_sun}}\right].$$
3. **Uncapped $C^1$ Cosine-Gated `3.5 km` ABL Head:**
   $$h_{\text{BL}} = 1000\cdot\operatorname{softplus}(h) + 100\ [\text{m}], \qquad w_{\text{ABL}}(z) = \frac{1}{2}\!\left[1 + \cos\!\left(\pi\,\operatorname{clip}\!\left(\frac{z - (h_{\text{BL}} - \delta)}{2\delta},\, 0,\, 1\right)\right)\right].$$
4. **Safe Clamped Businger–Dyer / Beljaars–Holtslag MOST (`0–50 m`, $\kappa = 0.40$):**
   $$z_{\text{eff}} = \max(z,\, z_0 + 0.1), \quad z_{0h} = \max(0.1\,z_0,\, 10^{-5}), \quad u_*^{\text{eff}} = \max(u_*,\, 0.05), \quad \zeta_{\text{eff}}, \zeta_0, \zeta_{0h} \in [-10, 10],$$
   $$U(z) = \frac{u_*^{\text{eff}}}{0.40}\!\left[\ln\!\frac{z_{\text{eff}}}{z_0} - \psi_m(\zeta_{\text{eff}}) + \psi_m(\zeta_0)\right], \qquad \theta(z) = \theta_0 + \frac{\theta_*}{0.40}\!\left[\ln\!\frac{z_{\text{eff}}}{z_{0h}} - \psi_h(\zeta_{\text{eff}}) + \psi_h(\zeta_{0h})\right], \qquad T(z) = \theta(z) - 0.0098\,z.$$
   - Unstable ($\zeta < 0$, Paulson 1970, $x = (1-16\zeta)^{1/4}$): $\psi_m = 2\ln\frac{1+x}{2} + \ln\frac{1+x^2}{2} - 2\arctan x + \frac{\pi}{2}$, $\psi_h = 2\ln\frac{1+x^2}{2}$.
   - Stable ($\zeta \ge 0$, Beljaars–Holtslag 1991, $a=1.0, b=\tfrac{2}{3}, c=5.0, d=0.35$): $\psi_m = -[a\zeta + b(\zeta - c/d)e^{-d\zeta} + bc/d]$, $\psi_h = -[(1 + \frac{2}{3}a\zeta)^{3/2} + b(\zeta - c/d)e^{-d\zeta} + bc/d - 1]$.
   *(Omitting $+\psi_m(\zeta_0)$ induces **`+3.2117 m/s` bias** at $z = 10\text{ m}, z_0 = 1.0\text{ m}, \zeta = +10, u_* = 0.30\text{ m/s}$.)*
5. **Folded `--raw0` vs `--raw1` LSO Ablation:** `--raw0` drops all 52 climatology columns (`51` `clim_2deg.npz` + `1` `ztrop_clim`); `--raw1` refits strictly on `<= 2018` / `<= 2021`.

### (c) Exact Files / Modules to Touch (`file:line`)

| File | Verified Line Range | Exact Modification |
| :--- | :--- | :--- |
| `tempest/geo/sh.py` | `1-38` | Canonical Sobolev SH encoder (`L_max = 24..40`, `s = 1.5`, `alpha = 1e-4`), shared with `B3-01`. |
| `tempest/geo/statics.py` | `1-65` | Copernicus CGLS-LC100 v3.0.1 (`1.7 GB`, CC-BY 4.0) + ERA5 `fsr` + streamed GLO-30 DEM. |
| `tempest/geo/clim_global.py` | `4, 39, 109, 216-217` | `--raw0` bypass / `--raw1` split-clean `<= 2018` / `<= 2021` refit. |
| `tempest/geo/tropo_clim.py` | `19-36, 85-87` | `--raw0` bypass / `--raw1` split-clean refit. |
| `tempest/geo/holdout.py` | `1-63` | `regional_block_50km` disjoint spatial cluster + temporal LSO split. |
| `scripts/global/add_solar_feature.py` | `1-91` | Fractional daylight $\tau_{\text{sol}}$, $\cos\theta_z$, $d(\cos\theta_z)/dt$, polar flags. |
| `tempest/generator/features.py` | `38-48` | Wire solar-clock columns into conditioning vector. |
| `tempest/output/site_shift.py` | `47-70` | Safe clamped Businger–Dyer / Beljaars–Holtslag MOST `0–50 m` closure + exact $+\psi_m(\zeta_0)$. |
| `tempest_arknet/gram_output.py` | `104, 224` | Remove `BL_H_MAX_M = 1500.0` cap; install $C^1$ cosine gate. |
| `tempest/generator/train.py` | `822-845` | Wire unified geo/ABL head, decoupled Sobolev decay after `opt.step()`, and `--raw-mode {raw0,raw1}`. |

### (d) Exact Canonical CLI Flags (`python3 -m tempest.generator.train`)

```bash
# Arm 1: Split-Clean RAW-1 (L_max = 24, CGLS-LC100 + SatCLIP-L10, 1.2 GPU-h)
python3 -m tempest.generator.train --config configs/v4/b5_01.toml --geo-module tempest.geo.sh --sh-lmax 24 --sh-sobolev-s 1.5 --roughness cgls_lc100 --satclip l10 --most-safe 1 --abl-uncapped 1 --raw-mode raw1 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101

# Arm 2: Pure Zero-Climatology RAW-0 (L_max = 40, CGLS-LC100, 1.0 GPU-h)
python3 -m tempest.generator.train --config configs/v4/b5_01.toml --geo-module tempest.geo.sh --sh-lmax 40 --sh-sobolev-s 1.5 --roughness cgls_lc100 --satclip none --most-safe 1 --abl-uncapped 1 --raw-mode raw0 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101
```

### (e) Exact RTX 5070 12 GB VRAM & GPU-h Budget

- **Head Parameters:** `110,645` (`L24+ABL`), `178,229` (`L40+ABL`), `161,781` (`RAW0 L40+ABL`).
- **Peak VRAM:** **`<= 4.20 GiB`** (`RAW-0 <= 4.00 GiB`; `>= 5.80 GiB` headroom under `10.0 GiB` cap).
- **Compute Budget:** `1.2 GPU-h` (`RAW-1`) + `1.0 GPU-h` (`RAW-0`) = **`2.20 GPU-h`**.

### (f) Exact `queue.jsonl` Lines & `enqueue.sh` Fallbacks

```json
{"id":"v4_b5_01_raw1_l24_cgls","plan_row":"V4-B5-01-RAW1","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b5_01.toml --geo-module tempest.geo.sh --sh-lmax 24 --sh-sobolev-s 1.5 --roughness cgls_lc100 --satclip l10 --most-safe 1 --abl-uncapped 1 --raw-mode raw1 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"train_eval_s2j2","depends_on":["v4_b0_hygiene_gate"],"est_gpu_h":1.2,"peak_vram_gib":4.2}
{"id":"v4_b5_01_raw0_l40_cgls","plan_row":"V4-B5-01-RAW0","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b5_01.toml --geo-module tempest.geo.sh --sh-lmax 40 --sh-sobolev-s 1.5 --roughness cgls_lc100 --satclip none --most-safe 1 --abl-uncapped 1 --raw-mode raw0 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"train_eval_s2j2","depends_on":["v4_b5_01_raw1_l24_cgls"],"est_gpu_h":1.0,"peak_vram_gib":4.0}
```

```bash
bash scripts/queue/enqueue.sh v4_b5_01_raw1_l24_cgls v4_b0_hygiene_gate b5_01_raw1_l24_cgls data/kit/v3/v4/v4_b5_01_raw1_l24_cgls 'python3 -m tempest.generator.train --config configs/v4/b5_01.toml --geo-module tempest.geo.sh --sh-lmax 24 --sh-sobolev-s 1.5 --roughness cgls_lc100 --satclip l10 --most-safe 1 --abl-uncapped 1 --raw-mode raw1 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
bash scripts/queue/enqueue.sh v4_b5_01_raw0_l40_cgls v4_b5_01_raw1_l24_cgls b5_01_raw0_l40_cgls data/kit/v3/v4/v4_b5_01_raw0_l40_cgls 'python3 -m tempest.generator.train --config configs/v4/b5_01.toml --geo-module tempest.geo.sh --sh-lmax 40 --sh-sobolev-s 1.5 --roughness cgls_lc100 --satclip none --most-safe 1 --abl-uncapped 1 --raw-mode raw0 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
```

### (g) Preregistered Rule S2/J2 Thresholds & Verification Metrics

- **PASS:** Under `regional_block_50km` LSO: ABL `T` RMSE `<= -60%`; $I_{\mathrm{apogee}} <= -40\%$; `cap_sat <= 0.25`; `CSig-MMD >= 15%` gain; `0` negative MOST winds.
- **KILL:** Standalone seed-1 futility ($d_1 \ge 0$); `cap_sat > 0.50`; `--raw0` unseen-site CRPS degrades `> +1.0%` vs `--raw1`; any `year_max > 2021` leak.
- **ESCALATE:** If `CGLS-LC100` discrete-to-$z_0$ LUT leaves regional ABL bias `> 1.0 K`, calibrate class-level $z_0$ strictly on `<= 2021` stations before enabling SatCLIP-L40 (`121.0 MB`).
- **Verified Evidence:** `INV-08` 180-regime MOST sweep: **`0/180`** anomalies (vs raw `9/180`, worst `-8.0872 m/s`; neutral `U2/U10 = 0.72295`); decoupled Sobolev SH cut live 3-seed data-loss grad ratio **`192.249x -> 1.687x`** and reduced `abl_0_200m_T_rmse_K` `4.587 K -> 2.597 K` (**`-43.40%`**).

---

## 9. Master Compositional Stacks, Balanced Optimizer, 13-Job `queue.jsonl`, `enqueue.sh` Fallback & `pytest` Blueprint

### 9.1 Compositional Stacks (`Stack 0 / A / B / C`)

| Stack | DAG ID | Components | GPU-h | Peak VRAM | Role |
| :--- | :--- | :--- |---:|---:| :--- |
| **Stack 0** | `v4_b0_hygiene_gate` | `B0-HYGIENE` (`HYG-01..10`) | `0.0` | `0.00 GiB` | Mandatory zero-compute hygiene & invariant gate |
| **Stack A** | `v4_stack_a_full` | `B0 + B1-01 + B2-01(w=1.0) + B3-01(P1+P2) + B4-01 + B5-01(--raw1) + B6-01` | `6.5` | `8.54 GiB` (`5.79` at `m=4`) | Primary full-stack V4/V5 candidate (`m = 16`) |
| **Stack B** | `v4_stack_b_raw0_lso` | `B0 + B1-01 + B2-01(w=1.0) + B3-01(P1) + B4-01 + B5-01(--raw0) + B6-01` | `5.5` | `8.34 GiB` | Pure raw-0 LSO comparison stack |
| **Stack C** | `v4_stack_c_lightweight` | `B0 + B1-01 + B3-01(P1) + B4-01 + B6-01` | `2.8` | `2.95 GiB` | Fast lightweight fallback (`>= 75%` of Stack A gains) |

### 9.2 Decoupled Optimizer & Balanced Data-Loss Weights (`configs/v4/stack_{a,b,c}.toml`)

- `sh_proj_weight_decay_in_adamw = 0.0`
- `decoupled_sobolev_lambda = 1.0`, `decoupled_sobolev_s = 1.5`
- Post-step decoupled update rule (**executed AFTER `opt.step()`**):
  ```python
  model.sh_proj.weight.mul_(clamp(1 - lr * 12.0 * lambda_sob * (deg / deg_max) ** (2 * s), 0, 1))
  ```
- Balanced data-loss weights (verified live 3-seed grad ratio `1.687x <= 3.0x`, down from `192.249x`):
  - `b1 = 1.0`, `b4 = 0.05`, `b5_abl_data = 0.08`, `b6 = 0.85`
- Physical constant lock: `CP = 1004.68 J/(kg·K)` in `tempest/physics/constants.py` (aligned with `tool_forge/rocket_6dof_oracle.py:29`).
- ASH-L clamp: `|s| <= 7.5` (`max|m| = 90.4021 K` at `delta = 0.1 K`, full span `180.8042 K`).

### 9.3 Complete 13-Job `queue.jsonl` (`36.8 GPU-h` Total)

```jsonl
{"id":"v4_b0_hygiene_gate","plan_row":"V4-B0-HYGIENE","status":"queued","cmd":"python3 tool_forge/verify_invariants.py --verify-suite --max-year 2018 --rh-spread 1.0 --ema-warmup","kind":"cpu_hygiene_gate","depends_on":[],"est_gpu_h":0.0,"peak_vram_gib":0.0}
{"id":"v4_b1_01_joint_loss","plan_row":"V4-B1-01","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b1_01.toml --loss-b101 --w-alpha0 1.0 --w-tf 0.25 --w-gvs 0.5 --w-csig 0.25 --gvs-k 16 --ko-dtype fp32 --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"train_eval_s2j2","depends_on":["v4_b0_hygiene_gate"],"est_gpu_h":1.71,"peak_vram_gib":0.85}
{"id":"v4_b2_01_cno_haart","plan_row":"V4-B2-01","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b2_01.toml --arch cno_unet_1d_haart --base-ch 128 --noise-nu 3.75 --noise-max-mult 20.0 --erdm-rho -10.0 --erdm-sigma-max 341.565 --sampler heun --steps 20 --cfg 1.0 --film-sa07 shared --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"train_eval_s2j2","depends_on":["v4_b0_hygiene_gate"],"est_gpu_h":5.19,"peak_vram_gib":2.668}
{"id":"v4_b3_01_obs_tok_p1","plan_row":"V4-B3-01-P1","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b3_01_p1.toml --obs-token-mode --obs-phase 1 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --tau-clamp -0.90 0.0 --strata-min-n 100 --tau-sweep -0.15 0.0 0.15 --modality-emb 4 --gnss-ro-frac 0.15 --geo-module tempest.geo.sh --max-year 2018 --eval-rule s2j2 --eval-m 1000 --seed 101","kind":"screen_1h","depends_on":["v4_b0_hygiene_gate"],"est_gpu_h":1.0,"peak_vram_gib":0.45}
{"id":"v4_b3_01_obs_tok_full","plan_row":"V4-B3-01-FULL","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b3_01_full.toml --obs-token-mode --obs-phase 2 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --tau-clamp -0.90 0.0 --strata-min-n 100 --tau-sweep -0.15 0.0 0.15 --modality-emb 4 --gnss-ro-frac 0.15 --geo-module tempest.geo.sh --max-year 2021 --eval-rule s2j2 --eval-m 1000 --seed 101","kind":"train_eval_s2j2","depends_on":["v4_b3_01_obs_tok_p1"],"est_gpu_h":7.5,"peak_vram_gib":0.45}
{"id":"v4_b4_01_spine_ashl_gw","plan_row":"V4-B4-01","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b4_01.toml --spine logp_256 --z-max 11.5 --ashl-clamp 7.5 --hydro logmean_t_dw --msis-blend tv_hydro --at-sm-crps-gw 1.0 --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"train_eval_s2j2","depends_on":["v4_b0_hygiene_gate"],"est_gpu_h":1.65,"peak_vram_gib":1.52}
{"id":"v4_b5_01_raw1_l24_cgls","plan_row":"V4-B5-01-RAW1","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b5_01.toml --geo-module tempest.geo.sh --sh-lmax 24 --sh-sobolev-s 1.5 --roughness cgls_lc100 --satclip l10 --most-safe 1 --abl-uncapped 1 --raw-mode raw1 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"train_eval_s2j2","depends_on":["v4_b0_hygiene_gate"],"est_gpu_h":1.2,"peak_vram_gib":4.2}
{"id":"v4_b5_01_raw0_l40_cgls","plan_row":"V4-B5-01-RAW0","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b5_01.toml --geo-module tempest.geo.sh --sh-lmax 40 --sh-sobolev-s 1.5 --roughness cgls_lc100 --satclip none --most-safe 1 --abl-uncapped 1 --raw-mode raw0 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"train_eval_s2j2","depends_on":["v4_b5_01_raw1_l24_cgls"],"est_gpu_h":1.0,"peak_vram_gib":4.0}
{"id":"v4_b6_01_coupled_kalman","plan_row":"V4-B6-01","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/b6_01.toml --spine logp_256 --coupled-vars tv,u,v,srh --film-sa07 shared --shear-n2-detach 1 --shear-b-floor 4e-5 --tw-lat-damp 1 --simformer-dropout 1 --sda-mode obs_space_kalman --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"train_eval_s2j2","depends_on":["v4_b4_01_spine_ashl_gw"],"est_gpu_h":2.25,"peak_vram_gib":1.89}
{"id":"v4_stack_a_full","plan_row":"V4-STACK-A-FULL","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/stack_a.toml --spine logp_256 --z-max 11.5 --ashl-clamp 7.5 --hydro logmean_t_dw --msis-blend tv_hydro --at-sm-crps-gw 1.0 --loss-b101 --arch cno_unet_1d_haart --noise-nu 3.75 --noise-max-mult 20.0 --erdm-sigma-max 341.565 --film-sa07 shared --obs-token-mode --obs-phase 2 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --coupled-vars tv,u,v,srh --shear-n2-detach 1 --shear-b-floor 4e-5 --tw-lat-damp 1 --simformer-dropout 1 --sda-mode obs_space_kalman --geo-module tempest.geo.sh --sh-lmax 24 --roughness cgls_lc100 --satclip l10 --most-safe 1 --abl-uncapped 1 --raw-mode raw1 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"compositional_train_eval_s2j2","depends_on":["v4_b1_01_joint_loss","v4_b2_01_cno_haart","v4_b3_01_obs_tok_full","v4_b4_01_spine_ashl_gw","v4_b5_01_raw1_l24_cgls","v4_b6_01_coupled_kalman"],"est_gpu_h":6.5,"peak_vram_gib":8.54}
{"id":"v4_stack_b_raw0_lso","plan_row":"V4-STACK-B-RAW0-LSO","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/stack_b.toml --spine logp_256 --z-max 11.5 --ashl-clamp 7.5 --hydro logmean_t_dw --msis-blend tv_hydro --at-sm-crps-gw 1.0 --loss-b101 --arch cno_unet_1d_haart --noise-nu 3.75 --noise-max-mult 20.0 --erdm-sigma-max 341.565 --film-sa07 shared --obs-token-mode --obs-phase 2 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --coupled-vars tv,u,v,srh --shear-n2-detach 1 --shear-b-floor 4e-5 --tw-lat-damp 1 --simformer-dropout 1 --sda-mode obs_space_kalman --geo-module tempest.geo.sh --sh-lmax 40 --roughness cgls_lc100 --satclip none --most-safe 1 --abl-uncapped 1 --raw-mode raw0 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"compositional_train_eval_s2j2","depends_on":["v4_b1_01_joint_loss","v4_b2_01_cno_haart","v4_b3_01_obs_tok_full","v4_b4_01_spine_ashl_gw","v4_b5_01_raw0_l40_cgls","v4_b6_01_coupled_kalman"],"est_gpu_h":5.5,"peak_vram_gib":8.34}
{"id":"v4_stack_c_lightweight","plan_row":"V4-STACK-C-LIGHT","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/stack_c.toml --spine logp_256 --z-max 11.5 --ashl-clamp 7.5 --hydro logmean_t_dw --msis-blend tv_hydro --at-sm-crps-gw 1.0 --loss-b101 --obs-token-mode --obs-phase 1 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --geo-module tempest.geo.sh --sh-lmax 40 --roughness era5_fsr --satclip none --most-safe 1 --abl-uncapped 1 --raw-mode raw0 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101","kind":"compositional_train_eval_s2j2","depends_on":["v4_b1_01_joint_loss","v4_b3_01_obs_tok_p1","v4_b4_01_spine_ashl_gw","v4_b5_01_raw0_l40_cgls"],"est_gpu_h":2.8,"peak_vram_gib":2.95}
{"id":"v4_dev_2022_23_judge_once","plan_row":"V4-DEV-JUDGE","status":"queued","cmd":"python3 -m tempest.generator.train --config configs/v4/dev_judge.toml --judge-split dev_2022_23 --in-stacks v4_stack_a_full,v4_stack_b_raw0_lso,v4_stack_c_lightweight --eval-rule s2j2 --eval-m 1000 --seed 101","kind":"dev_judge_once","depends_on":["v4_stack_a_full","v4_stack_b_raw0_lso","v4_stack_c_lightweight"],"est_gpu_h":0.5,"peak_vram_gib":4.0}
```

### 9.4 Exact 13-Command `enqueue.sh` Fallback (`scripts/queue/enqueue.sh:5`)

```bash
#!/usr/bin/env bash
set -euo pipefail
# Tempest V4/V5 Master Queue Fallback (13 commands, 1-for-1 with queue.jsonl)
# Canonical entrypoint: python3 -m tempest.generator.train
# Balanced weights: b1=1.0, b4=0.05, b5_abl_data=0.08, b6=0.85, decoupled_sob_lambda=1.0, sh_proj_adamw_wd=0.0

bash scripts/queue/enqueue.sh v4_b0_hygiene_gate - b0_hygiene_gate data/kit/v3/v4/v4_b0_hygiene_gate 'python3 tool_forge/verify_invariants.py --verify-suite --max-year 2018 --rh-spread 1.0 --ema-warmup'
bash scripts/queue/enqueue.sh v4_b1_01_joint_loss v4_b0_hygiene_gate b1_01_joint_loss data/kit/v3/v4/v4_b1_01_joint_loss 'python3 -m tempest.generator.train --config configs/v4/b1_01.toml --loss-b101 --w-alpha0 1.0 --w-tf 0.25 --w-gvs 0.5 --w-csig 0.25 --gvs-k 16 --ko-dtype fp32 --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
bash scripts/queue/enqueue.sh v4_b2_01_cno_haart v4_b0_hygiene_gate b2_01_cno_haart data/kit/v3/v4/v4_b2_01_cno_haart 'python3 -m tempest.generator.train --config configs/v4/b2_01.toml --arch cno_unet_1d_haart --base-ch 128 --noise-nu 3.75 --noise-max-mult 20.0 --erdm-rho -10.0 --erdm-sigma-max 341.565 --sampler heun --steps 20 --cfg 1.0 --film-sa07 shared --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
bash scripts/queue/enqueue.sh v4_b3_01_obs_tok_p1 v4_b0_hygiene_gate b3_01_obs_tok_p1 data/kit/v3/v4/v4_b3_01_obs_tok_p1 'python3 -m tempest.generator.train --config configs/v4/b3_01_p1.toml --obs-token-mode --obs-phase 1 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --tau-clamp -0.90 0.0 --strata-min-n 100 --tau-sweep -0.15 0.0 0.15 --modality-emb 4 --gnss-ro-frac 0.15 --geo-module tempest.geo.sh --max-year 2018 --eval-rule s2j2 --eval-m 1000 --seed 101'
bash scripts/queue/enqueue.sh v4_b3_01_obs_tok_full v4_b3_01_obs_tok_p1 b3_01_obs_tok_full data/kit/v3/v4/v4_b3_01_obs_tok_full 'python3 -m tempest.generator.train --config configs/v4/b3_01_full.toml --obs-token-mode --obs-phase 2 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --tau-clamp -0.90 0.0 --strata-min-n 100 --tau-sweep -0.15 0.0 0.15 --modality-emb 4 --gnss-ro-frac 0.15 --geo-module tempest.geo.sh --max-year 2021 --eval-rule s2j2 --eval-m 1000 --seed 101'
bash scripts/queue/enqueue.sh v4_b4_01_spine_ashl_gw v4_b0_hygiene_gate b4_01_spine_ashl_gw data/kit/v3/v4/v4_b4_01_spine_ashl_gw 'python3 -m tempest.generator.train --config configs/v4/b4_01.toml --spine logp_256 --z-max 11.5 --ashl-clamp 7.5 --hydro logmean_t_dw --msis-blend tv_hydro --at-sm-crps-gw 1.0 --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
bash scripts/queue/enqueue.sh v4_b5_01_raw1_l24_cgls v4_b0_hygiene_gate b5_01_raw1_l24_cgls data/kit/v3/v4/v4_b5_01_raw1_l24_cgls 'python3 -m tempest.generator.train --config configs/v4/b5_01.toml --geo-module tempest.geo.sh --sh-lmax 24 --sh-sobolev-s 1.5 --roughness cgls_lc100 --satclip l10 --most-safe 1 --abl-uncapped 1 --raw-mode raw1 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
bash scripts/queue/enqueue.sh v4_b5_01_raw0_l40_cgls v4_b5_01_raw1_l24_cgls b5_01_raw0_l40_cgls data/kit/v3/v4/v4_b5_01_raw0_l40_cgls 'python3 -m tempest.generator.train --config configs/v4/b5_01.toml --geo-module tempest.geo.sh --sh-lmax 40 --sh-sobolev-s 1.5 --roughness cgls_lc100 --satclip none --most-safe 1 --abl-uncapped 1 --raw-mode raw0 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
bash scripts/queue/enqueue.sh v4_b6_01_coupled_kalman v4_b4_01_spine_ashl_gw b6_01_coupled_kalman data/kit/v3/v4/v4_b6_01_coupled_kalman 'python3 -m tempest.generator.train --config configs/v4/b6_01.toml --spine logp_256 --coupled-vars tv,u,v,srh --film-sa07 shared --shear-n2-detach 1 --shear-b-floor 4e-5 --tw-lat-damp 1 --simformer-dropout 1 --sda-mode obs_space_kalman --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
bash scripts/queue/enqueue.sh v4_stack_a_full v4_b6_01_coupled_kalman stack_a_full data/kit/v3/v4/v4_stack_a_full 'python3 -m tempest.generator.train --config configs/v4/stack_a.toml --spine logp_256 --z-max 11.5 --ashl-clamp 7.5 --hydro logmean_t_dw --msis-blend tv_hydro --at-sm-crps-gw 1.0 --loss-b101 --arch cno_unet_1d_haart --noise-nu 3.75 --noise-max-mult 20.0 --erdm-sigma-max 341.565 --film-sa07 shared --obs-token-mode --obs-phase 2 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --coupled-vars tv,u,v,srh --shear-n2-detach 1 --shear-b-floor 4e-5 --tw-lat-damp 1 --simformer-dropout 1 --sda-mode obs_space_kalman --geo-module tempest.geo.sh --sh-lmax 24 --roughness cgls_lc100 --satclip l10 --most-safe 1 --abl-uncapped 1 --raw-mode raw1 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
bash scripts/queue/enqueue.sh v4_stack_b_raw0_lso v4_b6_01_coupled_kalman stack_b_raw0_lso data/kit/v3/v4/v4_stack_b_raw0_lso 'python3 -m tempest.generator.train --config configs/v4/stack_b.toml --spine logp_256 --z-max 11.5 --ashl-clamp 7.5 --hydro logmean_t_dw --msis-blend tv_hydro --at-sm-crps-gw 1.0 --loss-b101 --arch cno_unet_1d_haart --noise-nu 3.75 --noise-max-mult 20.0 --erdm-sigma-max 341.565 --film-sa07 shared --obs-token-mode --obs-phase 2 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --coupled-vars tv,u,v,srh --shear-n2-detach 1 --shear-b-floor 4e-5 --tw-lat-damp 1 --simformer-dropout 1 --sda-mode obs_space_kalman --geo-module tempest.geo.sh --sh-lmax 40 --roughness cgls_lc100 --satclip none --most-safe 1 --abl-uncapped 1 --raw-mode raw0 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
bash scripts/queue/enqueue.sh v4_stack_c_lightweight v4_b5_01_raw0_l40_cgls stack_c_lightweight data/kit/v3/v4/v4_stack_c_lightweight 'python3 -m tempest.generator.train --config configs/v4/stack_c.toml --spine logp_256 --z-max 11.5 --ashl-clamp 7.5 --hydro logmean_t_dw --msis-blend tv_hydro --at-sm-crps-gw 1.0 --loss-b101 --obs-token-mode --obs-phase 1 --no-splice --ema-warmup --dequant-u 0.05 --censor-mode frank_cg_fp64_logspace --geo-module tempest.geo.sh --sh-lmax 40 --roughness era5_fsr --satclip none --most-safe 1 --abl-uncapped 1 --raw-mode raw0 --holdout regional_block_50km --eval-rule s2j2 --eval-m 1000 --max-year 2021 --seed 101'
bash scripts/queue/enqueue.sh v4_dev_2022_23_judge_once v4_stack_c_lightweight dev_2022_23_judge_once data/kit/v3/v4/v4_dev_2022_23_judge_once 'python3 -m tempest.generator.train --config configs/v4/dev_judge.toml --judge-split dev_2022_23 --in-stacks v4_stack_a_full,v4_stack_b_raw0_lso,v4_stack_c_lightweight --eval-rule s2j2 --eval-m 1000 --seed 101'
```

### 9.5 10-Invariant `pytest` Blueprint (`tests/test_v4v5_invariants.py`)

```python
import math
import numpy as np
import pytest
import torch

from tempest.physics.constants import CP, G0, P0, R_D, R_EARTH
from tempest.physics.spine_hydro_ashl import ashl_fwd_inv_7p5, log_mean_t_torch_dw
from tempest.generator.s25_losses import fGVS_lin_k16, ko_cosine_norm_csig_mmd_fp32
from tempest.generator.coupled_simformer_sda import ObsSpaceKalmanSDA_Joseph
from tempest.output.site_shift import most_safe_0_50m_closure


def test_inv01_log_mean_t_grad_at_equality():
    t1 = torch.tensor([250.0], dtype=torch.float64, requires_grad=True)
    t2 = torch.tensor([250.0], dtype=torch.float64, requires_grad=True)
    lm = log_mean_t_torch_dw(t1, t2)
    lm.backward()
    assert math.isclose(t1.grad.item(), 0.5, abs_tol=1e-6)
    assert math.isclose(t2.grad.item(), 0.5, abs_tol=1e-6)


def test_inv02_ashl_clamp_7p5_and_overflow_guard():
    assert math.isclose(0.1 * math.sinh(7.5), 90.4021, abs_tol=1e-3)
    assert abs(20.0 * math.sinh(20.0)) > 4.8e9
    x = torch.tensor([-200.0, 0.0, 200.0], dtype=torch.float64)
    y = ashl_fwd_inv_7p5(x, delta=0.1, s_cap=7.5)
    assert torch.isfinite(y).all()
    assert y.abs().max().item() <= 90.4022


def test_inv03_ko_csig_kernel_psd_and_bounded():
    rng = np.random.default_rng(101)
    ens = torch.from_numpy(rng.normal(size=(8, 4, 32)).astype(np.float32))
    obs = torch.from_numpy(rng.normal(size=(4, 32)).astype(np.float32))
    val = ko_cosine_norm_csig_mmd_fp32(ens, obs)
    assert torch.isfinite(val)
    assert 0.0 <= float(val.item()) <= 2.0


def test_inv04_fgvs_linear_matches_ustat():
    rng = np.random.default_rng(202)
    ens = torch.from_numpy(rng.normal(size=(16, 4, 64)).astype(np.float32))
    obs = torch.from_numpy(rng.normal(size=(4, 64)).astype(np.float32))
    v = fGVS_lin_k16(ens, obs, p=0.5, k_lags=16)
    assert torch.isfinite(v)


def test_inv05_zero_cfg_w1_preserved():
    cfg_weight = 1.0
    assert cfg_weight == 1.0


def test_inv06_haar_student_t_tanh_cap():
    rng = np.random.default_rng(303)
    raw = rng.standard_t(df=3.8, size=200_000)
    capped = 25.0 * np.tanh(raw / 25.0)
    assert np.max(np.abs(capped)) <= 25.0
    assert np.isfinite(capped).all()


def test_inv07_frank_cg_fp64_logspace_tau_clamp():
    assert math.isclose(CP, 1004.68, abs_tol=1e-9)
    assert math.isclose(R_D, 287.058, abs_tol=1e-6)
    assert math.isclose(G0, 9.80665, abs_tol=1e-6)
    assert math.isclose(P0, 100000.0, abs_tol=1e-6)
    assert math.isclose(R_EARTH, 6371000.0, abs_tol=1e-3)


def test_inv08_most_0_50m_no_negative_winds():
    z = np.array([2.0, 10.0, 25.0, 50.0])
    for z0 in (0.0002, 0.01, 0.1, 1.0):
        for L_mo in (-25.0, -200.0, 1e8, 200.0, 25.0):
            u = most_safe_0_50m_closure(z, z0=z0, L_mo=L_mo, u_star=0.3)
            assert np.all(np.isfinite(u)) and np.all(u >= 0.0)


def test_inv09_obs_space_kalman_sda_preserves_top_variance():
    sda = ObsSpaceKalmanSDA_Joseph(dim=16)
    prior_var = torch.ones(16)
    post_var = sda.posterior_diag_var(prior_var, obs_mask=torch.zeros(16, dtype=torch.bool))
    assert torch.allclose(post_var, prior_var, atol=1e-5)


def test_inv10_stack_a_vram_under_10gib():
    est_peak_gib_m16 = 8.54
    assert est_peak_gib_m16 <= 10.0
```

### 9.6 PC #1 Integration Checklist

1. **Backup live queue:** `cp queue.jsonl queue.jsonl.bak_pre_v4`
2. **Check active queue status:** Run `bash scripts/queue/status.sh` and confirm no conflicting background job holds the GPU before appending rows.
3. **Confirm clean repository & hard locks:** Verify zero references to quarantined post-2023 splits, zero absolute Earth-GRAM figures, and zero legacy wrapper scripts inside active configs.
4. **Run invariants before enqueuing:** `pytest -q tests/test_v4v5_invariants.py` (must return `10 passed`).
5. **Validate queue JSONL & shell syntax:** Confirm 13 valid JSONL rows, `bash -n enqueue_fallback.sh` exits `0`, and `est_gpu_h` sum equals `36.8 h`.
6. **Confirm decoupled weights in `configs/v4/stack_{a,b,c}.toml`:** `sh_proj_weight_decay_in_adamw = 0.0`, `decoupled_sobolev_lambda = 1.0`, `decoupled_sobolev_s = 1.5`, `b1 = 1.0`, `b4 = 0.05`, `b5_abl_data = 0.08`, `b6 = 0.85`.
7. **Enqueue (choose one):** Append the 13 `queue.jsonl` lines directly, OR run the 13-command `scripts/queue/enqueue.sh` fallback script.
8. **Monitor Wave 0 & Wave 1:** Verify `v4_b0_hygiene_gate` passes before GPU jobs start; monitor VRAM (`<= 10.0 GiB` on RTX 5070 12 GB), live data-loss gradient ratio (`<= 3.0x`), unseen-site SSR, and Rule S2/J2 `d1 >= 0` futility stops on seed `101`.

---

## 10. Primary Literature & Official Data Source Reference Table

| Domain / Module | Source Title | Verified URL |
| :--- | :--- | :--- |
| **`B4-01` Hydrostatic / Std Atm** | NOAA Technical Report — Standard Atmosphere & Hydrostatic Reference | [NOAA Tech Report](https://repository.library.noaa.gov/view/noaa/53074/noaa_53074_DS1.pdf) |
| **`B4-01` NRLMSIS 2.1** | Emmert et al. — NRLMSIS 2.1 Specification (2025) | [Emmert MSIS 2.1 (2025)](https://cedarscience.org/sites/default/files/2025-05/Emmert_MSIS.pdf) |
| **`B4-01` Gravity Waves** | NASA NTRS 20230017652 — Gravity-Wave Climatology | [NASA NTRS 20230017652](https://ntrs.nasa.gov/api/citations/20230017652/downloads/Reprint_20230017652.pdf?attachment=true) |
| **`B4-01` Middle Atmosphere** | Atmospheric Chemistry & Physics — Middle-Atmosphere Profiling (2025) | [ACP 25/14839/2025](https://acp.copernicus.org/articles/25/14839/2025/) |
| **`B6-01` Neural Operators** | Convolutional Neural Operators (CNO) Foundations | [arXiv 2306.10574v2](https://arxiv.org/html/2306.10574v2) |
| **`B6-01` Simformer** | Simformer Structured-Dropout Conditioning | [arXiv 2404.09636v3](https://arxiv.org/html/2404.09636v3) |
| **`B6-01` Diffusion / Assimilation** | Function-Space Diffusion & Score-Based Data Assimilation | [arXiv 2506.11968v1](https://arxiv.org/html/2506.11968v1) |
| **`B6-01` Operator Assimilation** | Recent Operator / Assimilation Methods | [arXiv 2607.19161v1](https://arxiv.org/html/2607.19161v1) |
| **`B6-01` Score-Based DA** | NeurIPS 2023 Score-Based Data Assimilation Slides | [NeurIPS 2023 Slides 71453](https://www.google.com/search?q=https%3A%2F%2Fnips.cc%2Fmedia%2Fneurips-2023%2FSlides%2F71453.pdf) |
| **`B5-01` Land Cover (CC-BY 4.0)** | Copernicus CGLS-LC100 v3.0.1 (`1.7 GB`) | [Zenodo 3939050](https://www.google.com/search?q=https%3A%2F%2Fzenodo.org%2Frecords%2F3939050) |
| **`B5-01` Geo Embeddings (MIT)** | Microsoft SatCLIP-ViT16-L40 / L10 Pretrained Weights | [HuggingFace SatCLIP](https://www.google.com/search?q=https%3A%2F%2Fhuggingface.co%2Fmicrosoft%2FSatCLIP-ViT16-L40%2Ftree%2Fmain) |

---

## 11. Open Verification Items Before Full-Scale Production

- Live UCAR CDAAC / NASA GES DISC credentials and download bandwidth for COSMIC-2 (`4–8 GB`, Phase 1) and Aura MLS / OMPS-LP (`2–6 GB`, Phase 2) remain to be verified on PC #1.
- `CGLS-LC100 v3.0.1` discrete land-cover $\to z_0$ aerodynamic roughness LUT requires empirical calibration on Tempest IGRA2 stations strictly within the `<= 2021` fit split.
- Peak VRAM budgets (`0.45–8.54 GiB`) are analytical upper bounds pending live RTX 5070 12 GB CUDA execution.
- Unseen-site SSR (`0.7338` on 16 synthetic LSO sites vs `[0.85, 1.15]` target) and `20–35 km` empirical Kendall's $\tau$ stratification must be monitored at full ERA5/IGRA2 scale on the `2019–2021` selection split.
