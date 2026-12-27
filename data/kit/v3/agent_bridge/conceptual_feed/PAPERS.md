# Verified External Literature Catalog

All entries retrieved via `search_web` using strictly generic scientific/mathematical queries (zero repo metrics, paths, or Earth-GRAM numbers).

## 1. `CROSS_ANALOGUES` / `ATMOS_DYNAMICS` (Pass 5)

### `lit-fritts-alexander-2003` — Fritts & Alexander (2003)
- **Citation:** Fritts, D. C., & Alexander, M. J. (2003). *Gravity wave dynamics and effects in the middle atmosphere.* Reviews of Geophysics. `[VERIFIED_LIT]`
- **Sources:**
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGVh21maNEVoKWKYcbiDsPbhanPpu4CnKN75lppBbRYBeKqSVHOzpHebRKV39dwy8APT-bkempWVcvWtfqXYu6exVxm2STKRbn3SZkJsrsJu83IK4afbP_avODjONWJoM5q9aJU6E37QpJ7Yw==
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFhI3-acRY-8SjAKT0rHlbMmJ9P43DzWNeMR5PAbtr3k39ldKslq-Y857HzK0gbobkh-MrHYhh9E-guvEf_KpFq7d-gh0fX91IAoRm8zQUxz3WV5xV8GGmlytwLcsYv3zK8KNM4EhPMBstBZwWQ77nIMcbhTVUjHbkl_Qs27PtsdLpnYSQyzJLA3Du2i-vf3o9HDSAjri8ej61Zs8YRaMI=
- **Key Verified Equations / Relations:**
  - Boussinesq/anelastic linearized inertia-gravity wave (IGW) polarization relations for wave vector $(k, l, m)$ and intrinsic frequency $\hat{\omega}$:
    - Continuity (2D in propagation plane): $m \hat{u}_\parallel + k \hat{w} = 0$
    - Coriolis momentum balance: $\hat{v}_\perp = -i \frac{f}{\hat{\omega}} \hat{u}_\parallel$ (elliptical hodograph; minor/major axis ratio $= |f/\hat{\omega}|$)
    - Thermodynamic displacement: $\hat{\omega} (\theta' / \theta_0) \approx N^2 \hat{\xi}$ (with $\hat{w} = i \hat{\omega} \hat{\xi}$), giving quadrature coupling between $T'/T_0$ and horizontal wind perturbation.
  - **Rotary spectrum:** $W(z) = u'(z) + i v'(z)$ decomposes into CW and CCW circular components vs. vertical wavenumber $m$.
  - **Hemisphere rule (upward energy flux / downward phase propagation):** Anticyclonic rotation with height — **clockwise (CW) in NH**, **counter-clockwise (CCW) in SH**.
- **Assumptions Held / Broken in 0-80 km Column:**
  - *Holds:* stably stratified free troposphere & stratosphere ($N^2 > 0$), quasi-linear wave packets, mid-latitude $f \neq 0$.
  - *Breaks:* unstable/neutral convective BL ($N^2 \le 0$), equator ($f \to 0$, equatorial waves dominate), critical layers ($\hat{\omega} \to 0$), breaking/KH turbulent sheets (non-wave nonlinear regime).

### `lit-vanzandt-1982` — VanZandt (1982)
- **Citation:** VanZandt, T. E. (1982). *A universal spectrum of buoyancy waves in the atmosphere.* Geophysical Research Letters, 9, 575-578. `[VERIFIED_LIT]`
- **Sources:**
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFY-6GqRXdgZpbz5tyNt0BiKbnd8QPPM9R6W1-s9HCV5xYIbpqHRDs6ihjGLqWfnr57qO7gfciFXHPTg7PHnGpYQ06Vl7yCYBwen7wE97RkpFid7GKGH47w0QVfKm_yTH_6eHAVzAHFG4V6jwgQdsBF1FEPdEoP8m1ZX8_O79Q9
- **Key Findings:** Atmospheric mesoscale wind/T vertical wavenumber spectra collapse onto a universal Garrett-Munk-analogue shape scaled by buoyancy frequency $N$ and wave energy, with unsaturated growth $\propto \rho_0^{-1/2}$ below $m_*$ and a saturated instability-limited tail $\mathrm{PSD}(m) \propto m^{-3}$ above $m_*$.

### `lit-smith-fritts-vanzandt-1987` — Smith, Fritts & VanZandt (1987)
- **Citation:** Smith, S. A., Fritts, D. C., & VanZandt, T. E. (1987). *Evidence for a saturated spectrum of atmospheric gravity waves.* Journal of the Atmospheric Sciences. `[VERIFIED_LIT]`
- **Sources:**
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQETbsjUbL1jbmDUsSo3E0dT0YFYg5lNf6YAbsX8t9UkZEHgeMoB3KNIs2vbMfAH5GW2z3-irEQSu_0WV3zEpGFuy6liJBSkKxxgdo6dF5-p5jPFJinvYdZUOFz8VmPaQXSl25lF3NBVLhTuEK_a_v-IVR_3veG1l4yRYIMYmh5MQHh7V-LQhsWL3rzlFbvIMGyypIZNdzc6vC12azasWXjKUxxxOMo=
- **Key Equation:** Saturated vertical wavenumber horizontal-velocity PSD scales as $E_{uv}(m) \approx c_{\text{sat}} N^2 m^{-3}$ (canonical $c_{\text{sat}} \approx 1/6$, varying to $\sim 1/10$ by one- vs. two-sided / instability-criterion convention — verify exact convention before hard-coding!).
- **Modeling Implication:** Perturbation amplitude at saturated high-$m$ scales linearly with local Brunt-Väisälä frequency $N(z)$, naturally linking wave roughness to local static stability (e.g., sharp tropopause inversion layer vs. neutral mixed layer).

## 2. `INFO_STATS` (Pass 7)

### `lit-scheuerer-hamill-2015` — Scheuerer & Hamill (2015)
- **Citation:** Scheuerer, M., & Hamill, T. M. (2015). *Variogram-based proper scoring rules for probabilistic forecasts of multivariate quantities.* Monthly Weather Review. `[VERIFIED_LIT]`
- **Sources:**
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEDZ9lVi-AmUZJAgMtlJIHFFfnP7nrAaOMLge5VMCmc3ABAYcvGIzjR9X3JbgzXaVlHh91meueWjaeGsAsqbmQfrNWqlwjLSNnEtDmIFWAZLEck77ituJ-Nl1TN03mJGnvzVLuLj0BnQ==
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHviys71GNJs7T-7vuTLOL1WQ02678YbUKTJB0fRginnDpkj05FZeXo8ZOAIWVviS6FaUUXJEaPcJZV1jvJbJg6MUlZShRolhBpmVtgkg5cxhc2In2kwK7h
- **Key Findings:** Energy Score loses correlation-discrimination sensitivity in high dimensions (`D = 179` here!). Pairwise variogram score (order $p$, e.g. $0.5$) restores correlation discrimination while remaining proper (though not strictly proper for marginals alone — pair with CRPS).

### `lit-ferro-2014` — Ferro (2014)
- **Citation:** Ferro, C. A. T. (2014). *Fair scores for ensemble forecasts.* QJRMS. `[VERIFIED_LIT]`
- **Sources:**
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHhpvkCGOa4dfc6RCZOJsup1TeSUpZ_QAa0PRNLyWYtULTppeGtAdBkFy-rJHRoyJ9tmDaUZJ1dhC-xifauxCz9hIHrdPa9njTwhCGaoM5frA_c9VTzDp6eXSvU0pZv0UuYNT6tH2bI9JagcWOM3cL4ayXuhV3rOtLref58k3FwtHoJ5QYKZJeCN131g4RgtdCwWYc=
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFkTfjcTnLya49WPV4UvP21hxfTi8q2OowxbirdBK7cPdGUFJ_ieITbuH78wEjTCAAAxmFM-5JN3tfm15rLUyJLqkygu8VBlxSDPFwVSngFKPBPHtEl-ED5
- **Key Findings:** Standard finite-ensemble proper scores contain $O(1/m)$ discretization bias rewarding under-dispersion; fair estimators remove it unbiasedly (basis of almost-fair CRPS in AIFS-CRPS). *Note:* fair debiasing assumes exchangeable i.i.d. members (violated by `antithetic=True` unless cross-pair masked — see `F7`).

### `lit-thorarinsdottir-gneiting-2010` — Thorarinsdottir & Gneiting (2010)
- **Citation:** Thorarinsdottir, T. L., & Gneiting, T. (2010). *Probabilistic forecasts of wind speed: ensemble model output statistics by using heteroscedastic censored regression.* JRSS-A. `[VERIFIED_LIT]`
- **Sources:**
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGlpcjQxfu4HdcnzTGBID12cZkc_ZfUZe8E25dKhkrZpvK4mYEVZ4fiToEfyICfCqdffzwr7ZNcXnRwz6JeOXkQbXHOU8lEWrvKRu3c_jY7z4suD66rwPv22Jji0bpzaFCe0X5u9TEZZJNxNTlCow==
- **Key Findings:** Surface wind speed observations exhibit censoring at anemometer calm thresholds (e.g., `< 1 kt` reported as `0`) and rounding to discrete bins. Left-censored (Tobit) predictive distributions and censoring/rounding-aware CRPS evaluate calm shares fairly without mistaking instrument threshold bunching for forecast error (`iss.21`, `G3-d`).

### `lit-gneiting-ranjan-2011` — Gneiting & Ranjan (2011)
- **Citation:** Gneiting, T., & Ranjan, R. (2011). *Comparing density forecasts using threshold- and quantile-weighted scoring rules.* JBES. `[VERIFIED_LIT]`
- **Sources:**
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF3cFoWhoYX6Ucl6nSpd9YN5nyRyI2H7imYP7cOWJicA83_lkUd7Bmlc0ftKJ4-LiWMdmlOPqHjyHs7U1DZfh5q5vPx2AgT6M4hlTVyLvY1jVtBSYhaTRLB1wpdyrZtOeygUjRR3vF_KgFtRNo0mlZiHgY=
- **Key Findings:** Fixed threshold weight functions $w(x)$ preserve propriety when focusing on tails (chaining/threshold-weighting must NOT depend on the scored outcome or model output). Small ensembles (`m=4`) have high tail-score variance/bias — directly explains noisy `tw` verdicts in `LEDGER_REPORT §2` and `§14`!

## 3. `ATMOS_DYNAMICS` (Pass 10)

### `lit-beljaars-holtslag-1991` — Beljaars & Holtslag (1991)
- **Citation:** Beljaars, A. C. M., & Holtslag, A. A. M. (1991). *Flux parameterization over land surfaces for atmospheric models.* Journal of Applied Meteorology. `[VERIFIED_LIT]`
- **Sources:**
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF7OuGPOcHdaa9HQzI0B27cEMkpEa8BSCBCI4e4yGe1HdPEacRsL113fHH-ghAhJWel9iM1pTzAKod3U7MEnE9oOEiZz_ycsuGIyBFj9JbUnOCErIcbOqW9Dm4W-W6HC3-F1enKFTTYdhrMJlgdJLc3yerSsSCgZz3vIe1mfA0P7zqFbAqs6jeCDO53qyhVB2JVYd6WRvSa7Bqaw3sm5a1tU6Q==
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE41C9p_SZ_IPQypTorEcwJL1zItLmES3iTvUTNJL0CZCfUeRmkpso8WWdmiMAJ_BfBUlQcFKcn3ny7-KZ7YyL7fzEynR0Ih3r_BDG42p9YQIdtPVFQogl-Hr3YU5F-mz4qSeLR5eW_Ndm60r0chqORN0RL_tAOA_r777LOUgH-_90kELutQQs_gmz1FX9B-HajuilDBpt_Y9u9IRY30zjtcKVaiGB8LJ8LeOdHq0KMMnXl
- **Verified Equations ($\zeta = z/L > 0$, $a=1.0, b=2/3, c=5.0, d=0.35$):**
  - $\Psi_m(\zeta) = -\left[a\zeta + b\left(\zeta - \frac{c}{d}\right)e^{-d\zeta} + \frac{bc}{d}\right]$ (check $\Psi_m(0)=0$; small-$\zeta$ slope $= a + b(1+c) = 5.0$, matching Businger-Dyer!).
  - $\Psi_h(\zeta) = -\left[\left(1 + \frac{2}{3}a\zeta\right)^{3/2} + b\left(\zeta - \frac{c}{d}\right)e^{-d\zeta} + \frac{bc}{d}\right]$.
  - `[DERIVED]` check: $-\Psi_m'(\zeta) = a + b(1 + c - d\zeta)e^{-d\zeta}$ (note the search summary dropped the $b(c-d\zeta)$ product rule term — exact calculus gives $\phi_m(\zeta) = 1 + \zeta[a + b(1 + c - d\zeta)e^{-d\zeta}]$).

### `lit-cheng-brutsaert-2005` — Cheng & Brutsaert (2005)
- **Citation:** Cheng, Y., & Brutsaert, W. (2005). *Flux-profile relationships for wind speed and temperature in the stable atmospheric boundary layer.* Boundary-Layer Meteorology (CASES-99 tower data). `[VERIFIED_LIT]`
- **Sources:**
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH-xKU-prIaG3U_8vVcc7p6UJHZbLL8-Wy13Cq3tQEeUhtEH8KIR2vfnkCNhP0n7bkP17BilX2E_CcIGCbLwU8lxmXV6LB4UiI04OcFBdh4z820F5y5PfEOG-j70xOEJNtKHHre4MR1c82hQnASjEy1-IoS2TQi4Y30DKROI50oVKaB7dmZ9rgWH96N0QH2pfwqKOxd33DP5-D8cSb9KmuVdW_CM5g_i-2JYOfRnBBfFGZ1I0D_emzjHLx44BD4i-NUNMjuyidex6jgFH8=
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFBdv9VERHufLB11gvcam9UxJwzEfteRf-pa6e-VobQ4LzKK7BL4olPRPS0JXXqP21bxRupPhG4iwyAUdHmFs2QZ5UF62x4LhCKp2jIIwP2a6Kq_4ssavCES38dkJsTV79y2FWSNNCYQlO54y64r_dp7JrpX147rXZBlJFghM
- **Verified Equation ($\zeta = z/L > 0$; operational MYNN/HRRR parameters $a \approx 6.1, b \approx 2.5$):**
  - $\Psi_m(\zeta) = \Psi_h(\zeta) = -a \ln\left[\zeta + (1 + \zeta^b)^{1/b}\right]$ ($\Psi(0)=0$, small-$\zeta \approx -6.1\zeta$, large-$\zeta$ approaches `z`-less asymptote $\phi \to 1 + a = 7.1$, no unphysical cutoff at $\zeta = 1$!).
- **Assumptions Held / Broken:**
  - *Holds:* horizontally homogeneous terrain, valid roughness $z_0$ per wind sector (`mr.47` / `D-14`!), steady surface layer ($z \lesssim 0.1 h$).
  - *Breaks:* single hardcoded $z_0 = 0.1$ across urban/forest/grass towers (explains why `mr.43` failed `0x47`: ARM `-2.2%`, Karlsruhe `+7.6%`, Lindenberg `+4.5%`!), very calm intermittent turbulence / drainage flows, and station exposure bias (`mr.45` found 84-95% of missing 10 m calms sit at 7 stations, by day too!).

## 4. `INFO_STATS` — Generative Scoring Backbones (`SQC-1`, Pass 13)

### `lit-pacchiardi-2024` — Pacchiardi, Adewoyin, Dueben & Dutta (2024)
- **Citation:** Pacchiardi, L., Adewoyin, R. A., Dueben, P., & Dutta, R. (2024). *Probabilistic Forecasting with Generative Networks via Scoring Rule Minimization.* JMLR, 25(45), 1–64. `[VERIFIED_LIT]`
- **Sources:**
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH__RSjah2KWMyEuGm1GG67gLdYpq91eqMWSOXA50R8E2sPoxn7qTz_aa4uW9081pv_avxfHgrYjhVYftsdL7vKBwVtPkp3HAD-L6iQdaNDeQZwp2g1KZc
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFtwHQAMUSG4pAAxkaWxeYu1Y8p9yJhhQp-t2BP_LbJ7G4tinPhiK_D-N_gVQ89UmXFLvV60SmtT8B5TxXGXdNTOOq5WCGLFbjKVvEA0q8756YUMie6PWUKA==
- **Key Findings:** Adversarial-free training of implicit generative networks via strictly proper Energy and Kernel Scores (and Energy+Kernel hybrids) achieves asymptotic consistency and stable gradients. *Warning:* high-D isotropic RBF kernel scores vanish when bandwidth mismatches dimension scale (`cand4-dct-kernel-head`).
- **Sources (Sliced CRPS / Sliced Wasserstein context):**
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFlAbsRWMLdGcFRDzdeFgnsZDUB1cDk164ZqKugaecy3Uh-Fqn-tGzNZjbb4qbM4HGK2YkhdYRMEBT0TIBgeGNUr1jFE18egLrnyqWkowUEcY03DaS2uLhetgtpJJvZuhAFtoOmKTBlXgI1ktpPkZy4fJDoM2zcV72_xA1JFQ==

### `lit-gorham-mackey-2017` — Gorham & Mackey (2017) + Sriperumbudur et al. (2010/2011)
- **Citations:**
  - Gorham, J., & Mackey, L. (2017). *Measuring sample quality with kernels.* ICML (PMLR). `[VERIFIED_LIT]`
  - Sriperumbudur, B. K., et al. (2010, 2011). *Hilbert space embeddings and metrics on probability measures.* JMLR. `[VERIFIED_LIT]`
- **Sources:**
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFjQ6HgYjT7fazoIGEjJs3wwPs1wQKuKtjDGE1_r5QUOdDlsROHCJXUk1e3OBueY0aBN-rUHjsByykq4X8-OM09Cd5CT_XvYW1A-b8F5IOy6c8S9tUpDXg==
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGWKhyoegph74P2NQwHiSV4M1kSc3ld8CTVEQ5uPc5bObTXjzSNoDIc-tcqOuOX66LS_8H8rnDW1iVQVvhQVYy8XNRCkEC0SmuSfpD6CKPIA46Bmn3pmA==
- **Key Verified Theorems:** The Inverse Multiquadric (IMQ) kernel $k(x, y) = (c^2 + \|x - y\|_2^2)^\beta$ for $\beta \in (-1, 0)$ is positive definite and **characteristic** on $\mathbb{R}^K$, with slowly decaying **polynomial tails** that preserve convergence/discrepancy detection where exponential-tail RBF kernels go blind.

### `lit-owen-2007` — Owen (2007) Pigeonhole Bootstrap (`SQC-5`, Pass 37)
- **Citation:** Owen, A. B. (2007). *The pigeonhole bootstrap.* The Annals of Applied Statistics, 1(2), 386–411. `[VERIFIED_LIT]`
- **Sources:**
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGXgfnDayJVQ8wZU4xNUkzVjhJc2AY5Gloa5c9jIDtu2j4q3k-dGBd4XJTJA_9ZM-u5TNSg854DZNF6RlEGLB05PpnYkj3tBt3_2i01c-eSOMeQdyAz
  - https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE_olnYVXG3emkl8SUvseX3oIgXvsEQscRZUFcHoXQye1pKJHKj_IH6MOkyfRCCXP2hCHXST9fHTMtycRofVLtNzNZCbirmMSmLvkATFeuF6Pysbudf
- **Key Findings:** Independent Multinomial resampling along crossed row (station) and column (time block) axes yields a strictly non-negative variance estimator for crossed, unbalanced random-effects models ($d_{st} = \mu + \alpha_s + \gamma_t + \epsilon_{st}$). Row and column variance components match truth up to $O(1/S)$ and $O(1/T)$; the idiosyncratic error component $\sigma_E^2$ is overestimated by a **factor of 3** (conservative bias). Used in `dossiers/two-way-boot-and-anchor-guard.md` (`boot2d`).
