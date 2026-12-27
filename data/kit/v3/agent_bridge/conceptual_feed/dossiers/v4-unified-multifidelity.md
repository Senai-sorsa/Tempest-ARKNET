# Horizon B Clean-Sheet Architecture Blueprint: Tempest-ARKNET V4 v3 ("Unified Multi-Fidelity")

Pass 32 (draft) → Pass 33 (Red-Team v2, `99672748`) → **Pass 64 (v3: Aligned with `D-01`–`D-24`, `task_020`, `proactive_032`, `790754ad`, Crucible #8, `SQC-9`, `SQC-10`!)** | Date: 2026-12-25 | **100% Zero-Compute Conceptual Architecture**
Tags: `[VERIFIED_REPO]` | `[VERIFIED_LIT]` | `[DERIVED]` | `[CONCEPTUAL]`.
*Scope: Long-horizon clean-sheet design synthesizing Passes 1–64 (`SQC-1..10`, `PAPERS.md`, `CEILINGS.md`, `ROCKETRY_SENSITIVITY.md`, `DATASETS.md` v4, `PUZZLES.md`, live outcomes `proactive_018/021/023/027/030`, `task_020`, `08609b66` rulings `D-01..D-24`, `41806789` `pc2-integration`). V4 starts AFTER V3 freezes!*

---

## 1. Design Principle: Delete the Compensating-Patch Stack, Keep What Survived

- **KEEP (empirically survived!):**
  1. **Difference-space `cumsum` parameterization (`SQ-02`, `tempest/profiles/diff.py:1-12`):** `Main`'s live 60k-row toy (`44b83759`, killing `proactive_018`) proved real-unit `κ = 136 (u), 169 (v), 689 (T)` with `T` steps `39×` finer than levels — difference space keeps start draws smooth and wins level CRPS by `~0.4%`.
  2. **Strictly proper `afcrps + es/sqrt(D)` core (`SQ-01`):** Survived `SQC-1` + Crucible #2 (`multiscale-imq-kernel-score` killed). *Fix `F4`: add `+1e-12` inside `model.energy_score` `.norm()` (`model.py:531,533`)!*
  3. **Sum-and-difference layer-pair proper scores (`layer_weight` `0x58/0x64` + `layer_cross_weight` `0x71`):** `layer_weight` restored tropical T coupling (`-.063 → -.638`) while uncovering narrow polar T (`iss.50`). **`0x71` status (exact):** *seed 1 go-on, seed 2 pending* (`v-T +.041 → +.293` vs balloons `+.29`, CRPS `+.01%`, but two tropical T links drifted `.059`/`.073` vs `.05` strict limit and `low Ri 3–6 km` rose `+1.5/1000`, polar `+2.9`).
  4. **`K = 4` independent seeded ensembles (`0pq`)** + **already-merged Cholesky `draw_z` (`790754ad`, `proactive_027`)** + **1-way station-block bootstrap + era-anchor gates (`447efb30`, `proactive_023`)** + **`D-01` 3-seed mean / S2-J2 (`m=1000`, fit-only tails, futility stop)** + **`D-02` smooth `tanh(lat/10)` ONLY** (no lon, no harmonics).
- **DELETE / REFACTOR (proven root causes of cascading faults):**
  1. **Random-day `depart_bank` + `ft_anchor_splice` (`SEAM-1/2`)** → **MASSIVELY CONFIRMED in Passes 60:** `task_020` proved random-day `depart_bank` supplies `64–81%` of lost-direction variance (so restoring raw cov hurts all 9 step cells `+2.0..+5.2%`!), AND `proactive_032` proved `anchor_splice` flips `T 5–11 vs 12–18` from `-.40` to `+.10` in `JointLoss`! **PRIMARY path = `SQC-4 A2` (paired conditional `(T, u, v)` residuals + L2-shrunk `mr.31`)**; Stage-1B upgrade = `SQC-4 A1` (unified `H(x)` with parametric sub-grid variance).
  2. **Discrete Turner/Golder BL + capped `-5*min(zeta,1)` (`F13`)** → **linear-asymptote `BH91` (`φ_m ~ 1 + cζ ⇒ s → (z−10)/40`) or `BD_clip` (`ri <= 0.15`, `-40.37%`!) — NEVER logarithmic-tail `CB05` for endpoint-anchored `10–50 m`!** *(Crucible #8 `21f310fb` killed `CB05`: rebounds to neutral log on `Ri_b > 0.15`!)* Pair with global **`CGLS-LC100 v3.0.1 + ERA5 fsr` (`< 2 GB`, `D-14` approved!)** and fix `site_shift` `"reindex"` (`shift_wind=False`) T-vs-wind height mismatch! Also obey **`D-20`** (tall towers `CC BY-NC` judge-only) and **`D-22`** (ERA5 depth table comparator-only `RAW-1`).
  3. **Batch-coupled `subgrid.py:208` `tprime` RMS + hard `2/10/18 km` splices (`SQC-9`)** → fixed `<= 2018` `rms_ref[band]` + per-member keyed RNG (`mr.49`) + `T_HYDROSTATIC` test + `C¹` `2/10/18 km` tapers + `fr5_rotary.py` (pending log audit) + `pc2` member-lapse shift (`iss.48`). *(Note `D-05`: NO real balloon pieces at inference!)*
  4. **Training regime blind spots (`SQC-10`)** → `m_final=16` (`120` pairs vs `6`, already in `train.py:58,1892`!), gradient clipping check (`train.py:1940` currently `float("inf")`), `store_dtype="float32"` precision test vs `κ=136/169/689`, Karras power-law EMA replacing constant `0.999`.
  5. **Runtime sampling (`SQC-7` / `proactive_030`)** → pure per-member Owen (1998) RQMC at `M=128/256` (`<250 ms`), fixing `rebuild_bench.py:411` hardcoded `seed=i` and `sample.py:179` `eps[i::4]` quadrant locking!

---

## 2. Clean-Sheet V4 v2 Architecture Diagram

```mermaid
flowchart TD
    IN["Inputs: Grid/Climate + Static Terrain +<br/>CC BY 4.0 Sector z0/d0 (z-d0 blend, historical note)<br/>+ Continuous Harmonic Calendar (iss.37)"] --> CORE
    EPS["Keyed Per-Member Stream (M=1 == M=100[0])<br/>Partitioned eps: [0:8 Student-t | 8:8+S L2-shrunk mr.31 | 8+S:8+S+8 M9]"] --> CORE

    CORE["V4 0-18 km Core Generator (K=4 Independent Seeds)<br/>Difference-Space cumsum (SQ-02 kept) + depth sweep (~50.9 MB @ d=2)<br/>+ Optional M9 pre-SiLU State Gate (proactive_021)"] --> SPLIT["Unified Output in Raw Height-Difference Space"]

    SPLIT --> OP1["H_ERA5(x): Altitude/cos(lat)-Aware<br/>Smoother + Parametric Sub-Grid Variance<br/>(Stage 1B; fallback SQC-4 A2!)"]
    SPLIT --> OP2["H_Sonde(x): Report-Level Mask<br/>(op_mask mr.30 refactored w/ obs_op,<br/>grid-frame iss.45, bad-lon dropped iss.46)"]
    SPLIT --> OP3["H_Sfc(x): Hourly 10 m Wind/Gust<br/>GHCNh CC0 + ASOS 1-min (iss.29/40)<br/>Per-Station Calm-Threshold Tobit CRPS<br/>(7 mr.45 stations flagged!)"]
    SPLIT --> OP4["H_RO(x): ROM SAF <=2018 / COSMIC-2<br/>15-30 km Dry (or 1D-Var wet) + R_RO(z,lat)<br/>200-300 km Horizontal Limb Footprint"]

    OP1 --> LOSS["Strictly Proper Multi-Fidelity Loss<br/>afcrps(eps-safe es/sqrt(D)) + step + shear_tail (F5 aligned)<br/>+ layer_weight + layer_cross_weight (0x71, seed-2 gated)<br/>+ C-2 Debiased Cross-Band Wind (5-12 x 12-18 km)<br/>+ Vario-ONLY dz Weights (0-1 km node CRPS KEPT!)"]
    OP2 --> LOSS
    OP3 --> LOSS
    OP4 --> LOSS

    SPLIT --> UP["18-90+ km Conditional Upper Column (SEAM-3/5)<br/>Damped Schur Block-Markov (rho(A)<=1-eps, lambda_min>0, 0x5d)<br/>+ SABER/MLS <=2018 & MIGHTI 2020-21 (iss.38)<br/>+ Single Hydrostatic Integration + Matched CB05/BH91 BL"]
    UP --> OUT["0-90+ km Keyed Stochastic Column<br/>+ Fixed rms_ref Subgrid (mr.49/52)<br/><= 75 MB ONNX, <= 250 ms P95"]
```

---

## 3. Five Hardened Architectural Pillars (Red-Team Fixes Applied)

### Pillar 1 — Multi-Fidelity Supervision (`SQC-4 A2` Primary → `A1` Staged!)
- **Required code refactor before Stage 1B (`[VERIFIED_REPO]`):** `train.py:1431-1432` currently raises `ValueError("op_mask does not combine with fill_mask, obs_op, ...")`, and `train.py:927-933` strips ERA5 rows from validation when `obs_op=True`. Refactor both to compose cleanly with **separate ERA5 vs balloon validation logs**.
- **Fixing `H_ERA5` nullspace unidentifiability (`FATAL` hole patched!):**
  - Replace single scalar `sigma` (`train.py:239-248`) with `sigma(z, cos(lat))` tied to ERA5 effective horizontal/vertical resolution **plus an explicit parametric sub-grid variance term** (fitted strictly from collocated `<= 2018` radiosonde pairs — zero free nullspace!).
  - **Clean fallback/primary:** Start Stage 1A with **`SQC-4 A2`** (grid-frame `frame_departure.py` paired conditional `(T, u, v)` residuals matched by `(N², |S|, RH, band)`, zero `ft_anchor_splice` via `A3` marginal-only upper anchor!) and only graduate to `H_ERA5` Stage 1B if Stage 1B matches or beats `A2` on `2019–21` ocean/sparse proxies!
- **Regularizing `mr.31` `site_effect` (`MAJOR` hole patched!):**
  - Current `train.py:870-876, 1559-1562` uses `sd = 0.3` (`91%` static station code variance!), **`weight_decay = 0.0`**, and `site_effect_lr = 0.01`, whereas the honest unseen-pad offset (`~0.3 K`, `iss.49`) is only **`0.73%` of `6–12 km` weather variance** (`0.3²/3.5²`)!
  - Fix: add **explicit L2/KL shrinkage (`weight_decay > 0` or learned scalar `σ_site` capped near `~0.3 K`)**, audit mutual information between `z_site` and held-out latitude/season, and enforce **strict `eps` index partitioning**: `[0:8]` Student-t | `[8:8+S]` `site_effect` | `[8+S:8+S+8]` `M9` (note `site_effect` disables `antithetic`/`pair_weight` at `train.py:1438`!).
- **Explicit fidelity sampling & polar protection (`MAJOR` hole patched!):**
  - `balance_groups` (`train.py:1652-1662`) balances geography, NOT ERA5-vs-sonde fidelity! Specify an explicit **fidelity sampling ratio** (`p_sonde` vs `p_era5`), drop daily indices on sparse-station batches (preserving `0x6f`/`0x70`'s `28 → 3 pt` polar recall drop), and track `iss.50`'s `14` polar stations (`229` cases) on a dedicated layer-spread guard!
- **`GHCNh` Tobit calm-threshold table (`MAJOR` hole patched!):**
  - Build a per-station, per-era calm/reporting threshold table (`0.5 m/s` vs `1.5 m/s` vs `3 kt = 1.54 m/s`) + anemometer-height normalization (`z_meas → 10 m`), and **separately flag/exclude the 7 `mr.45` daytime-censored stations** (`KSM00047155`, `INM00042182`, `CIM00085586`, `USM00072233`, `USM00070361`, `SAM00040394`, `RSM00024688`)!

### Pillar 2 — Core Generator, `depth=2` Exact Budget & `M9`
- **Keep:** `diff.py` `cumsum` (`SQ-02`, `44b83759`) + `K = 4` independent seeds (`0pq`).
- **Exact `depth=2` byte budget (corrected `+5.3 MB`!):** Fixed outside graphs = `clim (17.99) + rest (5.62) + reorder_bank (0.87) = 24.48 MB`. Inside `three_graphs (42.16 MB)`, each `Block` = `657,408` params (`~0.657 MB` INT8; no `cfilm` in `gxs_lr4nf4k_s100`). Dropping 2 blocks/net (`24` blocks across `12` nets) saves **`~15.78 MB`** (NOT `21.1 MB`; `inp/embed/head/tail/slope`/biases = `~10.61 MB` fixed). **Actual `depth=2` total = `~50.9 MB`** (`~50.0 MB` without `reorder_bank`), still `24+ MB` under `75 MB`!
- **`M9` (`proactive_021`) CLOSED (`17105156`):** FiLM already supplies `1.6–2.1×` state-gated pre-`SiLU` noise; dropped from V4 budget! (`task_020` later confirmed lost directions come from loss blindness + `depart_bank`, not noise-dim count.)
- **Budget check (`~50.9 MB` @ `depth=2`, `~66.65 MB` @ `depth=4` — no `M9` needed!)** + zero-cost **`m_final=16`** (`SQC-10 A1`) + **`Owen-1998` RQMC `M=128/256`** (`proactive_030`).

### Pillar 3 — Rocketry-Aligned, Unbiased Strictly Proper Loss
- **Keep:** `afcrps(alpha=1.0)` + `0.1 * es/sqrt(D)` (with `F4` `+1e-12` at `model.py:531,533`!) + `step_weight` + `shear_tail_weight` (`F5`: align `rh_floor` at `train.py:1299` vs `1337-1339`!) + `derived_weight` + `layer_weight` + **`layer_cross_weight` (`0x71`, gated on seed 2!)**.
- **Keep `F1` cross-band wind coverage!** Replace biased `cross_corr_loss` (`s25_losses.py:114-123`) with **debiased `C-2` ($\widehat{\Sigma}_y = \mathrm{Cov}(r) - \frac{1}{m}\widehat{\Sigma}_s$)** or `cross_variogram_score(fair=True)` **specifically for `u/v 5–12 × 12–18 km`** (do NOT let `0x71`'s 3 `v-T`/`u-T` pairs drop cross-band wind!).
- **CRITICAL `F6` fix (Rocketry alignment!):** Scope `dz`-balancing **ONLY** to variogram pair weights (`1/(j-i)` `12.5×` skew!), **keeping `0–1 km` node CRPS dense (`20.5%`)** so rail tip-off (`0–30 m`) and main-chute drift (`0–main_agl`, `ROCKETRY_SENSITIVITY.md §1`) stay sharp!

### Pillar 4 — Physics-Consistent Surface & Boundary Layer (`SQ-08`, `F13`)
- **Matched surface head (`D-14`/`D-20`/`Crucible #8` aligned!):** Do NOT swap `gram_output.py:212-255` to **CB05** (killed in Crucible #8: log-tail rebounds to neutral log on `Ri_b > 0.15`!) — use **`BD_clip` (`ri <= 0.15`) or linear-asymptote `BH91` (`s → (z−10)/40`)**, paired with **`CGLS-LC100 v3.0.1 + ERA5 fsr` (`< 2 GB`, `D-14` approved globally!)**, `(z − d0)` blending, and `site_shift` wind/T height alignment. Judge ONLY on `D-20` `CC BY-NC` tall towers (`lindenberg 2019–20`, `karlsruhe 2019-08..2021`, `ESSD`, `ICOS` Cabauw — zero fitted tower constants in bundle!).
- **Diurnal cycle (`SEAM-4`):** Replace daily-mean `clim_2deg` blend (`0–300 m`) with `GHCNh`-anchored harmonic diurnal cycle (`mr.46`).

### Pillar 5 — Seamless `0–90+ km` Column, Parity & Memory (`0x5d`, `D-12`, `iss.38`, `0x60`)
- **Damped Schur-complement `0x5d` (`MAJOR` hole patched!):** `Σ₂₂ := A Σ₁₁ Aᵀ + D_ε` (`D_ε ≻ 0`, `Σ₁₁ ≻ 0`) guarantees `λ_min > 0` — **add spectral-radius damping (`ρ(A) <= 1 − ε`) or ridge shrinkage** and gate **`67–77 km` variance curves** so noisy `A` cannot blow up over 10 sequential steps (`1.05²⁰ ≈ 2.65×`)! Pair with `Var(d²x)/6` per-sensor noise estimation.
- **Hardened `D-12` RO anchor (`APPROVED` 2-step in `08609b66`, 4–8 GB slim `COSMIC-2` `<= 2021`!):** Restrict dry-T `atmPrf` anchoring to **`>= 15 km` in moist tropics** (or use `1D-Var` `wetPf2`), apply **altitude/latitude error covariance `R_RO(z, lat)`** above `~30 km` (ionospheric noise), and explicitly model the **`~200–300 km` horizontal limb integral footprint** (not a point vertical smoother!).
- **`iss.38` + parity + `0x60`:** `TIMED/SABER` + `Aura/MLS` (`<= 2018` fit + `2019–21` screen) + `ICON/MIGHTI` (`2020–21` winds); fix `subgrid.py:208` `rms_ref[band]` + keyed stream (`F10a`); run `PUZZLES.md`'s `< 5 min` CPU falsifier before re-opening `0x60` (`mr.48`).

---

## 4. Corrected `SHIP-2` / `SHIP-3` Budget (`< 75 MB`, `<= 250 ms` P95)

| Component | Bytes (`12` nets, `keep="none"`) | Latency Delta (P95, 4 thr) |
|---|---|---|
| Core `mr.13+mr.14` baseline (`mr15_latency_v1.json`) | `66.65 MB` (**`~50.9 MB`** if `depth=2` holds!) | `157.9 ms` |
| `M9` `pre_noise_k=8` (`proactive_021`, optional) | `+0.10 MB` INT8 (`+0.39 MB` FP32) | `< +0.1 ms` |
| `z0`/`d0` sector roughness + calm-threshold tables | `< 0.6 MB` | `< +0.1 ms` |
| `CB05`/`BH91` + `rms_ref` subgrid + damped Schur `0x5d` | `< 0.2 MB` | `< +0.5 ms` |
| `ROM SAF`/`SABER`/`GHCNh` (training-only!) | **`0.0 MB`** | **`0.0 ms`** |
| **Total V4 v2 Estimate** | **`~67.6 MB` (`~51.8 MB` w/ `depth=2`) < `75.0 MB`!** | **`~159 ms` < `250.0 ms`!** |

---

## 5. Staged Falsifiable Migration Ladder (`fit <= 2018`, `screen 2019–21`, NO `2024–26`!)
1. **Stage 0 (Pre-reqs):** `iss.45` grid-frame `T`, `iss.46` bad-lon drop, `F4` `+1e-12`, `F5` `step_weight` `rh_floor`, `F10a` `subgrid.py:208` `rms_ref`, `iss.48` `pc2` member-lapse shift, `mr.30` `op_mask`, **`train.py:1431-1432` & `927-933` refactor**.
2. **Stage 1A (Safe Core — `SQC-4 A2` + `A3`):** Paired conditional `(T, u, v)` residuals + L2-shrunk `mr.31` (`σ_site ~ 0.3 K`) + marginal-only upper anchor (no `ft_anchor_splice`) + `0x71` (if seed 2 passes) + `C-2` cross-band wind. *Explicit `iss.49/50` 3-seed layer-spread & polar guards!*
3. **Stage 1B (Upgrade to `H_ERA5` `SQC-4 A1`):** Enable `sigma(z, cos(lat))` + parametric sub-grid variance + explicit `p_sonde`/`p_era5` fidelity sampling ratio; promote ONLY if Stage 1B beats Stage 1A on sparse-ocean/tropics proxies and `2019–21` balloons.
4. **Stage 2 (Hourly Surface & Matched Physics BL):** `GHCNh CC0` (per-station calm thresholds, 7 `mr.45` stations flagged) + matched tower-retrained `CB05`/`BH91` `(z − d0)` + `WorldCover/ETH` sector `z0`/`d0`, judged on 200+ `ESSD` towers + `ICOS` Cabauw.
5. **Stage 3 (Architecture & Scoring):** `depth ∈ {2, 4, 6}` + `M9` (`proactive_021` outcome) + **variogram-ONLY** `F6` `dz`-weights.
6. **Stage 4 (Seamless `0–90+ km`):** Damped Schur `0x5d` (`ρ(A) <= 1 − ε`) + `ROM SAF`/`COSMIC-2` (`>= 15 km` tropics, `R_RO`, limb footprint) + `SABER`/`MLS`/`MIGHTI` + `0x60` falsifier → single hydrostatic pass.
