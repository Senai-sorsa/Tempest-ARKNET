# Analytical Ceilings & Identifiability Memos (v1 — Pass 7)

All analyses are strictly analytical / zero-compute (`[VERIFIED_REPO]`, `[VERIFIED_LIT]`, `[DERIVED]`).

## 1. Ceiling Memo C-1: `iss.01–06` (Body Wind 1–12 km & T 5–12 km)
- **Repo facts `[VERIFIED_REPO]`:**
  - `dr.36`: wind 1–12 km has `0–2%` variance left for static inputs (worth `<= 0.5–1%` CRPS).
  - `task_005` (`issues.jsonl`): `iss.01`, `iss.02`, `iss.03` show no lasting place error; leftover looks like day-to-day synoptic weather.
  - `iss.05` (`T 5–12 km`): post corrections gain `<= 0.16%` (CI crosses 0); mid-lat 30–60° beats station clim+trend by only `0.4%`.
  - `LEDGER_REPORT §3`: `crps v 5–12 km` moved in `1%` of one-lever pairs vs `crps v 0–1 km` in `17%`.
- **Structural decomposition `[DERIVED]`:**
  Total climate-mode CRPS floor = $\text{aleatoric synoptic weather} + \text{unmodeled temporal/driver state} + \text{ERA5-sonde representativeness} + \text{objective misallocation}$.
  1. **Unbeatable floor:** Without synoptic lead information (Mode F / `D-17` lagged flow), climatology-mode single-height marginals at `1–12 km` are near Bayes risk for static predictors.
  2. **Recoverable slice (NOT at ceiling!):** `F6` proved `0–1 km` holds `20.5%` of level weight (`12.5x` weight/m in `1/(j-i)` variograms). Any capacity/optimizer trade-off between `0–1 km` and `5–18 km` is artificial, AND **joint vertical/cross-variable structure** (`iss.07`, `iss.19`, `iss.20`, `iss.03` jet shear) is *not* at the marginal ceiling!
- **Strategic takeaway:** Stop spending heavy conceptual budget on static predictors for `iss.01/02/04/05` marginal CRPS. Aim breakthroughs at **joint structure, vertical coherence, physics/BL (0–30 m), subgrid polarization, and clean target/seam elimination**.

## 2. Exact Proof Memo C-2: `F1` — Eliminating `cross_corr_loss` 20% Self-Contamination
- **Current code (`s25_losses.py:114-123`) `[VERIFIED_REPO]`:**
  `mu = s.mean(1)`, `d = s - mu`, `r = (y - mu).detach()`.
- **Bias derivation `[DERIVED]`:**
  Let $\mu^* = \mathbb{E}[y|x]$ and assume i.i.d. members $s_a = \mu^* + \eta_a$ with covariance $\Sigma_s$, truth $y = \mu^* + \varepsilon$ with covariance $\Sigma_y$, and $\eta \perp \varepsilon$. Then:
  $$\mathrm{Cov}(r_i, r_j) = \Sigma_{y,ij} + \frac{1}{m}\Sigma_{s,ij} + \mathrm{Cov}(\bar{\mu}_s - \mu^*)_{ij}$$
  At `m = 4` (with $\Sigma_{s,ii} \approx \Sigma_{y,ii}$ and calibrated mean), the target correlation equals:
  $$\rho_{\text{target}} = \frac{\rho_y + \frac{1}{4}\rho_s}{1 + \frac{1}{4}} = 0.8\,\rho_y + 0.2\,\rho_s$$
  This attenuates gradient magnitude by ~20% and resists flipping a wrong sign (`iss.17`: `-.08` vs `+.28`).
- **Exact unbiased fix `[DERIVED]` (`seed-crossfit-corr`):**
  1. For `r_y`: compute the **fair residual cross-covariance** by subtracting the unbiased member sample covariance divided by `m`:
     $$\widehat{\Sigma}_{y,ij} = \mathrm{Cov}_{\text{batch}}(r_i, r_j) - \frac{1}{m}\widehat{\Sigma}_{s,ij}$$
     (clipped/regularized variance denominator $\max(\widehat{\Sigma}_{y,ii}, \epsilon)$ to prevent blowup when spread exceeds skill!).
  2. **Even cleaner:** replace pooled-batch Pearson matching with a **strictly proper pairwise score** (physical-unit `cross_variogram_score` with `fair=True`, per Scheuerer & Hamill 2015, or scale-normalized cross-energy/signature kernel) — eliminating *both* the `m=4` self-contamination AND Simpson's-paradox pooling across latitudes/seasons!

## 3. Anomaly `A1` Structural Hypotheses (`LEDGER_REPORT §4`)
- Observation `[VERIFIED_REPO]`: `tw spd>q90 5–12 km` correlates negatively with `minT_5_18` (`-0.46`), `tw T>q90 5–12` (`-0.38`), `crps T 12–18` (`-0.36`), `vario v` (`-0.36`), `vario u` (`-0.35`), `tw T<q10 12–18` (`-0.34`), `crps T 5–12` (`-0.29`).
- **Three competing hypotheses `[CONCEPTUAL]` (ranked):**
  1. *High-likelihood:* **Global variance / smoothness knob trade-off** — `depart_var_scale` / `step_weight` / `lr` / `ft_anchor_fade` simultaneously widen `T` (helping `minT`/`vario`/cold-T tails or hurting upper T) while shifting `5–12 km` jet-speed kurtosis/threshold exceedance (especially since `LEDGER_REPORT §14` shows `tw` cells live heavily in the small-sample seed noise band — cf. Gneiting & Ranjan 2011!).
  2. *Medium-likelihood:* **`iss.13` truth-derived threshold bias** — historic `LEDGER_REPORT` pairs predate `mr.01` frozen thresholds, so any lever widening spread shifted calibration penalty asymmetrically on `tw spd>q90`.
  3. *Low-medium likelihood:* **`F6` gradient-share shift** — `0–1 km` gets `20.5%` of level weight and `12.5x` pair weight/m; training changes optimizing near-ground / variogram sharpness pull capacity slightly off mid-tropospheric jet extremes.
- **Implication for new blueprints:** Always stratify `tw` predictions with pre-frozen `mr.01` thresholds and separate `5–12 km` jet speed from global spread knobs!
