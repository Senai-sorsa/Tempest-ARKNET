# Seams, Root-Cause Clusters & Sacred Assumptions (v1 — Pass 1)

All repo references are `[VERIFIED_REPO]` from `docs/ideas/issues.jsonl`, `docs/plans/INNOVATION_PLAYBOOK.md`, `docs/results/LEDGER_REPORT.md` (1,044 pairs).
Active agent exclusions (do NOT work directly): `task_008`, `mr.33` fine-tune (`mr33_ft_s100_*`), `dr.40` execution (`dr40_ownT_s100_*`).

## 1. Cross-System 44-Issue Cluster Map (Zero-Overlap Structural View)

| Cluster | Issues | Shared Root Cause Hypothesis | Key Trade-off / Blind Spot | Horizon Focus |
|---|---|---|---|---|
| **C1. Irreducible Weather vs. Skill Ceiling** | `iss.01`, `iss.02`, `iss.03`, `iss.04`, `iss.05`, `iss.06` | `task_005` found no lasting place error for `iss.01-03`; body wind 1-12 km ties/beats station clim. Remaining gaps may be dominated by aleatoric synoptic variance + `iss.13` tail-threshold confound + single-lever variance trade-offs (`LEDGER_REPORT §4`). | **HUGE:** `tw spd>q90 5-12 km` opposes `minT_5_18` (`r=-0.46`), `tw T>q90 5-12` (`-0.38`), `crps T 12-18` (`-0.36`), `vario v` (`-0.36`), `vario u` (`-0.35`), `tw T<q10 12-18` (`-0.34`), `crps T 5-12` (`-0.29`). Need analytical diagnosis: shared global departure scale vs. spectral/smoothness trade-off vs. metric tension. | `ARC_6` (ceiling memo), `ARC_2` |
| **C2. Training-Target Contamination & Departure-Bank Seam** | `iss.12`, `iss.16`, `iss.28`, `iss.14`, `iss.09`, `iss.42` | Random-day balloon-minus-ERA5 departure added on top of real state creates unstable layers (`iss.12`, `iss.16`), constant fills above balloon top (`iss.28`), mixes station exposure bias (54% of offset variance accidentally!) with weather variance (`iss.42`), and sparse older soundings distort wind steps (`iss.14`). | Even `dr.40` (excluded active run) only removes random T/RH in fine-tune; wind departure, exposure vs. weather conflation, sparse-history observation operator, and `iss.09` (fine-tune hurting T 12-18 km) remain deep structural questions. | `ARC_1`, `ARC_3`, `ARC_5` |
| **C3. Vertical Coherence, Stability & Joint-State Coupling** | `iss.07`, `iss.19`, `iss.20`, `iss.17`, `iss.12`, `iss.16` | Level-wise CRPS + random departures wash out vertical/cross-variable invariants: T trop-strat see-saw (`iss.07`, `iss.19`), v-T / u-T Ekman/thermal-wind coupling (`iss.20`), SH wind-turning sign error (`iss.17`: members `-.08`, balloons `+.28`), superadiabatic excess (`iss.12`, `iss.16`). | Notice `iss.07/19` and `iss.17/20` are *coordinate/symmetry + joint-scoring* failures: a model without hemisphere-equivariant Coriolis physics or cross-variable directional proper scoring relies on finite samples to memorize symmetries. | `ARC_2`, `ARC_1`, `ARC_5` |
| **C4. Multi-Piece 0-80 km Column Stitching Seams** | `iss.08`, `iss.15`, `iss.18`, `iss.22`, `iss.30`, `iss.37`, `iss.38`, `iss.43`, `iss.39` | Independent vertical/spatial blocks: anchor splice 11-15.5 km variance loss (`iss.08`), 18 km top error carried into 19-34 km (`iss.15`), over-jagged 24-34 km noise matrix (`iss.18`), separate T/p/rho integration/blending (`iss.30`), month-end step jumps (`iss.37`), missing >85 km spread & fixed solar inputs (`iss.38`), rare QBO/SSW cold tails (`iss.43`), regional box edge step (`iss.39`). | Repo graveyard proved naive monolithic 0-80 km (`one-net-0-80`) fails because low->high explained variance is ≤3.1%. What is the *right* factorization: conditional weak-coupling + single exact hydrostatic manifold + continuous seasonal phase + state-dependent strat noise? | `ARC_1`, `ARC_4` |
| **C5. Lowest 100 ft (0-30 m), Diurnal Cycle & Exposure** | `iss.21`, `iss.29`, `iss.41`, `iss.42` | Model starts at 10 m, linear to 50 m (`iss.21`); `.7/.8` daily-mean clim blend erases diurnal cycle (`iss.29`: keeps `.02-.08` vs raw `.43/.25`); balloons are ~95% 00/12 UTC so diurnal cycle is unidentifiable from balloons alone; mast exposure vs. true state (`iss.42`); pad height shifts T/RH not wind (`iss.41`). | Connects directly to Goal 3 ("incredibly accurate 0-100 ft"). Crucial identifiability constraint: `cses0-equivariant-splitting` died specifically because 00/12 UTC balloons leave other hours unobserved. Need physical BL laws + external diurnal/tower data recon! | `ARC_3`, `ARC_5`, `ARC_6` |
| **C6. Subgrid, Determinism, Launch-Day & Parity** | `iss.44`, `iss.31`, `iss.36`, `iss.32`, `iss.23`, `iss.24`, `iss.25`, `iss.26`, `iss.27`, `iss.35` | Batch-wide subgrid scaling breaks `M=1 == M=100[0]` (`iss.44`); unkeyed RNG correlates members across days (`iss.31`); 3 competing launch-day owners (`iss.36`); 11 mutually interacting repairs (`iss.32`); `clim_2deg` 1991-2023 overlap (`iss.24`), `strat_v1` 2022 overlap (`iss.27`), INT8 size (`iss.23`), silent `n_prof=0` (`iss.25`), station-leak in analog banks (`iss.26`). | Many of these are *architectural hygiene / constraint-by-construction* problems. Especially interesting conceptually: deterministic keyed stochastic processes across space, time, altitude, and member index (prefix-stable, zero batch coupling, stationary). | `ARC_4`, `ARC_1` |
| **C7. Epistemic / Verification & Flight-Risk Blind Spots** | `iss.10`, `iss.13`, `iss.33`, `iss.34`, `iss.40` | All fine-tune seeds share 1 base net (`iss.10` -> hidden correlation across "3 seeds"!); truth-derived tail thresholds favour narrow ensembles (`iss.13`); 33% false FAILs on pure seed swaps (`iss.33`); repeated looks at 2022-23 (`iss.34`); zero truth set for gusts, vertical wind, rain, lightning (`iss.40`). | **Massive overlooked risk:** `iss.10` means even a "3-seed" judge isn't measuring base-training variance! Plus `iss.40` leaves Goal 2 flight hazards unverified. | `ARC_6`, `ARC_2` |

## 2. Two-Stage Seams Inventory (from Playbook §1.3 + `issues.jsonl`)
1. `SEAM-1`: **Departure bank -> Fine-tune** (`iss.12`, `iss.16`, `iss.28`, `iss.42`, `iss.09`, `iss.14`).
2. `SEAM-2`: **11-15.5 km anchor splice** (`iss.08`, `iss.07`, `iss.19`, `iss.22`).
3. `SEAM-3`: **18 km top -> 19-34 km `strat_ext` -> 34-80+ km MSIS/F1a** (`iss.15`, `iss.18`, `iss.22`, `iss.30`, `iss.37`, `iss.38`).
4. `SEAM-4`: **Daily-mean climatology blend** (`iss.29`, `iss.24`, Goal 3).
5. `SEAM-5`: **Separate T, p, density blending/integration** (`iss.30`, `iss.22`).
6. `SEAM-6`: **Batch-coupled subgrid scaling & member reordering** (`iss.44`, `iss.31`, `iss.32`, `iss.26`).
7. `SEAM-7`: **Three competing launch-day updates** (`iss.36`: linear update vs. per-pattern carry vs. conditioned generator).
8. `SEAM-8`: **Shared single base net -> multi-seed fine-tunes** (`iss.10`, `iss.33`).
9. `SEAM-9`: **00/12 UTC balloon truth -> continuous 24 h 0-30 m profile** (`iss.21`, `iss.29`, `iss.40`).
10. `SEAM-10`: **Discrete monthly table lookups -> continuous calendar time** (`iss.37`).
11. `SEAM-11`: **Regional box boundary -> global field** (`iss.39`).

## 3. Initial Sacred Assumptions Queue (to audit directly in code in Pass 2-3)
- `ASM-1`: Fixed height levels in `(u, v, T, RH)` coordinates (vs. entropy/stability, tropopause-relative, or spectral/wavelet coordinates).
- `ASM-2`: Random additive departure on top of ERA5 represents conditional observation/subgrid uncertainty (ignores state-dependence, vertical joint stability, exposure bias, and sparse-report measurement error).
- `ASM-3`: Body wind 1-12 km lacks headroom because static inputs are exhausted (check conditional information theory vs. flow-regime/temporal/synoptic context).
- `ASM-4`: `m = 4-8` fair/biased loss samples in high-D (`D ~ 200+`) produce unbiased, low-variance gradients for joint cross-variable & tail terms.
- `ASM-5`: Uniform 10 m-constant / 10-50 m-linear surface extrapolation is acceptable near ground (fails MOST/stability/calm/low-level jet physics).
- `ASM-6`: Station-offset spread is noise to be absorbed into weather spread rather than separated into exposure geometry vs. atmospheric state.
- `ASM-7`: Independent Gaussian/normal random draws across time/space/altitude are benign once marginally calibrated (violates path-integrated flight-sim dispersion & joint extremes).
- `ASM-8`: *Check in code next:* 108 unused `train.py` levers (`LEDGER_REPORT §6`), exact `s25_losses.py` weighting & normalization, and `export_onnx.py` constraints!

## 4. Open Empirical Anomalies to Explain Conceptually
- **Anomaly A1 (`LEDGER_REPORT §4`):** Why does `tw spd>q90 5-12 km` negatively correlate with 7+ other cells (`minT_5_18` `-0.46`, `tw T>q90 5-12` `-0.38`, `crps T 12-18` `-0.36`, `vario v` `-0.36`, `vario u` `-0.35`, `tw T<q10 12-18` `-0.34`, `crps T 5-12` `-0.29`)? Also `tw spd>q90 0-1 km` vs `tw spd>q90 12-18 km` (`-0.33`) and vs `vario u` (`-0.37`). Candidate hypotheses to test conceptually: (i) shared departure/smoothness lever spreads variance across bands, (ii) `iss.13` truth-threshold bias penalized wide ensembles specifically on `tw spd>q90`, (iii) generator capacity / `ft_anchor_fade` shifts vertical emphasis between mid-tropospheric jet extremes and upper T / variogram.
- **Anomaly A2 (`LEDGER_REPORT §8`):** `open` ideas that already show ledger pairs (`matheron-splice-obs-t`, `splice-gain-uv`, `layer-mean-loss`, `depart-clean-t`, `stable-target-500m`, `wind-temp-tie-loss`) — check `ideas.jsonl` before inventing duplicates!

## 5. Deep Read-Only Code Audit Findings (Pass 3 — `s25_losses.py`, `train.py`, `model.py`)

All items `[VERIFIED_REPO]` + `[DERIVED]` analytically (zero compute, zero code run).

### `F1` — `cross_corr_loss` Noisy-Mean Self-Contamination & Simpson's Paradox (`s25_losses.py:114-123`)
- `r = (y - mu[:, 0]).detach()` where `mu = s.mean(1)` (`m = 4`).
- `[DERIVED]`: $\mathrm{Cov}(r_i, r_j) = \mathrm{Cov}(y_i - \mu^*_i, y_j - \mu^*_j) + \frac{1}{m}\mathrm{Cov}(s_i, s_j)$. So at `m = 4`, the detached target correlation is pulled **20% toward the model's own current correlation** (when spread ≈ skill: $\rho_{\text{target}} = (\rho_y + \frac{1}{m}\rho_s)/(1 + \frac{1}{m})$)! If the model starts with wrong sign (e.g., SH turning `iss.17`), it attenuates gradients by ~20% and resists flipping sign.
- Also pools across all latitudes/seasons inside one batch (Simpson's paradox vs. conditional correlation). Same exact flaw propagates into `cross_tie_loss` (`s25_losses.py:100-103`)!
- **Potential fix concept (`HORIZON_A`, `CONCEPTUAL`):** Leave-one-out / cross-fit / split-member residual OR unbiased fair covariance estimation (`cov(y - mu_a, y - mu_b)` across disjoint member halves, or **strictly proper** rank/area/energy score instead of moment-matching!). Wait — check `task_008` / `mr.33` exclusions before touching `layer-cross-score`!

### `F2` — Difference-Space `cumsum` Error Amplification & Surface-to-Aloft Coupling (`model.py:210-335`, `train.py:1132-1139, 1299`)
- `[VERIFIED_REPO]`: `Generator` predicts flat 179-D vector of **height differences** $d_k = x_k - x_{k-1}$ normalized by `ts`; `phys_std` applies lower-triangular `cumsum` and divides by `ps`.
- `[DERIVED]`: Every error/noise in $d_0$ (10 m surface!) propagates across ALL 44 heights up to 18 km in `afcrps(s, y)` and `energy_score(s, y)`. The surface offset (`iss.42`) must be actively cancelled by exact negative compensating error in $d_1$ (50 m)! Same vulnerability confirmed historically in `terrain_head` comment (`model.py:294-296`).
- Total upper-level variance $\mathrm{Var}(x_{43}) = \sum_{j,k} \mathrm{Cov}(d_j, d_k)$ depends on all $44^2$ difference cross-covariances — an unstructured MLP output must maintain delicate long-range anti-correlations to avoid `iss.07`/`iss.19` and `iss.12`.
- **Coordinate Inversion Seed (`HORIZON_B` + `HORIZON_A` probe):** Orthogonal multi-scale / Haar / wavelet / DCT / **coarse-level + local-detail** parameterization (or physical `(level_mean, stability_increment)` coordinates) eliminates $O(H)$ error propagation from 10 m to 18 km! (Check `dct-vertical-operator` in `ideas.jsonl` and `wavelet-mf-lnp` graveyard clash before designing.)

### `F3` — 32-D Global Noise Bottleneck Through 3 Stages of `LayerNorm` (`model.py:165-173, 211-225, 290-335`)
- `[VERIFIED_REPO]`: Default `mlp` uses a single `noise_dim=32` vector `eps`, passed through `LayerNorm`-terminated `self.embed`, modulating `LayerNorm`ed residual blocks, then `head[0] = LayerNorm(512)` -> 179 outputs.
- `[DERIVED]`: Only 32 global latent degrees of freedom must generate ~176 profile values including **spatially localized thin turbulent/shear layers at arbitrary heights** (which are inherently high-rank across a 44-level column!). `t3_lowrank8` failed because it added 8 *global smooth* cosine modes (lowering spread), not *high-rank localized* stochasticity.
- **Architectural Inversion Seed:** High-rank, vertically localized, keyed stochastic injection (e.g., per-level / banded AR(1) or Matérn/wavelet noise basis entering post-LayerNorm with zero-init scale and variance-neutral conditioning) — check against `smooth-matern-noise`, `noise-before-nonlinearity`, `iss.31`, and `iss.44`!

### `F4` — `energy_score` Missing Epsilon Smoothness (`model.py:527-533`) vs. `s25_losses._norm` (`s25_losses.py:21-22`)
- `[VERIFIED_REPO]`: `model.energy_score` uses plain `.norm(dim=-1)` (no `+ 1e-12`), while `s25_losses._norm` explicitly notes plain norm causes NaN gradients on equal samples. With `rh_censor=True` (saturating at RH 100%) or `fill_mask=True`, equal-member collisions can trigger `0/0` gradients in `energy_score`. (Tiny bug-level finding; easy note for `Main`.)

### `F5` — `rh_censor` + `step_weight` Objective Mismatch (`train.py:1291-1300`)
- `[VERIFIED_REPO]`: `rh_floor` censors `s, y` (profile levels) at `dpd >= 0` (RH <= 100%), while `step_weight` scores **uncensored** `samples[..., :n_prof]` vs `t[..., :n_prof]`!
- `[DERIVED]`: Whenever a sounding/ERA5 row approaches saturation, level CRPS censors `dpd < 0` to `0`, while `step_weight` keeps pulling height differences toward uncensored (possibly negative) `dpd` values! (Only matters when `rh_target == "dpd"` AND `rh_censor=True` AND `step_weight > 0`.)

### `F6` — Non-Uniform Node-Density Weighting in `afcrps`, `energy_score`, `variogram_score`, `step_weight` (`train.py:1294-1301`, `s25_losses.py:45-49`)
- `[VERIFIED_REPO]`: `afcrps`, `energy_score`, `variogram_score` (default `1/(j-i)` index separation), and `step_weight` all treat grid indices equally rather than weighting by physical `dz` or flight sensitivity kernel `K(z)`. Dense near-ground spacing biases global loss gradients heavily toward the lowest km relative to 5–18 km (relevant to `Anomaly A1` and `iss.03-05` — verify exact `HEIGHTS` spacing in Pass 4!).

### `F7` — `afcrps` Small-`m` Bias Shift & `antithetic=True` Unmasked Aux Terms (`model.py:536-547`, `s25_losses.py:55-56, 84-85, 136-143`, `train.py:415-419`)
- `[VERIFIED_REPO]`: `afcrps` uses `eps = (1 - alpha)/m`, so switching `m` (e.g., `m=4` -> `m_final=8`) shifts the effective spread factor (`0.9875` -> `0.99375`).
- `variogram_score(fair=True)`, `cross_variogram_score(fair=True)`, `ssr_loss`, `mean_mse`, `mean_slope_penalty`, and `energy_distance` do NOT consult `_PAIR["mask"]` when `antithetic=True`. (Note `variogram_score(fair=True)` *is* unbiased for i.i.d. members because PyTorch `var(1)` defaults to `unbiased=True` — good check!)

### `F8` — `linear_features` Extrapolation & Lack of Hemisphere-Antisymmetry Inductive Bias (`model.py:218, 338-341`)
- `[VERIFIED_REPO]`: `Generator` has no Coriolis-signed equivariance (`v -> -v`, `lat -> -lat` inversion for baroclinic/Ekman physics). Also `year` extrapolates linearly without bound (fine near 2022–26, note for V4).

### `F9` — `train.py:1303` Unchecked `obs_op` / `rh_censor` / `s25_terms` Interaction Notes
- Keep `op_mask` (`fill_flags` lines 780–795) on radar for Pass 4 check alongside `HEIGHTS` and `api.py` / `subgrid.py`. Note: `superadiabatic` (`train.py:1214-1220`) penalizes `lapse > 9.8 K/km` symmetrically on ALL members above `superadiabatic_zmin` (2000 m default), which is clean when soft-weighted — remember graveyard Law A (never hard-clamp real low-Ri jets).

## 6. Serving-Seam, Grid & Subgrid Code Audit (Pass 4 — `to_heights.py`, `thermo.py`, `subgrid.py`, `gram_output.py`)

### `F6` (CONFIRMED exact numbers) — `HEIGHTS` Non-Uniform Grid Density (`to_heights.py:19-21`)
- `[VERIFIED_REPO]`: `44` heights = `0-1 km` (9 nodes: dz = 40, 50, 50, 50, 100, 200, 250, 250 m) | `(1, 5]` km (9 nodes) | `(5, 12]` km (14 nodes) | `(12, 18]` km (12 nodes, uniform 500 m from 2.5 to 18 km).
- `[DERIVED]`: Index-uniform `variogram_score` (`1/(j-i)`) and `step_weight` apply **12.5x** more weight per vertical metre at 10-50 m than at 10-10.5 km! Level-space `afcrps` puts **20.5%** of total loss weight into the bottom 5.5% of the column (0-1 km). Aligns directly with `LEDGER_REPORT §3` (0-1 km moves 14-17%, 5-12 km v moves 1%).

### `F10` — `subgrid.py` Physics & Parity Defects (`subgrid.py:6-8, 42-69, 121-160, 192-196`)
- **`subgrid.tprime` batch-coupling bug (`subgrid.py:195`):** `rms = np.sqrt(np.mean(x[:, sel] ** 2))` averages across ALL batch members `n` (missing `axis=1`), breaking `M=1 == M=100[0]` parity (same defect class as `iss.44`, inside `add_t`!).
- **Independent `u` / `v` subgrid draws (`subgrid.py:6, 67-69`):** Zero vertical polarization / hodograph turning (`iss.40`, `subgrid-wind-turning`). Real internal gravity-wave packets exhibit quadrature-coupled `(u', v')` rotating clockwise (NH) / counter-clockwise (SH) with height!
- **Sharp band splices & missing >18 km (`subgrid.py:8, 42-47`):** Independent FFT draws per band (`0-2, 2-10, 10-18 km`) stitched at hard boundaries, zero subgrid above 18 km (`iss.18`, `iss.38`).
- **Lognormal mean-amplitude shrinkage (`subgrid.py:130, 160`):** `exp(s*xi - s^2)` keeps `E[m^2] = 1` (variance OK), but shifts `E[m] = exp(-s^2/2)` (`0.835` at `s=0.6`) and median `0.698` while inflating 99th-percentile spikes to `2.82x` — potentially creating spiky kurtosis outliers rather than smooth intermittent wave packets.
- **Collinearity in `FR4_COEF` (`subgrid.py:103, 129`):** `[log N2, log S, log(N2/S^2)]` are linearly dependent; effective weight is `0.058 log N2 + 0.177 log S` (shear dominates 3x over stability).
- **Default `subgrid.add()` RNG coupling (`subgrid.py:61-69`):** Only `member_detail` (`mr.49`) is per-member keyed; `add()` still draws batch-coupled arrays.

### `F11` — `to_heights.py` Surface & High-Altitude Target Construction (`to_heights.py:134-169`)
- `[VERIFIED_REPO]`: Winds `< 100 m` interpolated strictly in `ln(z)` between `10 m` and `100 m` (neutral log-law assumption baked into ERA5 training target — misses nocturnal stable wind turning/LLJ curvature!). `T` and `RH` interpolated linearly in `z` from `2 m` to lowest pressure level (~300 m with CDS fill, higher without) — blurs sharp radiation inversions (`iss.21`, `iss.16`).
- `fill_top` holds `T` isothermal above highest valid level over high terrain (`> 2.6 km`), noted as ~1 K/km too cold in lower stratosphere.

### `F12` — `thermo.py` High-Altitude `es_liquid` Saturation Guard (`thermo.py:26-29`)
- `[VERIFIED_REPO]`: `mixing_q` evaluates liquid-water `es_liquid(T)` at all heights and caps `e <= 0.99 * p` above ~45 km where `es > p`. If any caller supplies non-zero `RH` above 40-45 km (`iss.38`, `humidity-above-18`), this can inject unphysical huge `q` and corrupt `Tv` / `rho`! (Verify callers clamp `RH -> 0` or switch to fixed stratospheric `q ~ 4-6 ppmv`.)

### `F13` — `gram_output.py` Discrete Turner/Golder BL & Stable Saturation (`gram_output.py:85-110, 212-255`)
- `[VERIFIED_REPO]`: Discrete integer Pasquill-Turner classes (`TURNER_KT = [2,4,6,7,8,10,11,12]`, `elev = [0,15,35,60]`) + Golder lookup (class G extrapolated `F x 1.5`) introduce step discontinuities in `1/L`, `u*`, `BLH`, `sigma_w`.
- `_psi_m` stable branch caps at `-5.0 * min(zeta, 1.0)` — over-mixes strongly stable nocturnal boundary layers (`iss.16`, `iss.21`, `G3-d`). Hardcoded default `z0 = 0.1`.

### Correction & Prior-Art Lock (Pass 9 Crucible #1)
- **`F10a` line correction `[VERIFIED_REPO]`:** `tprime()`'s batch-RMS line is **`tempest_arknet/subgrid.py:208`** (NOT `:195`, which is inside `_hilbert()`), and `_check()`'s assert is `:274-275`. `api.py:600,771,790` explicitly flags `keyed-random-not-n-stable:subgrid`.
- **Mandatory new rule for future blueprints:** ALWAYS grep/read `data/kit/rebuild/`, `REBUILD_LOCAL_EXPERIMENTS.md`, and `MASTER_PLAN.md` (never rely on 1-line `ideas.jsonl` summaries!) — `s1.175` DID include rotary turning and failed `W1` ES `+0.26%` / `W2 +5.33%`; `fr5_rotary.py` (4 FAILs) & `fr10_tsub.py` (`0lx`/`0m9`, `c = 0 / 0.089 / 0.151`) already tested rotary/Hilbert; `gx21_raw_t` ends at `2019-10` (only 3 seasonal 2019 files, NO 2020-21 raw sondes).
- **`mr.15` baseline correction:** `157.9 ms` benchmark (`mr15_latency_v1.json`) ran with `subgrid=False, subgrid_t=False, realism="tables"`.


## 7. Height-Frame & `fade1500` Audit — Refining `task_030` (Pass 97–98, `[VERIFIED_REPO]`)

### `F14` — Exact Unshifted T vs. Already-Shifted `b5` Distinction (`task_030` correction)
- **NOT affected (`site_shift="reindex"` already active):** `tempest/output/global_atmosphere.py:454-460` and `scripts/global/rebuild_bench.py:426` apply `ss.apply(..., method="reindex")` even when `--raw` or `--pt` is passed. Therefore `b5` bench readers (`v3_tlink_read.py`, `v3_tmatrix_read.py`, `v3_trh_read.py`) read **shifted** profiles and do **NOT** suffer the `-5.4` to `-5.9 K/km` elevation bias claimed in `task_030`'s warning mentioning `v3_tlink_read.py`.
- **GENUINE unshifted direct `balloon_pairs.npz` comparisons (`0/11` call `site_shift`):**
  - **`scripts/global/v3_pick_target_screen.py:72,88`** (`depart-pick-own-stability` CPU screen!): compares `x = era + d_donor` (**grid AGL**) directly against `obs` (**station AGL**) via `abs(x - obs)` for `crps_T`, `inversion_10m_1km`, and `sd_T`! Steep stations (`|dz| > 150 m`) inject systematic elevation-frame bias directly into `crps_T` and `sd_T` (though paired arm-vs-arm differences partially cancel mean bias, variance/inversion/low-Ri thresholds still mix `dz_donor` with `dz_target`).
  - **`scripts/global/v3_logstab_screen.py:145`**: compares `era + d_donor` (**grid AGL**) vs `obs` (**station AGL**) for `sd`, `drift`, `links`, and `tie`. (Lapse `dT/dz` above 1 km is largely invariant.)
  - **`scripts/global/build_balloon_ft.py:100`**: already implements `--agl-frame` (`to_grid_agl`, lines 53–68), **default `False`**.
  - **`scripts/global/rebuild_bench.py:419`**: `--obs` conditioning explicitly ignores `dz = elev - grid_ground` (commented shortcut for rung-1).
  - Note: `v3_windtail_read.py` loads `balloon_pairs.npz` directly without `site_shift`, but scores **winds only** (and `task_030` confirmed wind re-reading hurts `u` at 1–3 km by `+0.20%`, `+1.40%` steep!).
- **Remaining `fade1500` callers (legacy regional pilot-box ONLY, internally consistent):**
  - `tempest/output/atmosphere.py:111` (runtime) and `tempest/scoring/sonde.py:229,240` (scorer) both call `tempest.generator.sample.to_site` (`fade1500`, leaving `-5.3` to `-5.8 K/km` above 3 km = `~1.7 K` at 5 km for `dz=300 m`). Not used by the global `bundle_v3` runtime.
