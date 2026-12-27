# `SQC-01` — Status Quo Challenger Wave #1: Is `afcrps(0.95) + 0.1 * energy_score / sqrt(179)` Optimal?

Pass 13 (`INFO_STATS` / `STOCHASTIC_GEOM`) | Date: 2026-12-25 | Zero compute, read-only repo checks.
Tags: `[VERIFIED_REPO]` | `[VERIFIED_LIT]` | `[DERIVED]` | `[CONCEPTUAL]`.

## 1. Steelman Case FOR the Status Quo
- **Current backbone (`train.py:1294`, `model.py:527-547`):**
  `loss = afcrps(s, y, alpha=0.95) + 0.1 * energy_score(s, y) / sqrt(179)` on `phys_std` (44 nodes × 4 vars + 3 sfc).
- **Strengths `[VERIFIED_REPO][VERIFIED_LIT]`:**
  1. Strictly proper in expectation (`Pacchiardi et al. 2024`, `JMLR` 25(45)), adversarial-free, zero runtime cost (0 MB, 0 ms).
  2. `alpha=0.95` avoids fair-CRPS degeneracy at small `m = 4` (`Ferro 2014`, AIFS-CRPS).
  3. Proven numerically stable across hundreds of runs (`mr.16`, `GX25b`). Note: `s1.76` (`es_weight = 0.2`) gave a `TIE`.

## 2. Attack — 5 Verified Failure Modes
1. **High-`D` correlation blindness (`D = 179`):** `[VERIFIED_LIT]` Energy Score loses discrimination over cross-variable and cross-height correlations in high dimensions (`Scheuerer & Hamill 2015`). Doubling `es_weight` (`s1.76`) therefore tied — amplifying a correlation-blind score cannot fix `iss.07`, `iss.19`, or `iss.20`.
2. **Non-uniform node-density skew (`F6`):** `[VERIFIED_REPO][DERIVED]` `HEIGHTS` (`to_heights.py:19-21`) packs 9/44 nodes in `0–1 km` (**20.5%** of `afcrps` weight in **5.5%** of column height!). Index-uniform `variogram_score` (`1/(j-i)`) and `step_weight` put **12.5×** more weight/m at 10–50 m than at 10–10.5 km — misaligned with Max-Q (`5–16 km`) and apogee (`ROCKETRY_SENSITIVITY.md`).
3. **Why uniform "Sliced CRPS / Sliced Wasserstein" is NOT a breakthrough (`[DERIVED]`):** By the Cramér-Wold / Radon projection identity, $\mathbb{E}_{\theta \sim S^{D-1}}[\mathrm{CRPS}(\theta^\top X, \theta^\top y)] = c_D\,\mathrm{ES}(X, y)$. Therefore **uniform random slicing collapses in expectation to the exact same isotropic Energy Score** — just with extra Monte-Carlo projection noise! *(Direct warning for `mr.41`'s `rescaled-kernel-scores`.)*
4. **Latent numerical / consistency bugs (`F4`, `F5`, `F7`):** `[VERIFIED_REPO]` `model.energy_score` omits `+ 1e-12` inside `.norm()` (NaN-grad risk under `rh_censor`/`fill_mask`); `rh_censor` clips levels while `step_weight` scores uncensored differences; `eps = (1-alpha)/m` shifts bias when switching `m=4 → m_final=8`.
5. **No flight-functional sensitivity:** Pointwise node CRPS cannot see altitude-integrated descent-drift covariance $\iint K_1 K_2 \mathrm{Cov}(\mathbf{w}_1, \mathbf{w}_2)\,dz_1 dz_2$ or Rice's joint $(x, \partial x/\partial z)$ Max-Q upcrossing law (`ROCKETRY_SENSITIVITY.md`).

## 3. Three Genuinely Different Alternatives (All Zero Runtime Cost!)

| Alternative | Mechanism | Strictly Proper? | Clears `D=179` Blindness? | Key Risk / Prior-Art Overlap |
|---|---|---|---|---|
| **A1. Physics-Basis `afcrps` (`struct-proj-afcrps`)** | Deterministic **non-uniform** projection matrix $\mathbf{P} \in \mathbb{R}^{K \times D}$ scoring `afcrps` on: (i) `dz`-balanced / flight-kernel descent-drift integrals, (ii) Max-Q `5–16 km` shear bands, (iii) orthogonal `45°` rotated pairs $(a \pm b)/\sqrt{2}$ (variance $1 \pm \rho$) for key cross-height/cross-var pairs (hemisphere-signed, **per-case conditional**, zero `F1` 20% bias!). | Proper for each functional's marginal law (paired with base `afcrps`). | **YES** — directly targets the exact low-`D` failure modes. | Must NOT duplicate `dr.23` (`layer_weight`) or active `layer-cross-score` (`task_008`). Keep distinct: **flight-drift integrals (`bwind`) + `dz`-balanced weighting + `F4` ES eps** OR **rotated `u-v` / shear-density pairs**! |
| **A2. Multi-Scale Bounded Kernel Score on Whitened Low-`D` Functionals (Pacchiardi et al. 2024)** | Replace/pair isotropic 179-D ES with an **energy + multi-scale kernel score** (sum of RBF / Inverse Multiquadric kernels at scales $\{\tau/2, \tau, 2\tau\}$) in a **standardized/whitened low-`D` space** ($K \approx 16\text{--}32$, avoiding `cand4`'s `2e-15` 179-D RBF gradient death!). | **YES** (characteristic kernels give strictly proper scores). | **YES** — bounded kernels downweight outlier variance and sharpen local/joint-mode matching. | Needs init-gradient norm proof in real `K` (must clear `cand4-dct-kernel-head` graveyard clash!) & `m=4` variance check. |
| **A3. Physical-Unit `dz`-Balanced `afcrps` + `patch_es` (`s1.102c` generalization)** | Replace index-uniform weighting in `afcrps` + `variogram_score` with smooth physical-height / band-balanced weights + `patch_es` (`len=5`, already narrowly passed in `s1.102c`). | **YES** (positive weights preserve strict propriety!). | Partial (local windows only; misses 1–5 vs 12–18 km dipole unless paired with A1/A2). | Re-allocating weight away from `0–1 km` could slightly regress `G3` low-level cells if pushed too far — must verify band balance! |

## 4. Cheapest Decisive Falsifier (2019–21, fit `<= 2018`)
- Compare **current `afcrps + 0.1 * ES / sqrt(179)`** vs **A2 (multi-scale IMQ/RBF kernel score in low-`D` standardized space)** vs **A3 (`dz`-balanced `afcrps` + `patch_es`)** on `mr.16` base (raw, no blend, `2019–21` only, 2-min CPU toy check for init grad & `m=4` spread stability FIRST before any GPU hour!).
- **Recommended next dossier for Pass 14–15 Crucible #2:** **Alternative A2 (`multiscale-kernel-whitened-es`)** — genuinely novel in this repo (`cand4` died on unscaled 179-D RBF; `mr.41` hasn't built it; **ZERO overlap** with `dr.23`/`layer-cross-score`/`task_009`!), grounded in `Pacchiardi et al. (2024)` JMLR, and directly tests whether replacing/pairing `ES` with a multi-scale characteristic kernel score in a compact physical subspace breaks `D=179` blindness! *(Bonus: explicitly flag the Cramér-Wold uniform-slicing trap for `mr.41` in `EXECUTIVE_BRIEF.md`!)*
