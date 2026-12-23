# Gemini research handover review (2026-12-04)

Sources:
- `tempest2_master_research_handover.md`: Tempest 2 ideas P1–P10, A100 ideas S1–S6, 10 traps, a kill list and a firewall checklist.
- `or2ras_comprehensive_review.md`: **not about Tempest**. It reviews the separate or2ras repo (the RASAero II / OpenRocket converter: UI bugs and new-member UX). It is logged here only as not applicable.

Neither file is kept in the repo. Gemini's P/S numbers are renamed **H1–H10** and **HA1–HA6** so they do not clash with MASTER_PLAN §4.2 P-series or §4.4 S-series.

User direction (2026-12-04):
- Try most of the realistic ideas.
- Move everything about 18 → 80 km to **V3**.
- **V2** = the 0–18 km rebuild plus all other fixes, including Mode F forecasts.
- Beat Earth-GRAM in every way, **speed included**.
- UI and ease of use come after the model.

## 1. Code claims checked against the repo

| Claim | Check | Action |
|---|---|---|
| `balloon_cov.pairs()` calls `holdout.check` with times only | **true** (L68) | **Fixed:** lat/lon are now passed too. The current pairs file has 944 stations, 0 locked, years 1991–2021, so there was no leak in practice. `tests/test_depart_bank.py` passes (13). |
| `balloon_cov.fit()` defaults to `years=(1991, 2023)`, so it includes DEV 2022–23 | **true** (L155) | Not changed: g4 (cluster) depends on it. The local experiments use `bank()` (≤ 2021 by default), not `fit()`. Logged as a rule: never use `fit()` output on the local bench. |
| `bank()` fills gaps by interpolating in index space, not metres | **true** (L107–112) | H0b: opt-in metre interpolation; the gaps are small, so the effect should be small. |
| `build_balloon_ft.py` passes `oro_m` as both site and grid elevation | **true** (L122) | Feeds H1: the true station elevation is used there. |
| Mode F uses `RATIO_100M = 1.4` unconditionally | **true** (L30/58) | H6 |
| `modeF_global.inputs` chunk is 200k | **true** (L120) | Already row-chunked (T58). Only lower it if RAM fails. |

## 2. What we take, ranked (V2, laptop)

| New ID | Gemini | Idea | Cost | Why / how it fits our results |
|---|---|---|---|---|
| H0 | R0 | Firewall and scoring fixes:<br>• pairs lat/lon (done)<br>• metre interpolation in the bank (opt-in)<br>• two-sided twCRPS, MBD and rank histograms in the bench | CPU < 1 h | cheap; the extra scores support the calibration claims |
| H3a | P3a | **Predictability ceiling**: ridge / GBDT / kNN on the same inputs → u/v CRPS floor above 1 km | CPU 20 min | Tells us whether the flat wind cells (T37–T43b, T54) are at the ceiling. If so, stop chasing them. |
| H1 | P1 | **Observation-operator head** Hφ (~80k params) on a **frozen** T46c, trained on post-`to_site` balloon residuals with an obs mask (no fade), true Δz (tanh-saturated), cos SZA and stability | GPU 25 min | Replaces T59f/g. The T59 runs show that full fine-tuning breaks structure (fade seam, T bias, under-dispersion); a frozen trunk cannot. |
| H7 | P7 | **4-seed epistemic AOA gate**: between-seed spread of the per-seed means (M_probe 16–24 draws each; Trap 1) as an "unsure" flag | CPU 10 min | Same idea as our L6; 0 GPU |
| H3b | P3b | **Cumsum anchor** at 6 km, or a 10 m + 12 km bridge, never 12 km alone (Trap 4) | GPU 1.5 h | Targets v 12–18 km, the only cell 2024b wins (+1.2 %) |
| H2 | P2 | **Post-cumsum identity-tail spline** on u, v, T (not dpd), plus regime-conditioned tail conformal (OOF ≤ 2021) | GPU 1.5 h | 1–99 misses are ~2× nominal. Unlike T45 (`spd_tail_weight`), it does not trade tails for shear. |
| H4a | P4 | **Tropopause-relative joint qmap** in `tropo.py` (CPU) before any z-warp training | CPU | minT / jetmax sharpness |
| H6 | P6 | Mode F: a Monin-Obukhov 100 m wind in place of the fixed 1.4, plus a Student-t head (float64 lgamma CRPS) | GPU 1 h | Mode F cov90 is .85–.89. These are V2 forecast improvements. |
| H5 | P5 | RH saturation hurdle head; analytical σw / Sk_w in `thermals.py`. The MOST/Ekman BL basis comes later (clamps from Trap 7). | GPU 1.8 h | RH tails; thermals realism |
| H9 | P9 | **CorrMonte / CorrTraj**: altitude-dependent OU τ(z), Taylor-Kraichnan advection with causal wind, Student-t copula with an exact t-CDF (Trap 5) | CPU 1.5 h | GRAM parity item T51 / F1. Gate: lag-difference CRPS vs GRAM 2024b CorrMonte. |
| H10 | P10 | Interleaved co-PSD spectral **scorer** first. The 0–18 km GW/GSM field follows only if the scorer shows a gap. | CPU 30 min | OPEN-06 vs Dryden k⁻² |

**Speed (new parity goal).** Time Earth-GRAM 2024b (installed locally) against `tempest_weather` for 1,000 members at one site, and for a 10-node path. Gate: under 5 s per 1,000 members on CPU, and faster than GRAM per profile. Gemini estimates 1.37 s for the full stack; this has to be measured.

**DEV firewall (adopted as a rule).** DEV 2022–23 has been queried for every arm (T1–T59), which makes it an adaptive tuning set. From now on, new H-arms are screened on ≤ 2021 cross-validation where a ≤ 2021 bench exists. The 2022–23 DEV run is kept for bundled confirmation. Building the ≤ 2021 CV bench is B5.

## 3. Moved to V3 (18–80 km) or the cluster

- **V3:**
  - H8 (18–80 km stack: MERRA-2 / MLS / SABER / NDACC, NRLMSIS factorised, RH fade 16–19 km and T ≥ 100 K clamp from Trap 8);
  - HA1 (0–80 km continuous-height INR; the 0–18 km laptop proxy is allowed later);
  - the strat_ext part of H10;
  - meso tides;
  - SSW / MIL density spread;
  - the limb averaging-kernel operator;
  - the 80 km hydrostatic seam check.
- **Cluster (after the laptop proxies pass):**
  - HA4: an A100 teacher distilled into a one-step NumPy student. The laptop proxy (distil the 4-seed T46c into one student) is a V2 *speed* item.
  - HA5: m = 16–32 joint twKS. Laptop proxy: batch 512, m = 16.
  - HA2: SPDE CorrTraj.
  - HA3: multi-sensor (HRRR / GRUAN / ASOS). This needs data, so it goes in DATA_TO_GET.
  - HA6: hourly latent transition.

## 4. Traps worth keeping

1. A shared noise draw across seeds is not epistemic spread. Average 16+ draws per seed first.
2. `to_site` already shifts for Δz, so Hφ must be trained on post-`to_site` residuals.
3. The model outputs vertical differences, so tails and warps must be applied after the cumsum and mirrored in `tempest_weather`.
4. A single high cumsum anchor pushes error down into the boundary layer.
5. A Student-t latent passed through `norm_cdf` corrupts the marginals.
6. Leakage paths: a centred F10.7A, T-0 advection wind, the `balloon_cov.fit` default, and adaptive DEV.
7. Do not stretch dpd. Floor u\* and the shear, clamp |f|, and compute the Student-t CRPS in float64.
8. At the 18 km seam, fade RH; NRLMSIS needs factorising (V3).
9. `train.py` loads `init_ck` with `strict=True` (LoRA keys would crash it), and `noise_t_head = 4` is already set in the v3 config.
10. Peak VRAM rises with extra autograd heads. Train `members=2` or use gradient accumulation when VRAM is above 10 GB.

## 5. Kill list: where we agree and disagree

**Agree:**
- Unregularised full fine-tuning on sondes. T59a/c/e show this.
- The univariate `spd_tail_weight` (T45 / T45b).
- Station-ID embeddings.
- Re-enabling GEMINI.md #18 flags without a new mechanism.
- Chasing the >1 km daily wind marginals without first checking the ceiling (H3a).

**Partly disagree:** Gemini says the static departure bank is a dead end. Our numbers say otherwise: T6a / T29 / T31 cut the miss rates and the variogram without CRPS cost, and T59d without the bank lost the T calibration. Keep the bank. A conditional, flow-dependent bank (`depart_flow_scale`, or Hφ's representativeness noise) is the upgrade, not a replacement.
