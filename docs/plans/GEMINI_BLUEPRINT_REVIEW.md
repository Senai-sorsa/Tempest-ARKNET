# Gemini "Tempest 2 Ultimate Master Blueprint": review log (2026-12-01)

Source: `tempest2_ultimate_blueprint.md` (1,339 lines, Gemini, user-provided). Each recommendation is logged below with a status:

- **Fixed**: changed in the working tree; covered by `tests/test_blueprint_fixes.py`.
- **Confirmed**: the code does what Gemini says; not fixed yet.
- **Partly**: part of the claim holds.
- **Not a bug**: the claim does not hold; also logged for the gemini-research branch.
- **Unverified**: not checked yet.

Ideas are mapped onto MASTER_PLAN §4 (B / P / T / S) and are not adopted wholesale. MASTER_PLAN ordering still applies: model-side first, post-hoc shortcuts as backups.

All fixes keep the default behaviour, so built stores, modeF_v1 and published 1.001 numbers are unchanged. Opt-in switches are named in each row.

## A. Bugs (35) and test guards

| # | Claim (short) | Status | Action / note |
|---|---|---|---|
| 1 | Double ice→liquid RH conversion in global Mode F (`hres_month` q_to_rh → `profiles_from_levels` liquid_rh) | **Fixed (opt-in)** | `q_to_rh(..., mixed=True)` returns RH over the IFS water/ice mix, so the later `liquid_rh` gives liquid RH back. Enable it with `hres_month(h, pts, fix_rh=True)`. The default keeps the double conversion that modeF_v1 was trained on. **Turn it on at the next Mode F retrain.** The live Open-Meteo path (`global_forecast.py:92`) converts once: not double, but the RH convention of the source model is unknown, so this part is **Partly**. |
| 2 | `mixing_q` vapour pressure uncapped: es > p above ~45 km gives q < 0 | **Fixed** | Cap e ≤ 0.99p in both `tempest/profiles/thermo.py` and `tempest_weather/_core.py`. They stay identical (test_tool_parity passes). Below ~40 km nothing changes, since e ≪ p there. |
| 3 | `igra_to_heights.heights_gph` vapour pressure uncapped | **Fixed** | Same cap, 0.99p. Only affects layers where e approaches p; test_igra_to_heights passes. |
| 4 | `global_store.month` clips RH at 0–100 before `liquid_rh` (dries cold levels) | **Fixed (opt-in)** | `month(name, clip_rh=False)` keeps ice-supersaturated RH until `profiles_from_levels` converts and clips. Use it for Tempest 2 store builds (R1). |
| 5 | `standard_air_samples` breaks hydrostatics for ΔT≠0, clamps at 50 km | **Partly fixed** | True on both counts. The 50 km clamp is fixed: the standard tables now run to 86 km (values below 50 km identical). ΔT with standard p at the same geometric height is the usual simulator 'ISA + x K' convention, so density is off by ΔT/T (about 3.5 % at +10 K). Left as documented behaviour. |
| 6 | `baro_altitude_msl` uses the 20–32 km lapse rate above 32 km | **Fixed** | True. Added the ISA 1976 layers at 32, 47, 51 and 71 km up to 84.852 km. Their base pressures are chained from P20 and match the ISA tables within 2 m. Output for p ≥ P32 is unchanged. Test: `test_baro_altitude_isa_layers_above_32km`. |
| 7 | 150 K floor breaks polar-summer mesopause (70–80 km) | **Confirmed, latent** | 2026-12-01: floors at `flight/engine.py` (tail clip of T and t2m, `check_outputs`) and `flight/dryden.py:42` (N² divide guard). Harmless to 18 km (coldest tropopause ~185 K). The engine's three uses are now one constant `T_MIN_K = 150.0` (default unchanged); lower it to ~100 K in the 80 km build (T-07). `_core.gamma_moist` clips cp at 180 K (cp barely changes; same note). |
| 8 | `site_shift.reindex` hydrostatic mismatch under inversions | Confirmed, small | The sp shift uses the mean T `t2 - LAPSE·dz/2`, so it assumes the standard lapse even under an inversion. Example: dz = 500 m with a 10 K inversion gives an sp error of about 1.5 hPa. T, RH and wind are re-read from the model column and are unaffected. **Fixed (opt-in) 2026-12-01:** `site_shift.reindex(..., sp_t="column")` uses the mean of the grid-ground T and the column-read site T (`t2 + dt10/2`). In the test (10 K inversion, dz = 500 m) it is within 1 Pa of the two-point hypsometric value; the std path is about 1 hPa off. Default `"std"` is unchanged. Test: `test_site_shift_sp_column_mean_t`. Reachable through `apply(..., sp_t=...)`; not exposed in `GlobalAtmosphere.sample`, so judge it on balloons first. |
| 9 | `density_altitude_m` uses the troposphere-only formula | Not a bug in practice | True, and the docstring says so ('valid to 11 km'). It is only used for the pad's density altitude in the launch output, which is always far below 11 km. |
| 10 | `sonde.fill_invalid` fallback can copy truth from any sounding | **Confirmed (fallback only)** | The fallback (`audit #19`) draws from every row of `phys`, which can include scored rows. It only fires when no pool sounding is valid in that column (rare). Fix: restrict to pool ∪ training rows, after checking the callers at sonde.py:196/198. **Fixed (opt-in) 2026-12-01:** `fill_invalid(..., fallback=rows)`; `sonde --train-fallback` passes the station's training-year soundings (`tr`), so a held-out sounding is never copied. If those also lack the column, it takes the old path. Default unchanged. Test: `test_fill_invalid_fallback_never_copies_held_out_rows`. Turn it on at the next sonde rescore. |
| 11 | `clim.fit(last_year=2025)` default has no ≤2023 guard | **Confirmed (default)** | Whether it leaks depends on the callers; audit before changing the default. **Audited 2026-12-01: no leak.** `tempest/geo/clim.fit` has no production caller; only `tests/test_global_g0.py` calls it. Mode F, its eval and the global builds use `clim_global.fit(first=1991, last=2023)` and import only `basis` / `LOGCHI2` from `clim`. Default left alone. Closed. |
| 12 | modeF_global accepts clim tables fitted after 2020 | **Fixed (guard)** | True: `--clim` took any table (`clim_global fit` defaults to ≤ 2023, which holds the 2021 validation and 2022 test years). No published Mode F run used `--clim`, so no result changes. `train()` and `score()` now refuse a table without `last ≤ 2020` (`_clim_years_ok`); test `test_modeF_refuses_clim_fitted_on_later_years`. |
| 13 | `indices.analog` standardises with years ≥ `before` | **Fixed (opt-in)** | True: the sd uses the whole table. Size: sd(full)/sd(< before) is 0.82–1.12 for before = 2000 (WWV worst), within 2 % from 2020. Only the distance weights change, and only the `index_bakeoff` backtest has early cutoffs. New `causal_sd=True`; default unchanged. Test `test_indices_analog_causal_sd_ignores_later_years`. |
| 14 | Mode F B4 baseline scored in-sample on 2021–22 | **Confirmed, conservative** | True: bundle_v3 trained on ≤ 2023 (validation 2021–23), so on 2022 the B4 climate generator is in-sample. That helps the baseline, not Mode F, so "F never significantly worse than B4" (0 / 176 cells) is if anything understated. Say so in the paper; no rerun needed. |
| 15 | `spatial.igra_shear99` omits `times=` in `holdout.check` | **Fixed (guard)** | True, latent: the default years 2024–25 end before the 2026-07 cutoff, so nothing leaked. The selected sounding times now go through `holdout.check(times=...)`. |
| 16 | Ensemble PIT k/m, not (k+U)/(m+1) | **Fixed (opt-in)** | `pit_values(..., fair=True)`. The default k/m puts 1/(m+1) mass on 0 and on 1, which over-fills the end bins of `pit_tv` and slightly biases coverage. **Use fair=True for every Tempest 2 vs 1.001 vs GRAM table, on both sides.** |
| 17 | Small-m variogram score biased toward narrow spread | **Fixed (opt-in)** | Var(ds) = var/m adds to the expected loss and rewards small spread. Training flag `vario_fair = true` subtracts it; the test shows that true spread wins. The size Gemini quotes (~5–7 %) is unverified. → new T1 arm. |
| 18 | `twcrps_ensemble` broadcasting wrong for array thresholds | **Fixed** | `(D,)` thresholds broadcast correctly; `(N, D)` gets the member axis. All current callers pass scalars, so no result changes. |
| 19 | `mc.energy` IndexError when M < m=50 | **Fixed** | `m = min(m, M)`. |
| 20 | Unfair `crps_ens` (1/M²) in modeF_global_eval / `--tail` / mc | Partly | The 1/M² sorted formula is the standard (non-fair) ensemble CRPS. It is only "wrong" when ensembles of different M are compared. Use fair CRPS for cross-M tables. |
| 21 | `balloon_cov` shear/N² biased on the non-uniform grid | **Not a bug in practice** | `gradient(u) / gradient(z)` on the 44-height grid is the secant (u[i+1] − u[i−1]) / (z[i+1] − z[i−1]): first-order instead of second-order near the grid-spacing jumps, not biased. These are regression covariates, computed the same way when fitting and when applying. |
| 22 | `spread._standardise` floor is batch-dependent (N=1 differs) | **Confirmed** | The floor `0.1·median(hw over the batch)` changes with batch content and only bites on near-zero-width columns (RH at 0/100). Proper fix: store the reference median hw in the bundle at fit time. Deferred, because it touches the spread bundle format. |
| 23 | modeF_global.train scales constant columns by 1e-6 | **Fixed** | Constant training columns now get scale 1. Training output is identical (they were 0 either way), and later non-constant inputs (M=51 spread) no longer blow up. Existing checkpoints keep their stored `xs`. |
| 24 | Global AOA uses `year` and raw `lon` (drift, seam) | Confirmed, negligible | Both are true. Median DI r is 0.18 in 2024, 0.20 in 2026 and 0.25 in 2030, and no rows move outside thr = 2.268. A ±360 seam move raises r from 0.18 to 0.43, but the grid samples both sides of 180°. The blend weight stays at its floor for r ≤ 1, so the served output does not change through 2030. Open (re-fit with sin/cos lon and no year at the next bundle). |
| 25 | Leap-year 31 Dec (doy 366) wraps to 1 Jan | Partly | In `score.py:474`, `day = round(angle·365.25)` can collide 31 Dec with 1 Jan of the same year in grouping keys. Low impact; fix with the real date where it is available. |
| 26 | Coordinate-hash collisions in `clim_blend._station` / `sigma._keys` | **Fixed** (clim_blend) | True: the ×1000 key had 15 collisions among the 7,483 store points (0 among 974 IGRA stations). The `clim_blend` key is now round(lat,3)·1e6 + round(lon%360,3), unique on 7,483 of 7,483. `sigma._keys` is left as it was because its keys are stored in fitted tables, and it has 0 collisions on the real stations. |
| 27 | `sonde.py` crashes with zero training soundings in a month | **Fixed** | True (`rng.integers(0, 0)`). An empty month is now skipped with a message. |
| 28 | `residual_corr` diagonal 1e-6 instead of 1 | **Fixed** | True for constant columns (NaN, then 0). The NaN diagonal is set to 1 and all other entries are bit-identical. Test: `test_residual_corr_constant_column_keeps_unit_diagonal`. |
| 29 | `energy_score` `.norm()` NaN gradient on equal members | **Not a bug in practice** | NaN needs two members exactly equal, which has probability 0 with continuous noise. A safe eps would change the training loss, so left as is. |
| 30 | Edge-case crashes (di_error_fit, pit_recal.fit, split year ≤1970, drivers) | Partly | The pit_recal NaN bug is already known (MASTER_PLAN). Rest unverified. |
| 31 | `train.py` sets `n_prof = 0` on any non-44-level grid | **Confirmed — Tempest 2 blocker** | `n_prof = N_PROF if len(target_names) == N_PROF + 3 else 0` silently turns off every profile term on an 80 km grid. Must fix with T2 / R1 (derive n_prof from the npz heights). Guard: T-07. **Guard added 2026-12-01:** profile-style target names (`<var>_d<h>`) on a grid other than `HEIGHTS` now raise `ValueError` instead of silently setting `n_prof = 0`. Current builds and the synthetic test fixtures are unchanged. Test: `test_train_refuses_profile_targets_on_other_grid`. The real fix (n_prof and n_h from the npz) stays with T2. |
| 32 | `flight/engine.py` tapers C21 but not C11 (posterior not PSD) | **Fixed (opt-in)** | Confirmed 2026-12-01: with `localize_m=500` the posterior had eigenvalues down to −8.3 (−12.1 total of a 163 trace), silently clipped to 0. New `localize_psd=True` tapers the whole correlation (Schur product with Gaspari-Cohn, PSD) → min eigenvalue ≥ 0. Default keeps the G1 path. Test `test_psd_localisation_keeps_the_posterior_psd`. Not yet judged on balloons (`scripts/s6_condition_eval.py`). |
| 33 | `readers.py` expands 0–80 km to 8,001 10 m nodes (~2 GB / 1,000 members) | **Confirmed, latent** | 2026-12-01, tracemalloc on `tempest_weather_v2.readers.Atmosphere`: 18 km top = 53 kB tables + 393 kB lazy Python lists per reader (0.45 GB / 1,000 live readers); 80 km top = 225 kB + 1,779 kB (2.0 GB / 1,000). The lists (built on the first scalar lookup) are 89 %. Fix for the 80 km build: a 100 m grid above ~20 km, or scalar lookups on the float32 arrays. Guard T-09. |
| 34 | `_silu` float32 overflow for x < −88.7 | **Cosmetic** | Checked: `RuntimeWarning: overflow in exp`, value −0.0 (correct limit). |
| 35 | `coherence._scores` makes unit correlations on constant columns | **Not a bug in practice** | True that tied ranks fall back to index order, but the reorder is per column (per-column Cholesky) and a constant column maps back to its constant. Checked with `sequence()`: the constant column stays exact, and the neighbour's lag-1 correlation is 0.80 with or without it. |

**Test guards T-01..T-10.** These are adopted as the checklist for the R0 bug pass. T-07 (80-level training smoke) and T-09 (RAM) are the gates that matter for Tempest 2.

**Scorecard.** All 35 checked:
- 17 fixed (1, 2, 3, 4, 6, 12, 13, 15, 16, 17, 18, 19, 23, 26, 27, 28, 32), 8 of them opt-in and 2 guards; 5 partly fixed (the 50 km clamp).
- 9 confirmed but open (7, 8, 10, 11, 14, 22, 24, 31, 33). Update 2026-12-01: 8 and 10 fixed (opt-in: `sp_t="column"`, `--train-fallback`); 11 audited and closed (no caller); 31 now raises instead of failing silently, with the real fix still due in T2:
  - 7 and 33 are latent until the 80 km build;
  - 14 is conservative (favours the baseline);
  - 8 is small (about 1.5 hPa sp);
  - 24 has no effect on served output through 2030.
- 3 partly true (20, 25, 30).
- 4 not a bug in practice (9, 21, 29, 35) and 1 cosmetic (34). The live path of item 1 is also not a double conversion.

**Follow-up sweep (2026-12-01): the same mistakes elsewhere.** The codebase was grepped for each bug pattern found above.

| Pattern (from item) | Hits | Result |
|---|---|---|
| NaN correlation diagonal from a constant column (28) | `score.gaussian_samples` | **Fixed.** A constant column made every Gaussian-baseline draw NaN. Now `nan_to_num` with a unit diagonal; bit-identical otherwise. Test: `test_gaussian_baseline_constant_column_stays_finite`. `engine`, `gaussian_copula` and `index_forecast._psd_cov` already reset the diagonal. |
| Taper on the cross block only (32) | none besides the engine | — |
| `holdout.check` without `times=` (15) | `global_store` (grid points, no times), `spatial` line 229 (followed by the item-15 time check) | Fine. |
| Float coordinate keys (26) | `score.py` / `whead.py` day keys (year·1000 + day of year) | Fine: integers, day of year ≤ 366. |
| Empty pool `rng.integers(0, 0)` (27) | `api` sfc pool and analog pool, `launch` wind directions, bootstraps | All guarded by `len(...)` or non-empty by construction. |
| ISA layer used past its top (6) | `_core.cp(T)` clips T at 180 K | Latent: 130 K polar mesopause at 80 km. Fold into T13's composition-above-60 km step. |
| Stats fitted on later years (12, 13) | `balloon_cov.fit` and `egpd.fit` default to years ≤ 2023 | Fine for G4 (its test years are later). Never feed them to the 2022–23 bench; the T6a bank uses ≤ 2021. |

## B. Model-side ranked list → T-series

| Gemini | Idea | Maps to | Verdict |
|---|---|---|---|
| #1 | Multi-scale spectral / fair-variogram / Haar-wavelet / pooled afCRPS + derived extremes | T1 (+ new arm T1-fair) | Adopt. Run T1-fair after the T1 bench, then a wavelet/spectral term as T1c (also P5 in their F list). |
| #2 | m=8/16, crps_alpha annealing, heteroscedastic latent prior | T5 + new T10 | Adopt T5 as planned. The prior (48-D hierarchical, F-P4) is T10, after T3 shows whether structured noise helps at all. |
| #3 | PSR-diffusion auxiliary, 1-step inference | new T11 | Defer: large, needs a cluster. Keep 1-NFE so the NumPy runtime stays fast. |
| #4 | 1D FNO + ConvNeXt/U-Net head in log-p | backbone bake-off | Their own F.1.3 drops the FNO head. Run a bake-off only if T-series gains plateau. |
| #5 | Unified 0–80 km grid, log q, sponge-aware targets | T2 / S-stage / R1 | Adopt. log q above the tropopause is right, since RH is meaningless there. Needs items 2, 4 and 31 first (2 and 4 done). |
| #6 | Tropopause-aware coordinate + stochastic anchor | T8 | Same idea as our T8; merge with C-N6 (learned warping) as the generalisation. |
| #7 | Site elevation Δz, ln z0, MOST log-law residual | T4 (+T6) | Adopt; the MOST residual as an aux loss is new. → T4b. |
| #8 | Climate-distilled location encoder + ≥500 km block CV | T6 / gate | Adopt block CV as the spatial gate. The encoder only if T6 is not enough. |

## C. Novel ideas N1–N11

| N | Idea | Verdict |
|---|---|---|
| N1 | Differentiable hypsometric + Brunt–Väisälä layer in training | **Adopt with T7**: one physics-loss family (thermal wind + hypsometric + N² ≥ bound). |
| N2 | Joint reanalysis + sparse IGRA training | Already T6 in a lighter form; full joint training later. |
| N3 | PSR-diffusion teacher distilled via the MF1 energy distance | With T11; also a T9 (speed) route. |
| N4 | Signature-kernel / Lévy-area score | Research; P6 in F. Low priority. |
| N5 | 2-step consistency engression for bimodal regimes | Speculative; test only if SSW cases show bimodality the model misses. |
| N6 | Learned event-anchored vertical warping | Generalises T8; do after T8. |
| N7 | Continuous-altitude neural-field decoder | Good for trajectories; S-stage after the grid is fixed. |
| N8 | Saturated gravity-wave spectral tail head (45–80 km) | S-stage, with E SFV87 as the target spectrum check. |
| N9 | Cross-attention over nearby observations | Overlaps Mode F / launch-day DA; later. |
| N10 | Differentiable coverage regulariser | **Shortcut-adjacent** (it trains towards coverage, not the distribution). Backup only. |
| N11 | Latent spatiotemporal kernel coherence (4D trajectories) | With EG-02 / AF-03. |

## D. Earth-GRAM parity EG-01..EG-11

The targets are re-based on Earth-GRAM **2026** (2016 plus the documented upgrades); see the MASTER_PLAN Earth-GRAM section, updated next.

- EG-01 (0–80 km plus a thermosphere bridge): S-stage; the bridge via NRLMSIS 2.1 climatology.
- EG-02 (4D trajectory): adopt.
- EG-03 (species): optional.
- EG-04 (variable M, γ, μ and WGS-84 g):
  - adopt, since GRAM 2026 has variable γ;
  - the Somigliana g correction is cheap.
- EG-05 (rpscale and a mean mode): = P9. Make it a calibrated quantile knob, not a unitless scale.
- EG-06 (AuxProf sounding fairing, `Launch.observe(sounding)`):
  - real gap;
  - **high priority**, because GRAM's main operational use is exactly this.
- EG-07 (F10.7/Ap): needed above ~60 km only.
- EG-08 (RRA): compare against RRA 2019 sites.
- EG-09 (refractivity / Cn²): cheap derived outputs.
- EG-10 (patchy turbulence): flight-sim.
- EG-11 (NumPy global runtime plus sequence API): adopt.

## E. Physics pillars (0–80 km)

Adopted as the S-stage design:
- sponge-layer masking of ERA5 above ~1–10 hPa and MERRA-2 above 0.24 hPa;
- WGS84 gravity;
- causal drivers:
  - QBO EOFs fit on training years only, which matches our lock;
  - trailing 81-day F10.7;
- scale-separated OI instead of cosine blending.

Logged and evaluated later:
- Beljaars–Holtslag stable ψm;
- the Optis–Ekman LLJ;
- TOFD;
- SFV87 spectra;
- the GNSS-RO Abel operator.

GenGC localisation:
- adopt only with the PSD test (T-08 style);
- tie it to item 32.

The validation matrix 1A–4C is adopted as the S-gate checklist.

## F. Probabilistic stack

**Grid.** The F.1.1 grid is a superset of `HEIGHTS`:
- 0–8 km as now;
- 250 m from 8 to 18 km (= T2);
- 1 km from 19 to 45 km;
- 1–2 km from 46 to 80 km;
- heights stored in the npz.

Adopted, since it fixes item 31 by construction.

**Other choices adopted:**
- SH L=6 default (L=10 as an ablation).
- Backbones of at most 1.5M parameters.

**Ideas P1–P10 (their numbering, not our P-series):**
- P1 PSR-diffusion: T11.
- P2 stop-grad β-afCRPS: T1 family.
- P4 48-D prior: T10.
- P5 spectral / wavelet CRPS: T1c.
- P6 CSig-MMD: research.
- P8 DDSP head: research.
- P9 fair multi-lag VS: T1-fair is its first step.
- P10: speculative.

**Phases A/B/C and the 4-point NumPy promotion gate.** Adopted as the promotion rule: a trained gain counts only if it survives export to the NumPy runtime with parity, speed, size and calibration intact.

**F.1.5 / item-18 conflict.**
- v3 ships `noise_t` (a Student-t head, `nu = 4`, head 4) although GEMINI.md item 18 lists "Student-t noise" as rejected.
- The rejection was for the opt-in flag at the time. v3 adopted it after a later gain.
- Either update item 18 or record the exception.
- **User decision; flagged, not changed.**

## G. Aerospace frontier AF-01..07

| AF | Idea | Verdict |
|---|---|---|
| 01 | Latent subset simulation / CE-IS for worst-case max-Q | Strong: uses the generator's latent directly. After the T-series. |
| 02 | LCC / FAA Part 450 debris | Product feature; later. |
| 03 | Multi-corridor 4D ensembles | With EG-02. |
| 04 | Reentry / plasma / infrasound | Out of scope until 80 km+ works. |
| 05 | Countdown DA with wind aging | Extends EG-06; high value. |
| 06 | Vicroy microburst / Holland TC stress injectors | Shortcut-like (parametric); backup / stress test only. |
| 07 | DOLILU / Sobol attribution | Flight-sim side; cheap. |

## H. Frontier F1–F6

- **F1 EVT tails:**
  - twES / twVS, GPD tails and χ(u);
  - adopt as **scores**: they extend P6 and the GRAM tail comparison.
- **F2 e-detector drift monitor:** adopt for the runtime; cheap.
- **F3 NumPy MC engine:**
  - context caching and Philox: adopt (T9 / speed gate);
  - INT8: only if parity holds.
- **F4 adjoint EIG observation targeting:** later, with EG-06.
- **F5 directional roughness and sea breeze:** with T4b.
- **F6 property / metamorphic / mutation tests:**
  - adopt the property tests: hydrostatic monotonicity, q ≥ 0 at all p (item 2 type), unit invariance;
  - mutation testing is optional.

**Item-18 audit (16 rejected flags excluded by Gemini).** Agreed, except for the noise_t conflict above.

## Our additions (not in the blueprint)

1. **T1-fair:** a `vario_fair = true` arm of T1. It costs nothing extra and tests whether the narrow-spread bias in our variogram term matters.
2. **Fair PIT everywhere for comparisons:** re-score 1.001 with `fair=True` too, so Tempest 2 vs 1.001 vs GRAM uses one definition.
3. **Bundle-stored spread floor** (proper fix for item 22): store the median half-width from the calibration fit, so N=1 runtime calls match batch scoring.
4. **Mixed-phase-aware stores (items 1 + 4 together):**
   - build Tempest 2 stores with `clip_rh=False`;
   - retrain Mode F with `fix_rh=True` in the same rebuild, so the store and Mode F share one RH convention.
5. **q-space humidity above the tropopause:** use the target log q, and derive RH only for output. This avoids the RH 0/100 clipping that causes item 22's degenerate widths.
6. **One physics-loss family (T7 + N1):** thermal-wind shear, the hypsometric thickness and an N² floor in one module, each with its own weight. Ablate them together, so physics terms compete fairly with statistical ones.
7. **Property-test sweep at 0–80 km (F6) before S-stage training:** every thermo function on a 0–80 km US76 column. Assert finite, q ≥ 0, ρ > 0, and a sound speed in 250–360 m/s. This would have caught items 2/3/7 automatically.

## Next actions from this review

1. Run the R0 bug pass on the 19 unverified items, highest risk first: 31 (confirmed) → 32 → 7 → 33 → 12–15 (leakage) → the rest.
2. Add T1-fair, T1c, T4b, T10 and T11 to MASTER_PLAN §4.3. Fold item 31 and the F.1.1 grid into T2.
3. Wire `fix_rh` / `clip_rh=False` into the Tempest 2 store build and the next Mode F retrain. **Wired 2026-12-01, both off by default:**
   - `build_global --keep-ice-rh` (the store reads with `clip_rh=False`; the file records `keep_ice_rh`);
   - `modeF_global rows --fix-rh` (HRES `fix_rh=True` and ERA5 `clip_rh=False`; the rows file records `fix_rh`, and train/score print which RH convention they read).

   Pass both flags at the next rebuild.
4. Bring the item-18 noise_t conflict to the user.
5. ~~Write the false-positive log for the gemini-research branch~~ Done 2026-12-01: GEMINI.md items 30–34 on `gemini-research` (commit e20ece8, not pushed).

## Status 2026-12-04

Review log closed: no row is still Unverified.

**Still open, by design:**
- Items 7, 24 and 33 move to the 80 km / V3 build (guards T-07 and T-09).
- Item 22 waits for the next spread-bundle format change.
- Item 18 (`noise_t` conflict) is waiting on the user.

The opt-in fixes are wired as listed in each row; all defaults are unchanged.
