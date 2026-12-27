# Tempest-ARKNET V4/V5 — One-Time Queue & Code Integration Brief (Pass 2: 0–100 ft Boundary Layer, Geo-Statics & Multi-Modal 0–80 km Observations)

**Purpose:** One-time setup & integration pass on PC #1 running on a clean branch (**`v4v5-pass2`**) branched from latest `main` (after `v4v5-pass1` is merged). You are implementing, unit-testing, and staging the **Pass 2 V4/V5 modules**—**`B5-01`** (0–50 m clamped MOST, Solar-Clock, uncapped ABL head, decoupled Sobolev SH, open-license geo-statics), **`B5-02`** (0–100 ft / 0–30 m diurnal & night-calm hooks for `mr.18` / `mr.44` / `mr.45`), and **`B3-01`** (multi-modal masked native observation tokenization across IGRA2, COSMIC-2 GNSS-RO, Aura MLS, and ISD/SYNOP)—plus compositional stack configs (`Stack A / B / C`). **Do NOT start a loop, do NOT run long GPU training, do NOT edit live `queue.jsonl` directly, and do NOT `git push`.**

## 1. Non-Negotiable Locks & Lessons Carried Forward from Pass 1

- **Branch & Outbox Staging (Zero Live Queue Collision):**
  - Branch from current `main` (after `v4v5-pass1` merge) as **`v4v5-pass2`**.
  - Never modify live `queue.jsonl` or any `done`/`running` row. Stage all validated job rows, Blueprint-ready idea rows, and handover notes in **`data/kit/v3/agent_bridge/outbox/v4_pass2/`**:
    - `HANDOVER_V4_PASS2.md`
    - `jobs_v4_pass2.jsonl`
    - `ideas_v4_pass2.jsonl`
  - Validate `jobs_v4_pass2.jsonl` via a **trial merge on a temporary copy** of live `queue.jsonl` (verifying JSONL syntax, zero circular dependencies, and exact `dispatch.py` schema) and delete the temp copy when done.
- **Temporal Split Lock (CRITICAL):**
  - Every S2 screen job evaluated on the `2019–21` choose set MUST train with **`--max-year 2018`** (NEVER `--max-year 2021`, which leaks `2019–21` into training!).
  - Reserve `--max-year 2021` strictly for the final manual-go `DEV 2022–23` retrain after user review of S2 winners. **Do NOT stage or enqueue `v4_dev_2022_23_judge_once` as auto-run.**
  - Never touch `2024–26`, `data/raw/locked_2024_26`, `nexrad_nvw_t3`, `2025-11/12 ERA5`, `dl_gruan/*.nc`, or `s6_condition_eval.py`.
- **Seed-1 Futility First (Rule S2/J2):**
  - Every staged GPU screen MUST run **seed `101` first** (`d_1 < 0` futility gate) before triggering seeds `202` and `303`, with **`m = 1000`** evaluation. Never stage all 3 seeds unconditionally in parallel.
- **Pure Raw-First, Earth-GRAM & Privacy Locks:**
  - Pure raw output only (no `HIDES`, climatology blends, or inference sounding banks; `rh_spread = 1.0` default in `--raw`).
  - Earth-GRAM strictly as ratios or W/T/L (zero absolute values).
  - Zero personal names or local Windows user paths (`<HOME>`) in any file, test, or commit.
- **Hardware & Zero-CFG Locks:**
  - Single **RTX 5070 12 GB** (`<= 10.0 GiB` peak training VRAM). Multi-second inference and 200 MB–2 GB bundles allowed.
  - Strict **`cfg = 1.0`** lock (`w > 1.0` is permanently falsified).
- **Flags-Off Parity & Graceful Missing-Asset Handling:**
  - All Pass 2 features MUST be behind opt-in CLI flags so existing V3 and Pass-1 behavior is byte-identical when flags are off.
  - Code data loaders so unit tests and 1-step GPU smoke checks pass cleanly on synthetic/fallback inputs (e.g., `--roughness era5_fsr`, `--satclip none`) even if external downloads (`CGLS-LC100`, `COSMIC-2`, `ISD/SYNOP`, `Aura MLS`, tower data) are still in progress or absent from the worktree.

## 2. Module 1 — `B5-01`: 0–50 m Safe MOST, Solar-Clock, Uncapped ABL, Decoupled Sobolev SH & Open-License Geo-Statics

Verify every `file:line` anchor against live `main` before editing:

1. **Decoupled Parameter-Space Sobolev SH (`tempest/geo/sh.py:1-38`, shared with `B3-01`):**
   - Canonical SH encoder (`L_max` configurable `24..40`, default `s = 1.5`, `alpha = 1e-4`, `lambda_sob = 1.0`).
   - **CRITICAL optimizer rule (`tempest/generator/train.py:822-845`):** Set `weight_decay = 0.0` in AdamW for `sh_proj.weight` and apply decoupled Sobolev decay **strictly after `opt.step()`** (never inside the data loss, which caused `192.249x` gradient-norm imbalance):
     $$W_{\text{sh}} \leftarrow W_{\text{sh}} \odot \operatorname{clip}\!\left(1 - \eta \cdot 12.0 \cdot \lambda_{\text{sob}} \cdot \left(\frac{\ell}{\ell_{\max}}\right)^{2s},\; 0,\; 1\right).$$
2. **Fractional-Daylight Solar-Clock (`scripts/global/add_solar_feature.py:1-91`, `tempest/generator/features.py:38-48`):**
   - Compute and wire 5 solar-clock features replacing crude hour-of-day sin/cos:
     $$\tau_{\text{sol}} = \frac{t - t_{\text{sunrise}}}{t_{\text{sunset}} - t_{\text{sunrise}}}, \qquad \left[\tau_{\text{sol}},\; \cos\theta_z,\; \frac{d(\cos\theta_z)}{dt},\; \mathbb{I}_{\text{polar\_night}},\; \mathbb{I}_{\text{midnight\_sun}}\right].$$
   - Guard polar-night / midnight-sun edge cases (zero daylight duration) so $\tau_{\text{sol}}$ stays finite (`0.0` or `0.5` with indicator flag set) with zero `NaN`/`Inf`.
3. **Uncapped $C^1$ Cosine-Gated `3.5 km` ABL Head (`tempest_arknet/gram_output.py:104,224`, `tempest/generator/train.py`):**
   - Remove the hard `BL_H_MAX_M = 1500.0` cap:
     $$h_{\text{BL}} = 1000 \cdot \operatorname{softplus}(h) + 100\ [\mathrm{m}], \qquad w_{\text{ABL}}(z) = \frac{1}{2}\!\left[1 + \cos\!\left(\pi\,\operatorname{clip}\!\left(\frac{z - (h_{\text{BL}} - \delta)}{2\delta},\, 0,\, 1\right)\right)\right].$$
4. **Safe Clamped Businger–Dyer / Beljaars–Holtslag MOST `0–50 m` (`tempest/output/site_shift.py:47-70`):**
   - Implement `most_safe_0_50m_closure(...)` ($\kappa = 0.40$) behind `--most-safe 1`:
     $$z_{\text{eff}} = \max(z,\, z_0 + 0.1), \quad z_{0h} = \max(0.1\,z_0,\, 10^{-5}), \quad u_*^{\text{eff}} = \max(u_*,\, 0.05), \quad \zeta_{\text{eff}}, \zeta_0, \zeta_{0h} \in [-10, 10],$$
     $$U(z) = \frac{u_*^{\text{eff}}}{0.40}\!\left[\ln\!\frac{z_{\text{eff}}}{z_0} - \psi_m(\zeta_{\text{eff}}) + \psi_m(\zeta_0)\right], \qquad \theta(z) = \theta_0 + \frac{\theta_*}{0.40}\!\left[\ln\!\frac{z_{\text{eff}}}{z_{0h}} - \psi_h(\zeta_{\text{eff}}) + \psi_h(\zeta_{0h})\right], \qquad T(z) = \theta(z) - 0.0098\,z.$$
   - Unstable ($\zeta < 0$, Paulson 1970, $x = (1 - 16\zeta)^{1/4}$): $\psi_m = 2\ln\frac{1+x}{2} + \ln\frac{1+x^2}{2} - 2\arctan x + \frac{\pi}{2}$, $\psi_h = 2\ln\frac{1+x^2}{2}$.
   - Stable ($\zeta \ge 0$, Beljaars–Holtslag 1991, $a=1.0, b=\tfrac{2}{3}, c=5.0, d=0.35$): $\psi_m = -[a\zeta + b(\zeta - c/d)e^{-d\zeta} + bc/d]$, $\psi_h = -[(1 + \frac{2}{3}a\zeta)^{3/2} + b(\zeta - c/d)e^{-d\zeta} + bc/d - 1]$.
   - **Mandatory check:** Include exact $+\psi_m(\zeta_0)$ and $+\psi_h(\zeta_{0h})$ terms (omitting $+\psi_m(\zeta_0)$ causes a `+3.2117 m/s` bias at $z=10\text{ m}, z_0=1.0\text{ m}, \zeta=+10, u_*=0.30\text{ m/s}$). Clamp final $U(z) \ge 0$ only after verifying `0/180` anomalies on the natural formula.
5. **Open-License Geo-Statics & Split-Clean `--raw0` / `--raw1` LSO (`tempest/geo/statics.py`, `tempest/geo/clim_global.py`, `tempest/geo/tropo_clim.py`, `tempest/geo/holdout.py`):**
   - Support `--roughness {era5_fsr, cgls_lc100}` (Copernicus CGLS-LC100 v3.0.1, `1.7 GB`, CC-BY 4.0 + zero-download ERA5 `fsr`) and `--satclip {none, l10}` (MIT SatCLIP-ViT16-L10, `97.8 MB`) + streamed GLO-30 DEM when cached locally.
   - Implement `--raw-mode {raw0, raw1}` (`raw0` drops all 52 climatology inputs: 51 `clim_2deg.npz` + `ztrop_clim`; `raw1` uses split-clean `<= 2018` / `<= 2021` refit) and `regional_block_50km` disjoint spatial-cluster LSO (`min_dist_to_bank >= 50.0 km`).
   - Peak VRAM target: `<= 4.20 GiB` (`110k–178k` head params).

## 3. Module 2 — `B5-02`: 0–100 ft (`0–30 m`) Low-Level Hooks & Crucible-Ready Extensions (`mr.18` / `mr.44` / `mr.45`)

Target the three documented 0–100 ft weaknesses without overlapping `B5-01`:

1. **Low-Level Diagnostic Hook for `mr.18` (2, 10, 30, 100, 200 m):**
   - Add a reusable low-level evaluation helper (e.g., `tempest/eval/low_level_metrics.py`) that computes from any ensemble output on `[2, 10, 30, 100, 200] m` AGL:
     - **10 m & 30 m diurnal wind-amplitude ratio** (predicted diurnal peak-to-trough vs observed, tracking progress beyond the current 21% vs ERA5's 40%).
     - **Calm-wind & nocturnal-inversion regime error** (`U_10m < 1.5 m/s` frequency calibration and `T_30m - T_2m > 0` inversion rate/magnitude, directly feeding `mr.45`).
     - **0–50 m MOST sanity** (zero negative speeds, neutral `U2/U10` ratio, lapse coverage).
     - **0–200 m Ekman wind-turning error** (signed veering/backing angle).
2. **Stage Blueprint-Ready Idea Rows in `ideas_v4_pass2.jsonl` (for `claude3` Crucible AFTER `mr.18` + `mr.44` land — do NOT invent unverified equations or auto-queue):**
   - **`v4_b5_02a_diurnal_terrain_split` (`C-7` concept):** Decouple solar-clock diurnal phase modulation from static terrain/roughness features when training on hourly ISD/ASOS surface reports (`mr.44`), preventing terrain roughness from aliasing into diurnal amplitude.
   - **`v4_b5_02b_night_calm_gate` (`C-8` concept):** Regime-gated calm / nocturnal-inversion mixture head directly targeting `mr.45` and the 7 calm-deficient stations.
   - **`v4_b5_02c_ekman_turning_low_shear` (`C-1v2`/`C-3v2`/`C-5v2` concept):** Smooth-Coriolis Ekman turning + vertically-coupled 0–200 m shear head, gated strictly on `mr.18` + `mr.44` + `B5-01` results.

## 4. Module 3 — `B3-01`: Multi-Modal Masked Native Observation Tokenization (`IGRA2 + COSMIC-2 GNSS-RO + Aura MLS + ISD/SYNOP`)

Verify every `file:line` anchor against live `main` before editing:

1. **Multi-Modal Masked Observation Token Encoder (`tempest/generator/model.py:387-445`):**
   - Modality ID table `nn.Embedding(4, d)` across `{0: IGRA2, 1: GNSS-RO, 2: Limb-AKM, 3: SYNOP/ISD}` (directly uniting `mr.44` hourly surface reports with the 0–80 km column):
     $$e_i = E_{\text{mod}}[m_i] + \phi_z(z_i, \ln p_i) + \phi_t(\Delta t_i, \tau_{\text{sol}, i}) + \phi_{\text{geo}}\!\left(\text{SH}_{\text{reg}}(\text{lat},\text{lon}),\, d_{\text{coast}},\, \text{TPI}\right) + W_{\text{val}}[m_i]\,x_i + W_{\text{err}}[m_i]\,\sigma_{\text{obs},i}.$$
   - Strict key-padding masks; zero `MAX_GAP = 2000 m` blanking; zero profile dropping.
2. **IGRA2 Release-Minute Preservation & Exact Uniform Dequantization (`tempest/ingest/igra_to_heights.py:101-143`):**
   - Preserve true release minute (`rel`) instead of `t_store` (eliminates `+0.75 h` bias / `0.82 h` SD that smears the surface diurnal transition).
   - Apply $U(-0.05, +0.05)\ \mathrm{K}$ and $U(-0.05, +0.05)\ \mathrm{m\,s^{-1}}$ dequantization strictly to native IGRA2 training targets (empirical variance `~8.333e-4`).
3. **Bypass Upper-Air Splice (`tempest/generator/train.py:400-421, 1555-1604`):**
   - When `--no-splice` is active, bypass `anchor_splice`, `ft_anchor_taper` (`>= 11 km`), and the `1 km` sonde-`T` cap (`uvrhT1kdb`).
4. **Forward Operators (`tempest/physics/obs_operators.py`, new):**
   - **Phase-1 COSMIC-2 GNSS-RO (`8–35 km`, Smith–Weintraub):** $N(z) = 77.6\,P(z)/T(z) + 3.73\times 10^{5}\,e(z)/T(z)^2$, $N_{\text{dry}}(z) = 77.6\,P(z)/T(z)$.
   - **Phase-2 Limb AKM (`35–80 km`, Aura MLS v5 / OMPS-LP):** $H_m(X) = x_a + A_m\,(X - x_a)$.
5. **FP64 Log-Space Empirical-Sign Frank Copula-Graphic & Strict `q > 0.65` Tail Routing (`tempest/physics/censoring_frank_cg.py`, new):**
   - $\hat{\tau} = \operatorname{clip}(\tau_{\text{emp}}, -0.90, 0.0) \implies \theta \in [-38.281218, 0.0]$ via Debye $D_1(\theta) = \int_0^1 \frac{\theta u}{\operatorname{expm1}(\theta u)}\,du$, $\tau(\theta) = 1 + \frac{4}{\theta}(D_1(\theta)-1)$.
   - Log-space generator ($a = -\theta > 0$):
     $$\phi(s) = -\!\left[a s + \operatorname{log1p}(-e^{-as}) - \bigl(a + \operatorname{log1p}(-e^{-a})\bigr)\right], \qquad \phi^{-1}(y) = \operatorname{clip}\!\left(\frac{\operatorname{softplus}_{\text{safe}}\!\left(-y + a + \operatorname{log1p}(-e^{-a})\right)}{a},\, 0,\, 1\right).$$
   - Hierarchical pooling `station -> (lat_band x season) -> (global x season)` to `n >= 100`, sensitivity sweep `delta in {-0.15, 0.0, +0.15}`, and strict `20–35 km` tail routing ($F^{-1}(q) = F_{\text{CG}}^{-1}(q)$ for $q \le 0.65$, $F_{\text{GNSS-RO}}^{-1}(q)$ for $q > 0.65$).
   - Peak VRAM target: `<= 0.45 GiB` (`~1.43M` params).

## 5. Configs, Staged Queue Rows (`outbox/v4_pass2/`) & Verification

1. **Create configs:** `configs/v4/{b5_01_raw1,b5_01_raw0,b3_01_p1,b3_01_full,stack_a,stack_b,stack_c}.toml` using the verified balanced weights (`b1=1.0`, `b4=0.05`, `b5_abl_data=0.08`, `b6=0.85`, `decoupled_sobolev_lambda=1.0`, `sh_proj_weight_decay_in_adamw=0.0`, `cfg=1.0`, `CP=1004.68`).
2. **Stage `data/kit/v3/agent_bridge/outbox/v4_pass2/jobs_v4_pass2.jsonl`** (ALL choose-set screens MUST use **`--max-year 2018`**, **`--eval-m 1000`**, and **seed-1 `101` futility first** before `202`/`303`):
   - `v4_p2_invariants_gate` (`pytest -q tests/test_v4v5_pass2_invariants.py`, `0.0 GPU-h`).
   - `v4_b5_01_raw1_l24_s101` -> `s202, s303` (`depends_on: ["v4_p2_invariants_gate"]`, `--max-year 2018`, `1.2 GPU-h`, gated on `CGLS-LC100` + `mr.18` availability; include a zero-download `era5_fsr` fallback config note).
   - `v4_b5_01_raw0_l40_s101` -> `s202, s303` (`depends_on: ["v4_b5_01_raw1_l24_s101"]`, `--max-year 2018`, `1.0 GPU-h`).
   - `v4_b3_01_obs_tok_p1_s101` -> `s202, s303` (`depends_on: ["v4_p2_invariants_gate"]`, `--max-year 2018`, `1.0 GPU-h`, gated on slim COSMIC-2 `<= 2018`).
   - `v4_b3_01_obs_tok_full_s101` -> `s202, s303` (`depends_on: ["v4_b3_01_obs_tok_p1_s101"]`, `--max-year 2018`, `7.5 GPU-h` incremental, gated on Aura MLS + ISD/SYNOP `<= 2018`).
   - `v4_stack_{a,b,c}_s2_s101` -> `s202, s303` (`--max-year 2018`, multi-parent `depends_on` preserved, `<= 8.54 GiB` peak VRAM).
   - **Do NOT stage `v4_dev_2022_23_judge_once`** (manual user-go only after S2 winners are reviewed).
3. **Create `tests/test_v4v5_pass2_invariants.py`** covering:
   - `INV-P2-01`: 180-regime clamped MOST sweep (`0/180` anomalies, neutral `U2/U10 ≈ 0.72295`, exact $+\psi_m(\zeta_0)$ test verifying removal of `+3.2117 m/s` bias).
   - `INV-P2-02`: Decoupled Sobolev SH (`sh_proj.weight_decay == 0.0` in AdamW; monotonic high-degree attenuation; finite grads).
   - `INV-P2-03`: Uncapped $C^1$ cosine-gated ABL (`h_BL > 1500 m` reachable, smooth gate).
   - `INV-P2-04`: Solar-Clock mid-latitude, equator, polar-night, and midnight-sun finiteness.
   - `INV-P2-05`: FP64 Frank Copula-Graphic roundtrip error `< 1e-12` across `tau in [-0.90, 0.0]` + strict `q > 0.65` tail routing.
   - `INV-P2-06`: IGRA2 `U(-0.05, +0.05)` dequantization variance check (`~8.333e-4`) + release-minute preservation.
   - `INV-P2-07`: Flags-off parity (byte-identical default V3 behavior) + 1-step GPU smoke check `<= 10.0 GiB` VRAM on all new configs.
4. **Write `HANDOVER_V4_PASS2.md`** summarizing: exact files touched, `pytest` counts (separating missing-worktree-asset failures from real regressions), smoke-check results, any deviations/rulings made, and exact data prerequisites needed before Main unblocks each staged row. **Commit on `v4v5-pass2`, do not push, and STOP cleanly (no loop).**
