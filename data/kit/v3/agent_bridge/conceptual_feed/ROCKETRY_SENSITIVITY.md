# Rocketry Sensitivity Map (`ARC_6` / `AERO_FLIGHT` — Pass 11)

Links Tempest-ARKNET's atmospheric error modes (`iss.NN`) to actual launch-vehicle flight outcomes (`[VERIFIED_REPO]` `tempest_arknet/rocketry.py:1-250`; `[VERIFIED_LIT]` Barrowman weathercocking, FAA 14 CFR Part 450 dispersion, Rice's upcrossing formula; `[DERIVED]` analytical sensitivities).

## 1. Flight-Outcome Sensitivity Matrix

| Flight Outcome | Dominant Governing Functional | Key Altitude Window | Most Critical `iss.NN` | What Marginal CRPS Misses |
|---|---|---|---|---|
| **Rail Tip-Off & Weathercocking** | Vector wind $\mathbf{w}(z)$ at low airspeed ($\alpha \approx |\mathbf{w}_\perp|/V$), wind-shear turning | **0–30 m** (rail exit) → **0–1 km** (boost) | `iss.21`, `iss.29`, `iss.41`, `iss.42`, `iss.16`, `iss.17` | Diurnal phase (`iss.29`), calm/gust intermittency & censoring (`G3-d`), NH/SH turning sign (`iss.17`). |
| **Landing Dispersion (Chute Drift)** | $\mathbf{D} = \int_0^{z_{\text{ap}}} \mathbf{w}(z) \frac{\sqrt{\rho(z)/\rho(0)}}{v_*(z)}\,dz$ (`rocketry.py:175-179`) | **0–main_agl** (90%+ of drift time!) + drogue aloft | `iss.02`, `iss.04`, `iss.06`, `iss.19`, `iss.20`, `iss.42` | **Altitude-integrated covariance** $\iint K_1 K_2 \mathrm{Cov}(\mathbf{w}_1, \mathbf{w}_2)\,dz_1 dz_2$ — pointwise CRPS is blind to cross-height correlation! |
| **Max-Q Peak Bending Load** | Dynamic pressure $\bar{q} = \frac{1}{2}\rho V^2$ × shear gust $\Delta \mathbf{w}/\Delta z$; Rice upcrossing rate $\nu(u_0) = \int_0^\infty \dot{x}\,p(u_0, \dot{x})\,d\dot{x}$ | **5–16 km** (jet stream / Max-Q) | `iss.03`, `iss.12`, `iss.40`, `iss.18`, `iss.20` | **Joint $(x, \partial x/\partial z)$ density** and **$\rho \times \text{shear}$** tail dependence (high-`D` ES loses sensitivity!). |
| **Apogee & Burnout Altitude** | Column density integral $\int_0^{z_{\text{ap}}} \rho(z)\,dz$ + hydrostatic consistency | **0–18 km** (amateur) / **18–80 km** (sounding) | `iss.07`, `iss.19`, `iss.30`, `iss.22`, `iss.37`, `iss.43`, `iss.38` | Troposphere–stratosphere `T` see-saw (`iss.07`, `iss.19`) controls coherent column density bias & spread! |
| **Campaign Odds & Multi-Day Launch Windows** | Cross-day/site correlation across `M` launches | All altitudes | `iss.31`, `iss.32`, `iss.33`, `iss.44` | Unkeyed/batch-coupled draws distort rare-event exceedance probability (`M=1 != M=100[0]`). |

## 2. Exact Structural Gap vs. Current Loss (`F6` + `SQ-01` Connection)
- **Current loss (`train.py:1294`):** Equal node weighting over `HEIGHTS` (`20.5%` in `0–1 km`, `20.5%` in `1–5 km`, `31.8%` in `5–12 km`, `27.3%` in `12–18 km`) + isotropic high-`D` `energy_score / sqrt(179)` + index-uniform `1/(j-i)` variogram (`12.5x` weight/m near ground!).
- **What flight physics actually wants:**
  1. Proper scoring of **low-dimensional, physically meaningful integral & derivative functionals**:
     - Drift integral $K_{\text{drift}}(z) \cdot (u, v)$ (note `bwind_weight` in `train.py:1165` already exists as an opt-in approximation using `exp(-z/1.5 km)` and `exp(-z/6 km)`, unused in V3 configs per `LEDGER_REPORT §6`!).
     - Vertical shear / Rice joint pair $(x, \partial x/\partial z)$ across Max-Q (`5–16 km`).
     - Column-integrated density / `T` layer means (`iss.07`/`iss.19`, keeping pressure/density hydrostatically honest!).
     - Surface `0–30 m` calm/gust/inversion fidelity (`mr.18`/`mr.44`).
  2. **Key strategic insight for `SQC-1` (Pass 13):** A proper score applied to a *vector of physical functionals* $\Phi(\mathbf{x})$ (dimension `~10–30`, NOT `179`!) stays strictly proper *for the law of those functionals*, avoids high-`D` Energy Score correlation blindness (`Scheuerer & Hamill 2015`), and directly optimizes rocketry outcomes without Goodharting pointwise node CRPS!

## 3. Verified Literature Added (`PAPERS.md` link)
- **Barrowman / Wind-Weighting / FAA Part 450 dispersion:** https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGDelqgo9WuSZnwgjnLjbmfYHVK4fYvJuPQZ7wBuZDMDFsWpMfSxMHDLqgFoFMZzCCii8NBDbj-j4zKKsvbBaJsjwlQGtRzTYRBzAnHjyLDwedwIi2gIbhqULCQXKonMpQ52Lz0zm2Cgvi3BfYZv0wwwTT-LllXA7TRpFQSvyQVubibA2J9oswuDHC_4z6hsBuQVyy53oyN
- **Rice's formula for threshold upcrossing rates:** $\nu(u_0) = \int_0^\infty \dot{x}\,p(u_0, \dot{x})\,d\dot{x}$ (standard stochastic structural dynamics result; governs Max-Q peak bending-load exceedance probability over random shear/turbulence).
