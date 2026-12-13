# Fixing realism for flight

Written 2026-12-11. This is a research and planning file. Nothing in it is built, run, wired or committed yet. No defaults change.

**Scope.** Everything that makes a single sampled atmosphere, or a set of them, look or behave unlike the real air a vehicle flies through:
- sounding rockets
- balloons
- drones
- aircraft through the climb

The file lists every realism issue found (R1 to R16). Each issue gets:
- the evidence (row ids and numbers);
- why it matters for flight;
- what exists already or was tried;
- several solutions, explained in detail.

Each solution says what it targets, its cost, the data it needs, its risks and a pass rule written before any run. Section 3 gives the recommended order of work. Section 4 lists the data and the locks. Section 5 lists the sources.

**How to read "realism" here.** The scores we optimise (CRPS, twCRPS, coverage, Brier skill) judge each height and variable *one at a time*. A flight integrates the air *along a path*: it feels the change of wind across 50 to 500 m (shear), its peaks (gusts, max-q crosswind), the vertical wind, and how all of these line up in one column. An ensemble can be perfectly calibrated at every height and still give members that are too smooth, wrongly layered, or wrongly coupled. Realism means two things here:
1. **Member realism:** each member, taken alone, has the structure of a real sounding (shear spectrum, inversions, wind turning, tropopause shape, turbulence patches).
2. **Joint realism:** the set of members has the right *joint* statistics for path-integrated quantities, such as shear buildup, max-q load proxy, drift and landing dispersion.

**Correction to an earlier answer (2026-12-11, the "44 profiles" question).** I said the 500 m grid caps the shear and that nothing in the plans addresses it. That was wrong. Two pieces already exist, but both are opt-in or limited:
- **GX21 sub-grid wind** (`tempest_arknet/subgrid.py`, `api(..., subgrid=True)`): fBm draws on a 10 m grid between the model heights, with patchy lognormal amplitude. It is fitted on GRUAN RS41 soundings and passes its sd-ratio and kurtosis checks (0el, 0eo, 0es).
- **Dryden / von Kármán turbulence** on a 2 m path (`tempest_weather/flight/dryden.py`). It is ON by default inside the flight-sim engine (`engine.sample_sobol_batch(include_dryden_turbulence=True)`), but it is not applied by the `tempest_arknet` API.

The real issues are narrower:
- GX21 is off by default.
- GX21 is fitted on wind smoothed to about 100 m, so it understates the smallest scales.
- GX21 is stationary: it does not depend on Ri, the jet or the tropopause.
- GX21 draws u and v independently and adds nothing to T.
- GX21 and Dryden are not band-split, so they can double-count below about 1 km (R2).

The 44-height grid itself is: 10, 50, 100, 150, 200, 300, 500, 750, 1000, 1250, 1500, 2000 m, then every 500 m from 2500 to 18000 m.

---

## 0. The layers of a flight atmosphere today

| Layer | Code | Default | Known realism status |
|---|---|---|---|
| Resolved profile: u, v, T, RH at 44 heights, from the climate stack or Mode F | generator, calibrate/*, `modeF_global.py` | on | Calibrated per height. Member structure weak (WEAKNESSES §2) |
| Derived p, rho, a | `profiles/thermo` | on | Consistent with each row (V6: density within 0.5 % of balloons) |
| Between-node interpolation | `api.py:149,160` (linear; log for p and rho) | on | Linear = zero curvature between nodes. Too smooth |
| Sub-grid wind (GX21) | `tempest_arknet/subgrid.py` | **off** | sd and kurtosis pass. Stationary; u and v independent; no T |
| Turbulence (Dryden / von Kármán) and 1-cos gust | `tempest_weather/flight/dryden.py` | on in the flight engine only | Near ground: balloon-like shear (IL-164). Aloft: too weak (IL-164). One L per profile. Gust start uniform over 0–12 km |
| Vertical wind w | `tempest/output/whead.py`, `thermals.py` | **w=None** in `api.py:300,321` and `nearterm.py:131`; readers fill zeros | Thermals: DP9 FAIL on amplitude (2× too strong in complex terrain); night gate passes (0fx) |
| Gust law (gust_mu, gust_beta) | sample keys | **None** in the `tempest_arknet` paths | The Dryden gust then falls back to an unconditioned uniform peak of 3–15 m/s |
| Time coherence (hourly) | `tempest_weather/coherence.py` | opt-in | Toeplitz lag copula with shear-tercile regimes |
| Horizontal / 4D correlation along the path | H9 / H9b / H9c (planned) | none | A frozen column is used for the whole flight |
| Above 18 km | climatology knots in `api.py` | on, flagged | Not member-consistent; a seam at 18 km |

**Evidence base (all ≤ 2021 fit, DEV 2022–23 checks, unless marked):**
- **WEAKNESSES §2 "member realism"**, members vs truth:
  - wind turning 10 m → 1 km (NH): +5.6° vs +20.9°;
  - night inversions: 6.4 vs 11.9 %;
  - day superadiabatic: 19 vs 34.9 %;
  - superadiabatic aloft: 2.7 / 3.1 / 1.4 % vs 0.4 / 0.2 / 0.1 %;
  - Ri<0.25 share: 8.1 / 9.0 / 5.8 % vs 4.2 / 4.4 / 3.4 %;
  - 1–5 km lapse rate: p99 +4.0 vs +6.4, sd 2.78 vs 3.19;
  - tropical T seesaw: +0.02 vs −0.62;
  - 4 km lag correlation: T 0.37 vs 0.26, u 0.59 vs 0.70;
  - skew has the wrong sign at 16 km;
  - curvature below 300 m: 3.65 vs 4.81;
  - tropopause height: +228 m overall, +1150 m for 5–9 km tropopauses (folds missing);
  - jet p90: 53.8 vs 56.1.
- **IL-103 / IL-163:** balloon shear is about 1.7× ERA5 shear at every quantile. The generator reaches about 80 % of balloon shear in the free troposphere and 45 % at 0–1 km. With a balloon-fitted shear map, the 0–1 km p99 shear was still 68 vs 100.
- **IL-164** (historical, scored on 2024–25 before the lock): 0–1 km shear p50 / p90 / p99, tool vs balloon:
  - profile only: 0.82 / 0.66 / 0.46;
  - profile plus default Dryden: 1.08 / 1.12 / 0.88 (balloon-like).

  Aloft, Dryden barely moves the ratio (5–12 km 0.89 → 0.91; 12–18 km 0.68 → 0.69). Verdict: "aloft needs a balloon-fitted stochastic fine-scale shear term". GX21 was the answer to that.
- **final_problems.md (2026-12-10):**
  - A3: T coupling aloft.
  - A4: wind coupling at the 0–1 / 1–5 km seam (0.56 vs 0.66; GX22j failed).
  - A5: the speed tail leans at 12–18 km.
  - A9: Mode F over-forecasts near-surface tails by 1.6×.
  - B1: v is over-confident.
  - C7: flight localisation untested.
- **Mode F joint structure:** D1 coupled mix draw (row 0lm) cut shear CRPS by 1.5–11.8 % at a marginal cost of +0.04 %. It is opt-in.
- **Experiments already tried on member realism:**
  - RA28 departure rotation: turning fixed, score neutral.
  - RA22 / RA23g convective adjustment: superadiabatic share 2.39 → 0.94 %, score neutral.
  - RA23d/e hinge: physics PASS, tail FAIL.
  - RA24 shear energy score: null.
  - Lesson: **losses cannot add information the targets lack, and physics fixes that narrow spread cost the tails.**

**Design rule for this file, from that lesson.** Every fix below is one of three kinds:
- **(a) post-hoc and marginal-preserving.** It leaves each height's distribution unchanged, so CRPS at the 44 nodes is unchanged by construction.
- **(b) between-node only.** The delta is zero at the nodes, as in GX21.
- **(c) a new target.** Train on data that actually contain the structure (high-resolution sondes), not on ERA5.

Ideas that would push ERA5-fitted members toward balloon structure through a loss are avoided, because that fights the truth they are scored against.

---

## 1. Cross-cutting first step: a flight-realism scorecard (FR-0)

**Why first.** Most realism defects were found one at a time (WEAKNESSES §2, IL-103, IL-164, DP9), with different scripts, truths and windows. No single check tells us that a change made flights more realistic without breaking anything. Without one, every R-fix below would need its own pass rule, and fixes could trade against each other unseen. For example, adding sub-grid shear (R1) also raises the Ri<0.25 share (R4).

**What it is.** One read-only script, `scripts/flight_realism_card.py`. It takes a sample set (any mode, any options) and a truth set, and prints member-vs-truth ratios with pass bands set in advance. Truth sets, all ≤ 2021 for fitting and DEV 2022–23 for checks, with the holdout stations dropped:
1. **IGRA at 44 heights** (`data/igra_heights`): coarse structure.
2. **NCEI 1–2 s BUFR soundings** (D11: `dl_bufr_trial`, `dl_bufr_seasonal`, `dl_bufr_seasonal_1719`) and **GRUAN RS41** (2017–21). These give fine structure at 10–50 m.
3. **ARM SGP 915 MHz profiler** (1998–2019) and **Doppler lidar 2010–2021**. These give BL wind, w and time coherence. The 2024–26 files stay locked.

**Metrics, grouped by what a vehicle feels.** Each metric is reported per band (0–1, 1–5, 5–12, 12–18 km), per day/night and per lat band.

1. *Shear at many layer depths.* |ΔV| over Δz = 25, 50, 100, 250, 500, 1000 m at p50 / p90 / p99 / p99.9, as a model/truth ratio. This is the NASA "shear buildup" view: launch-vehicle design uses the largest wind change over a set of layer depths from about 100 m to 5 km.
2. *Vertical structure functions* D(Δz) = ⟨(x(z+Δz) − x(z))²⟩ for u, v and T, and their log-log slope. The saturated gravity-wave theory predicts a vertical-wavenumber spectrum close to m⁻³ in the free troposphere and lower stratosphere, with an amplitude that scales with N². That means D(Δz) ∝ Δz² at small Δz.
3. *Kurtosis and skew of shear* (intermittency), and the *fraction of shear in the top 10 % of layers* (patchiness).
4. *Rotary split.* The share of fine-scale wind energy rotating clockwise vs anticlockwise with height (inertia-gravity-wave signature; the sign flips between hemispheres), and the u-v cross-correlation of fine-scale wind.
5. *Stability structure*:
   - Ri distribution (share < 0.25, < 1);
   - N² distribution;
   - inversion and superadiabatic shares (night/day, aloft);
   - lapse-rate distribution in 1–5 km;
   - curvature below 300 m.
6. *Turning:* 10 m → 1 km direction change (NH / SH sign).
7. *Features:*
   - tropopause height, sharpness and double tropopauses;
   - jet core speed, height and depth;
   - nocturnal low-level jet frequency and height.
8. *Coupling:*
   - cross-height correlation matrices (the 4 km lag test, the A4 seam);
   - u-T and RH-T cross-correlation by height;
   - variogram score and energy score.
9. *Flight-derived (vehicle-agnostic):*
   - max-q crosswind proxy: max |V⊥| × ρ over 8–14 km;
   - integrated drift of a reference ballistic path;
   - "qα proxy": ρV² × |ΔV/Δz| over 1 km windows;
   - landing ellipse area of a reference rocket (via `rocketry.landing_dispersion`).

**Pass logic.**
- A realism fix is adopted (as opt-in or as a flight default) only if:
  - it moves its *target* metric into the band [0.9, 1.1] of truth, or halves the gap;
  - it does not push any *other* card metric outside its band by more than the noise between seeds (measured first with 3 seeds of the unchanged baseline);
  - node CRPS, cov90 and twCRPS on DEV stay within ±0.1 % for fixes of kinds (a) and (b), or within the usual gate for kind (c).
- The card is also run on the BUFR truth after coarsening it to the 44 heights. That gives the "same-resolution" comparison and shows which gaps are resolution artefacts (expected and fine) and which are genuine member defects.

**Cost.** 1–2 h of CPU to write and calibrate; minutes per run. No downloads (all data on disk). No model change.
**Risk.** None. It is read-only.

---

## 2. The issues and their solutions

### R1. Fine-scale wind shear between the model heights is missing or underpowered

**What is wrong.** Between nodes the API interpolates linearly, so a member has *no* shear structure at scales under the node spacing (500 m above 2 km). Real soundings show strong, sheet-like shear layers 50–300 m thick, and these drive structural loads, angle-of-attack excursions and control saturation.

**Evidence.**
- Balloon shear is about 1.7× ERA5 (IL-103/163).
- With a shear map, the 0–1 km p99 is still 68 vs 100.
- IL-164: Dryden aloft adds almost nothing (12–18 km ratio 0.68 → 0.69).
- Curvature below 300 m: 3.65 vs 4.81.
- GX21 P (patchy fBm) passes the sd ratio (0.95–1.03) and kurtosis (error 0.35 vs grid-only 0.90). It is off by default and fitted on GRUAN wind smoothed to about 100 m.

**Why it matters for flight.** NASA design-wind practice for launch vehicles was built around exactly this:
- High-resolution Jimsphere profiles (tens of metres) showed that the rawinsonde-resolution wind used in early design was inadequate.
- The Shuttle work replaced a synthetic scalar wind model with a vector one.
- Gust and shear loads came from high-pass-filtered Jimsphere profiles.
- For sites without Jimsphere data, MSFC built a PSD-based simulation that adds the small-scale perturbations to low-resolution profiles (NTRS 20040034028).

Our linear interpolation is the "low-resolution rawinsonde" case those reports warned about.

**What exists.** GX21 (opt-in), Dryden (flight engine), IL-103 shear map (not adopted), AV35 balloon shear map aloft (PASS with 5–12 km at half gain, waiting on ASK_LATER 34; adoption status to confirm).

**Solutions.**

**R1-S1. Make GX21 the default in flight paths only.** (Kind (b), cheap.)
- *What:* turn `subgrid=True` on by default inside `rocketry.realisation`, `rocketry.global_monte_carlo` and `flight_sim_readers` (the path consumers). Keep it off in `api.atmosphere()` table output, which is the scored product, so node scores and existing tables are bit-for-bit unchanged.
- *Targets:* R1 aloft (5–18 km), where IL-164 showed Dryden cannot help.
- *Must come with R2-S1*, the band split, or 0–1 km shear double-counts (IL-164 shows profile + Dryden is already balloon-like there).
- *Pass:* FR-0 shear ratios for Δz = 50–250 m in 5–18 km inside [0.9, 1.1] at p50 and p90, and p99 within [0.85, 1.15]; 0–1 km ratios not above 1.15 with Dryden on.
- *Cost:* under 1 h. *Risk:* low. Flagged quality string already exists.

**R1-S2. Refit GX21 on raw high-resolution sondes (D11 BUFR 1–2 s + GRUAN unsmoothed).** (Kind (b).)
- *What:* the current fit uses wind smoothed to about 100 m, so its fBm exponent and amplitude describe 100 m–500 m scales only and the 10–100 m band is extrapolated (documented shortcut).
- Refit per band (0–2, 2–10, 10–18 km) on the raw 1–2 s data:
  - convert to a height series using the rise rate (about 5 m/s → 5–10 m per sample);
  - remove the sensor/GPS-processing noise floor. RS41 wind is filtered inside the sonde; estimate the noise floor from the structure-function intercept at Δz → 0 and fit only Δz ≥ 30–50 m;
  - fit (β, amp, s) again.
- Also fit a *separate* small-scale exponent below about 100 m if the structure function bends. Turbulence layers (Kolmogorov-like, D ∝ Δz^{2/3}) and gravity waves (D ∝ Δz²) have different slopes, so a two-slope (broken power law) fBm may be needed.
- *Targets:* R1 at Δz = 25–100 m (rocket body length to tens of body lengths).
- *Data:* on disk (D11 trial plus seasonal 2017–21; GRUAN 2017–21). Drop holdout stations.
- *Pass:* structure-function slope and level vs raw-sonde truth within ±10 % for Δz 30–500 m in each band, on DEV 2022–23 GRUAN. Also verify against the D11 2020–21 seasonal set kept out of the fit.
- *Cost:* 3–5 h of CPU. *Risk:* sonde noise mistaken for shear. The noise-floor step and an RS41 vs RS92 comparison control this.

**R1-S3. Conditional amplitude (state-aware sub-grid shear).** (Kind (b).)
- *What:* the current amplitude is stationary per band. Real fine-scale shear is not:
  - it is strongest just above the tropopause and under jet cores;
  - it is strong in stable layers, where saturated gravity-wave amplitude grows with N (saturation theory: E(m) ≈ N²/(2m³), so sub-grid shear variance ∝ N²);
  - it is strong in low-Ri layers, where KH billows form.
- Fit a lognormal regression for log amp per 500 m layer from the BUFR residuals (raw profile minus its 44-height interpolation). Predictors come from the *member's own resolved layer*:
  - log N², resolved |dV/dz|, resolved Ri;
  - distance to the tropopause, speed relative to the jet core;
  - lat band, season.
- At sample time the amplitude field is then driven by the member, which ties R1 to R4 and R5 physically.
- *Targets:* R1 and the *where* of shear. It also feeds R2-S3 (patchiness location).
- *Pass:* beyond R1-S2's rule, the predicted amplitude must rank layers. Spearman ρ > 0.3 between predicted amp and observed residual rms per layer on DEV. The tropopause-region shear ratio (±1 km of the tropopause) must reach [0.9, 1.1].
- *Cost:* 3–4 h. *Risk:* overfitting a few stations. Use leave-station-block-out CV.

**R1-S4. Rotary (polarised) u-v sub-grid draws.** (Kind (b).)
- *What:* GX21 draws u and v independently, i.e. isotropic, unpolarised noise. Fine-scale wind in the free atmosphere is dominated by inertia-gravity waves. Their hodographs are ellipses that rotate with height, mainly clockwise with height in the NH lower stratosphere for upward-propagating energy, and the sign flips in the SH.
- Draw the complex series w(z) = u′ + i v′ with *separate* clockwise and anticlockwise spectra: two fBm series with fitted energy shares per band and hemisphere. This keeps the total sd the same and gives realistic veering and backing of the fine-scale wind.
- *Targets:* direction-change realism at 100–1000 m and the R6 u-v coupling. It matters for any vehicle whose load depends on the *direction* change of the wind (crosswind rotation through max-q).
- *Pass:* FR-0 rotary split and u′-v′ correlation within ±0.05 of truth per band; GX21's sd and kurtosis passes kept.
- *Cost:* 2 h. *Risk:* low.

**R1-S5. Temperature sub-grid structure coupled to the wind (gravity-wave polarisation).** (Kind (b), with derived p and rho re-computed.)
- *What:* GX21 adds nothing to T, so between nodes T is a straight line. That under-represents sharp inversions and thin stable sheets, which control Ri (R4) and the speed of sound in thin layers.
- For hydrostatic gravity waves, the T′ amplitude is tied to the wind amplitude, roughly |T′|/T ≈ (N/g)|u′|, in quadrature (90° phase) with u′ along the wave direction.
- Generate T′ from the same draw with a Hilbert transform in z and a fitted coherence factor (fit the coherence and the scale on BUFR residuals; do not assume pure waves). Then re-derive p and ρ from the new T with the existing `profiles/thermo` so the column stays hydrostatic.
- *Targets:* R1 for T, R4 (Ri realism at fine scale), R5 (inversion sharpness), and speed-of-sound fine structure.
- *Pass:* FR-0 T structure function within ±10 %; fine-scale Ri distribution vs raw-sonde truth within ±20 % in the share < 0.25; density stays within V6's 0.5 %.
- *Cost:* 3 h. *Risk:* medium. Fitted coherence may be low in the BL; then use T′ only above 2 km.

**R1-S6. Learned conditional super-resolution (generative 44 → 10 m).** (Kind (c); the largest option.)
- *What:* a small 1-D conditional generative model that maps a coarse 44-height member (plus lat, season, hour) to a 10 m profile of u, v and T whose coarse projection equals the input exactly. Candidates:
  - conditional flow matching, or a tiny score-based diffusion model;
  - a conditional VAE with a residual decoder.
- Enforce "zero delta at nodes" by predicting only residuals orthogonal to the interpolation basis. Train on BUFR + GRUAN ≤ 2021 pairs: raw profile and its coarsening.
- Related published work does super-resolution with diffusion models conditioned on IGRA radiosondes (Chakraborty et al. 2025), but horizontally. Vertical profile super-resolution with ML has also been shown for T and q (an OSTI/Wiley study). A vertical stochastic version for wind is new.
- *Targets:* all of R1, R1-S4, R1-S5 and the R4/R5 fine structure in one model. It can learn non-Gaussian sheet structure that fBm cannot.
- *When:* only if FR-0 still shows gaps after S2–S5. The parametric route is cheaper, explainable and already half-built.
- *Pass:* every FR-0 fine-scale metric inside its band on DEV; beats S2+S3+S4+S5 on at least two metrics with none worse.
- *Cost:* 6–12 GPU h, plus ONNX export work if shipped.
- *Risk:* memorising stations, and limited sonde coverage in the tropics and oceans. Use leave-station-out and lat-band checks.

**R1-S7. A NASA PSD enhancement as a reference baseline.** (Check only.)
- Implement the MSFC Jimsphere-PSD perturbation method (NTRS 20040034028): a spectral model of small-scale perturbations added to a low-resolution profile. Use it only as a *comparison bar* in FR-0. If our fit cannot beat a 2004 PSD method on structure functions, something is off.
- *Cost:* 1–2 h after reading the report.

**Recommendation for R1:** FR-0 → S2 → S3 → S4 → S1 (flight default, with R2-S1) → S5. Keep S6 in reserve.

---

### R2. Turbulence (Dryden / von Kármán) is not tied to the rest of the column

**What is wrong.**
1. *No band split with the grid or GX21.* Dryden synthesises its full variance on a 2 m path regardless of what the resolved profile and GX21 already carry. Below h_pbl this can double-count once GX21 is on. Gemini's playbook claims "+58 % variance double-count". That is a synthetic number, not evidence, but the mechanism is real and testable.
2. *Aloft intensity is not climatological.* The CAT term σ ∝ |dV/dz|·ℓ·(0.25 − Ri)/0.25 uses a fixed ℓ = 20 m and the coarse resolved shear. It is zero whenever the resolved Ri ≥ 0.25, which is most of the time at 500 m resolution. Real upper-air turbulence follows a lognormal EDR (ε^{1/3}) climatology that varies with altitude, region and season (Sharman & Frehlich; ECMWF's CAT work follows Sharman & Pearson 2017).
3. *Gaussian and stationary.* Real turbulence comes in patches (layers a few hundred metres thick, with long calm gaps). A Gaussian Dryden at one σ per height gives neither the calm gaps nor the strong patches.
4. *One length scale per profile* for von Kármán (G6), whereas L should change with height (BL vs free air).
5. *Discrete gust:* the start height is uniform over 0–12 km and the peak (3–15 m/s) is not conditioned on the member. Where the gust law is missing (`gust_mu=None` in the `tempest_arknet` paths), the peak is unconditioned.
6. *σw is 1.5–2× too strong over complex terrain* (DP9: pooled ratio 1.91 → 1.44 after the window fix; flat sites within ×1.2).

**Evidence.** IL-164 (Dryden right near the ground, inert aloft); DP9 rows 0gh / 0gl / 0fw / 0fx; the code read of `dryden.py` (fixed ℓ, uniform gust start, one L).

**Solutions.**

**R2-S1. A scale ledger: band-limit each layer of variance so nothing counts twice.** (Required before R1-S1 goes default.)
- *What:* define three disjoint scale bands per height:
  - resolved, λ > α·Δz(z), α ≈ 2–2.5;
  - GX21 sub-grid, from about 20 m up to α·Δz;
  - Dryden turbulence, below about 20 m and along the path.
- High-pass Dryden at the GX21 lower cutoff. For first-order Dryden, the analytic retained fraction is f = 1/(1 + L·k_c); von Kármán needs a small lookup table. Then check the total variance against BL truth: the ARM SGP lidar and profiler 2010–21 for 0–2 km, and IL-164-style balloon shear ratios.
- In the BL the existing default Dryden *already matches* balloon shear (IL-164: 1.08 / 1.12 / 0.88), so the cleanest ledger may be "GX21 off below h_pbl, Dryden unchanged". Test both versions.
- *Targets:* no double-counting; the R1-S1 default becomes safe.
- *Pass:* 0–1 km shear ratios at p50 / p90 / p99 within [0.9, 1.15] with GX21 + Dryden on; 5–18 km rule as in R1-S1.
- *Cost:* 2 h. *Risk:* low.

**R2-S2. EDR-based intensity aloft (replace the fixed-ℓ CAT term).** (Opt-in, then default if it passes.)
- *What:* draw ε^{1/3} per layer from a lognormal climatology by altitude band, lat band and season (published fits: Sharman & Pearson 2017; Kaluza et al. 2025, QJRMS; Nastrom & Eaton 1997 for 5–20 km over White Sands). Shift the lognormal mean with a member-based index, a simple GTG-like combination of:
  - resolved shear;
  - Ri;
  - |∇T| proxy via the lapse rate;
  - distance to the jet and tropopause;

  the same predictors as R1-S3.
- Convert to the Dryden/vK σ with the standard inertial-range relation σ ≈ c (ε L)^{1/3}, c ≈ 1. Use the probability-of-exceedance tables (MIL-F-8785C / AFFDL-TR-65-122 heritage) as a *cross-check* of the tail: the share of layers with σ above "moderate" and "severe" thresholds.
- *Targets:* R2.2 (aloft turbulence intensity realistic and member-conditioned) and the turbulence tail for loads.
- *Data:* published parameters, no download. Within the 50 GB I-series budget, an optional check against aircraft EDR (IAGOS / AMDAR EDR) was considered, but it is not needed for a first version.
- *Pass:* climatological share of ε^{1/3} > 0.1, 0.3 and 0.5 m^{2/3}/s by altitude band within a factor 1.5 of the published climatology; member-index rank correlation with the fine-scale shear residual (BUFR) > 0.2.
- *Cost:* 3 h. *Risk:* published fits are mostly NH mid-latitude cruise levels (8–13 km). Mark other bands "extrapolated".

**R2-S3. Patchy turbulence: a two-state layer process with bounded thickness.** (Opt-in.)
- *What:* wrap Dryden/vK in a spatial two-state Markov chain (calm / turbulent) along height. Fit the mean patch thickness (hundreds of metres), with a bounded tail (no 10 km pockets), and its probability from:
  - the raw-sonde Thorpe-scale method: overturns in the BUFR T profile detect turbulent layers directly from 1–2 s data. This is well-established and uses data we have;
  - or the member's Ri / EDR index.

  Inside a patch σ is raised and outside it is lowered, with total variance preserved. This gives realistic kurtosis.
- Gemini's playbook reports the Earth-GRAM "patchy" issue (pockets persisting over about 10 km, COSPAR 2022) and proposes a bounded CTMC. Treat it as an idea to test, not as a result.
- *Targets:* R2.3 (intermittency) and realistic load sequences: long calm stretches, then a hit.
- *Pass:* Thorpe-detected turbulent-layer fraction, thickness distribution (median and p90) and gap distribution within ±25 % of BUFR truth per band; σ kurtosis within ±0.5 of truth.
- *Cost:* 4–5 h, including the Thorpe analysis on BUFR. *Risk:* Thorpe sorting is noise-sensitive. Use the standard noise-threshold tests.

**R2-S4. Height-varying length scales with a smooth BL-to-free-air blend.**
- *What:* replace "one L per profile" (vK) and the MIL-F-8785C 1000–2000 ft discontinuity with a C¹ blend (tanh around 1–1.5 km, or around the member's h_pbl) from BL scales (L_w ≈ z, L_u from the MIL formula) to free-air values (L ≈ 533 m, 1750 ft, the classic vK value for high altitude). For vK, synthesise per segment with overlap-add.
- *Targets:* R2.4. Spectra are right at every height.
- *Pass:* per-height PSD slope and the integral scale of the synthesised field match the requested L(z) within ±10 % (self-check), and IL-164 BL shear ratios do not move by more than ±0.05.
- *Cost:* 2 h. *Risk:* low.

**R2-S5. A conditional discrete gust (1-cos) and wiring of the gust law.**
- *What:*
  - (i) In the `tempest_arknet` paths, wire `gust_mu` and `gust_beta`: the sample's own gust law where one exists (regional tool), else a climatological fit per lat band and season. Do not leave the uniform fallback silently.
  - (ii) Draw the gust start height from the patch/EDR layers (R2-S2/S3) instead of uniform over 0–12 km.
  - (iii) Set the amplitude from the local σ and the gust length d, using the NASA / MIL style V_m = σ·√(2(1 − e^{−d/L})) × (probability factor), and keep the existing Gumbel option.
- *Targets:* R2.5. Gusts happen where the air is turbulent and scale with it.
- *Pass:* the gust-peak distribution at 10 m vs ASOS 1-min peak gusts (asos1min, on disk, ≤ 2021 fit, DEV check) within ±15 % at p50 / p90; aloft, the share of gusts in Ri<0.25 or EDR-high layers > 70 %.
- *Cost:* 2–3 h. *Risk:* low.

**R2-S6. Terrain gate for σw.**
- *What:* DP9 showed the Lenschow σw form is within ×1.2 at flat sites and 1.5–2× too strong in complex terrain. Its scale cannot be fitted on Cloudnet (no Cloudnet ≤ 2021).
- (i) Fit a flat-site scale on the ARM SGP Doppler lidar vertical stare 2010–2021 (on disk; only 2024–26 is locked).
- (ii) Add a terrain-roughness gate (std_orog, or the slope of a DEM at the site) that lowers the CBL σw. Its form comes from published complex-terrain CBL work; its size stays a stated "uncertain" band until ≤ 2021 complex-terrain w truth exists.
- (iii) Keep the night and ocean gates (0fx).
- *Targets:* R2.6 and R3 (thermal w).
- *Pass:* SGP DEV 2022–23 lidar: ratio in [0.8, 1.25], Spearman > 0.5; complex-terrain sites stay flagged.
- *Cost:* 3 h. *Risk:* fitting one flat site generalises badly. That is why the terrain band stays a flag.

**R2-S7. Reynolds-stress coupling (u′w′ < 0) as the BL default after a check.**
- *What:* `uw_corr` exists (G6) but is off. In the surface layer the u′-w′ correlation is about −0.3 to −0.4 (Kaimal-Finnigan); it changes the load sequence (headwind gusts come with downdrafts).
- Check it on the ARM lidar (horizontal + vertical stare) or SWiFT/sodar data where both components exist. Then default it on in BL synthesis, tapering to 0 above h_pbl.
- *Pass:* the synthesised ρ_uw at 0.1–0.5 h_pbl within ±0.1 of the observed value.
- *Cost:* 1–2 h.

---

### R3. Vertical wind w is missing from every global path

**What is wrong.** `api.py:300,321` and `nearterm.py:131` set `w=None`, and `flight_sim_readers.py:70` fills zeros ("calm"). The resolved w head (`tempest/output/whead.py`, an Engression network conditioned on the whole sampled profile) and the thermals module exist but are not wired. Thermals are off (DP9 amplitude FAIL).

**Why it matters.**
- *Balloons:* the ascent rate (and so the timing and drift) changes by ±1–3 m/s in convection and over mountains.
- *Drones and gliders:* sink and lift budget.
- *Rockets:* small effect after rail exit, larger during slow phases (just off the rail, under the parachute, at apogee for low-energy rockets).
- *Landing:* descent time under the canopy depends on w.

**Solutions.** Gemini's W1–W6 list is the right family; this is the evidence-weighted version:

**R3-S1. CBL thermals, gated and terrain-scaled** (W1, with R2-S6).
- Wire `thermals.py` into the flight paths as opt-in, with the night gate (0fx PASS), the ocean gate, the flat-site scale from SGP lidar ≤ 2021 and the terrain flag.
- It needs sshf. D22 sshf exists for some boxes. Elsewhere, use a sensible-heat proxy from cos(SZA), the hours since sunrise and the BL lapse rate, fitted on the boxes where D22 sshf exists.
- Keep the module's skewed updraft/downdraft regime.
- *Pass:* SGP DEV: daytime σw(z/zi) profile within ±25 % of the lidar at 0.2–0.8 zi; night share of w* > 0 equal to 0 over land.

**R3-S2. Resolved w from the existing w head (`whead.py`)**, when its own check passes.
- It is already designed as a conditional head on the sampled profile (no generator retrain).
- Check its status and scores. If it was trained on ERA5 w (synoptic/mesoscale), its rms will be small (cm/s), and that is correct for resolved w. Wire it as opt-in.
- *Pass:* vs ERA5 w DEV CRPS beats climatology; cross-checked with the SGP profiler's hourly-mean w (sign agreement at > 0.3 m/s events).

**R3-S3. Mountain-wave w from linear theory** (W3).
- Use std_orog (or a DEM slope along the path), U and N of the member's low layers, Froude blocking (h_eff·min(1, U/(N·h_eff))), and the Scorer parameter ℓ² = N²/U² − U″/U to decide vertical propagation (ℓ above vs below the forcing wavenumber) or trapping.
- Cap the amplitude at wave-breaking saturation.
- *Targets:* lee-side w for sites near mountains (Vandenberg, White Sands, Spaceport America and others). These are the cases where balloon drift and drone performance fail most.
- *Data / pass:* BUFR ascent-rate anomalies ≤ 2021 at mountain-lee stations (the balloon rise-rate method: rise-rate residual ≈ w). Required: sign and rms within ×1.5 at mountain-lee stations, near 0 at flat stations.
- *Cost:* 4 h. *Risk:* medium. Linear theory overestimates in strongly non-linear flow. Cap and flag.

**R3-S4. Gravity-wave w from the member's own fine-scale T′ and wind′** (W4).
- When R1-S5 generates T′, the polarisation relations give w′ in quadrature (w′ ~ (ω̂/N²)(g/T)∂T′/∂t; in a single column the Hilbert-in-z approximation). No extra random numbers: w′ comes from the same draw, so u′, T′ and w′ are physically coupled.
- *Pass:* rise-rate residual spectra from BUFR above 3 km match the synthesised w′ spectrum within ±30 % rms.
- *Cost:* 2 h after R1-S5.

**R3-S5. Composition rule.** Combine the w sources by scale with no double counting, as in the R2-S1 ledger:
- w_total = w_resolved (S2) + w_mountain (S3, 5–50 km scales) + w_GW (S4, fine scale aloft) + w_turb (Dryden, sub-20 m) + w_thermal (S1, BL).
- Each source can be switched on or off, and each adds its own quality flag.

---

### R4. Members are too unstable aloft: the Ri<0.25 and superadiabatic excess

**Evidence.** Superadiabatic aloft 2.7 / 3.1 / 1.4 % vs 0.4 / 0.2 / 0.1 %. Ri<0.25 at 8.1 / 9.0 / 5.8 % vs 4.2 / 4.4 / 3.4 %, with the excess on the *shear* side (WEAKNESSES). RA22 / RA23g convective adjustment fixed the T side (2.39 → 0.94 %) with no score change. RA23d/e hinge passed the physics but failed the tail.

**Why it matters.** Statically unstable or Ri<0.25 layers at 500 m depth are short-lived in nature: they overturn and mix within minutes. Members carry about twice as many. Turbulence models keyed to Ri (R2-S2/S3, the CAT term) would then put turbulence in the wrong places and too often. Rocket loads and drone stability see artificial shear-plus-instability combinations.

**Solutions.**

**R4-S1. Rank-preserving projection (keeps the marginals).**
- *What:* instead of adjusting values, which narrows spread and costs the tails (the lesson), reorder which member gets which value at each height. That is the Schaake shuffle, which exists as `tempest/calibrate/shuffle.py` with blended ranks, w<1, from IL-161.
- The templates come from **real balloon soundings** (IGRA ≤ 2021 at 44 heights, `data/igra_heights`, the same lat band / season / hour, analog-selected on the member set's mean state) instead of ERA5 targets. The regional tool's templates come from ERA5 targets, and ERA5 shares the members' smoothness.
- Every height's marginal stays *exactly* as calibrated, so node CRPS, cov90 and twCRPS are unchanged by construction. Only the joint structure changes. A balloon template carries real Ri, inversion, turning and tropopause structure into the reordered members.
- *Targets:* R4, R5, R6 and R7 at once. This is the highest-leverage zero-score-cost option in this file.
- *Caveats:*
  - (i) The shuffle replaces the network's state-dependent dependence with the template's; the blended-rank form (w ≈ 0.5–0.8) keeps some of both. Tune w on FR-0.
  - (ii) Do the shuffle *jointly* over all 4 variables × 44 heights from the same template sounding, so u-v-T-RH consistency comes from one real column.
  - (iii) Template coverage is thin over oceans and in the tropics. Fall back to the nearest IGRA band, then to the current behaviour, and flag which one was used.
  - (iv) n templates are needed for n members. For n > the analog pool, use the ECC-T style (repeat templates with random time shifts).
- *Pass:* node CRPS identical (hard check: bit-for-bit marginals); FR-0 Ri<0.25 share, superadiabatic share, turning, inversion share and 4 km lag correlations all move at least halfway to truth; energy score and variogram score not worse by more than seed noise.
- *Cost:* 3–4 h (template index by lat/season/hour; analog pick; wiring as opt-in `realism="balloon_ranks"`). *Risk:* low for scores, medium for realism (analog quality).

**R4-S2. The shear-side Ri fix, done as a member-wise "KH relaxation".**
- *What:* in layers where the member's resolved Ri < 0.25 *and* the layer is thicker than truth supports, do what nature does: mix momentum over the layer until Ri = 0.25 (a Kelvin-Helmholtz adjustment, as in mixing schemes). Conserve the layer-mean wind, and move the removed shear energy into the R1/R2 fine scales (more sub-grid shear and turbulence in that layer).
- Total "shear energy" is then conserved, only re-scaled: the coarse shear tail goes down, the fine-scale shear and turbulence go up where the KH billows would be. That addresses the lesson: the tail is not narrowed, it is moved to the scale where it physically lives.
- *Targets:* the shear-side Ri excess, and it links R4 to R1/R2 correctly.
- *Pass:* coarse Ri<0.25 share within ±1 point of truth; fine-scale shear p99 (after R1) not lower than before; node wind CRPS within ±0.2 % (this fix changes values, so it is kind (a) only approximately).
- *Cost:* 2–3 h. *Risk:* medium. Test as opt-in.

**R4-S3. Make RA22 / RA23g (T side) and RA28 (turning) a named "single-member realism" option.**
- They are already score-neutral (WEAKNESSES lines 160–161, 176). Package them as `realism="physics"` (opt-in) for users who fly *one* or a few members (deterministic simulations, visualisation, HIL tests), where member realism matters more than ensemble calibration.
- *Pass:* the existing RA28 / RA22 numbers reproduced, node CRPS neutral.
- *Cost:* 1 h (wiring only).

**R4-S4. Train-time fix (kind (c), later): targets with real stability structure.**
- Fine-tune the generator or a small residual head on IGRA / BUFR-derived 44-height targets, where Ri and N² come from balloons rather than ERA5. Planned items such as G1/BR15 (site head with a stop-gradient) and the AV-series balloon maps are the existing doors for balloon targets.
- *When:* only if R4-S1/S2 leave a gap the card can measure.

---

### R5. Inversions, the boundary layer and near-ground structure are too smooth

**Evidence.**
- Night inversions 6.4 vs 11.9 %.
- Day superadiabatic 19 vs 34.9 % (here the members have *too few*).
- Curvature below 300 m: 3.65 vs 4.81.
- Turning 10 m → 1 km: +5.6° vs +20.9° (NH).
- The A4 0–1 / 1–5 km seam: 0.56 vs 0.66.
- The 0–1 km balloon gap (T50 / T56 / T58; G1 = BR15 planned).
- A9: Mode F near-surface tails over-forecast by 1.6×.

**Why it matters.** Launch-pad conditions decide go/no-go: ground wind, low-level shear, LLJ. The 0–1 km layer is where small rockets and drones spend most of their flight and where rail-exit stability is decided. The nocturnal LLJ (a speed max of 10–25 m/s at 200–800 m above a calm surface) is a classic hazard. It is resolvable on our grid (100–750 m nodes) but smoothed in the members.

**Solutions.**

**R5-S1. Balloon-rank reorder (R4-S1) restricted to 0–2 km.** It gives realistic inversions, turning and LLJ shape with the marginals untouched. Cheapest first step.

**R5-S2. Departure rotation (RA28) as the BL default inside flight paths.** It fixes turning (+3.3 → +19.3°) at neutral score. In flight paths only, with the API tables untouched.

**R5-S3. Physically-shaped surface-layer interpolation (10–100 m).**
- Replace linear interpolation between 10, 50 and 100 m with Monin-Obukhov-shaped profiles: log-linear wind, with stability from the member's 10–100 m lapse rate (bulk Richardson). The fitted curve passes through the nodes exactly (kind (b)).
- Real surface-layer wind is logarithmic, so linear interpolation underestimates shear just above the ground and overestimates it near 50–100 m. This matters for rail exit at 2–20 m height.
- *Pass:* compare with the SWiFT 200 m tower / A2e sodar (on disk; check the date windows ≤ 2021 for the fit). The 10–50 m shear distribution ratio must be within [0.9, 1.1].
- *Cost:* 1–2 h.

**R5-S4. Make the 0–1 km site head (G1 / BR15) the path for near-ground truth.** This is already planned (MODEF_IDEAS step 5; BR15 needs D26). The G1-specific pass rule I suggested earlier, *0–1 km BSS ≥ 0 without grid cost > 1 %*, should be written into the plan before the run.

**R5-S5. An LLJ realism check and, if needed, an LLJ shape term.**
- Add the FR-0 LLJ metric (Bonner-Whiteman criteria: a max ≥ 10–12 m/s below 1–1.5 km with a ≥ 5–6 m/s drop above). The SGP profiler 1998–2019 gives a superb LLJ climatology at a classic LLJ site.
- If the members have too few or too weak LLJs, R5-S1 is the first lever. Next comes a conditional LLJ "shape template" added at night under the right conditions (the inertial-oscillation phase from hours since sunset, the surface inversion strength). It keeps the marginals through the reorder.
- *Cost:* 1 h for the check; 3 h for a shape term.

---

### R6. Wrong coupling across heights and variables

**Evidence.**
- 4 km lag correlation: T 0.37 vs 0.26 (too coherent), u 0.59 vs 0.70 (too incoherent).
- The A3 T coupling aloft.
- The A4 seam (0.56 vs 0.66; GX22j failed).
- Skew has the wrong sign at 16 km.
- The tropical seesaw is missing (+0.02 vs −0.62).
- B1: v is over-confident.

**Why it matters.** Path-integrated loads and drift depend on how the wind at 2 km and at 6 km move together. Too little u coherence under-states drift extremes, because errors cancel along the path. Too much T coherence over-states the density-altitude extremes that affect apogee.

**Solutions.**
- **R6-S1. Balloon-rank reorder (R4-S1)** with all variables jointly. It directly imposes real cross-height and cross-variable dependence and fixes the seesaw (tropical templates carry it).
- **R6-S2. A Gaussian-copula correction toward the balloon correlation matrix.**
  - *What:* in normal-score space per height, estimate the member correlation matrix C_m and the balloon correlation matrix C_b (IGRA ≤ 2021, same lat band and season). Apply the linear map C_b^{1/2} C_m^{−1/2} to each member's normal scores, then map back through each height's own marginal.
  - That preserves the marginals (rank to normal to rank) and gives exactly the balloon correlations.
  - It is smoother than a shuffle (no template noise) but carries only second-order (Gaussian) dependence: no sharp inversions. A natural pair with R4-S1: copula for the correlations, shuffle when sharp structure is wanted.
  - *Pass:* FR-0 lag correlations within ±0.05 of truth; node scores identical.
  - *Cost:* 2 h.
- **R6-S3. In Mode F, make D1 coupled draws the default.** Shear CRPS improved by 1.5–11.8 % for a +0.04 % marginal cost (0lm). It is absent from FINAL_COMBINATION.md and FREEZE_CHECKLIST_DRAFT.md. Propose it for the freeze list, since the freeze is paused for audit. Then D2 (AD-1 vertical head) as planned.
- **R6-S4. Skew at 16 km.** The sign error suggests the stratospheric T or wind marginal comes from a symmetric family where the truth is skewed. That is a marginal (calibration) fix: SHASH or EGPD-tail skew per height, as in the blueprint "SHASH skew" idea. It is an ordinary scored change and goes through the normal gate, not as realism.

---

### R7. Tropopause, jet and stratospheric structure

**Evidence.**
- Tropopause +228 m high on average; +1150 m for 5–9 km tropopauses (folds and low tropopauses missing).
- Jet p90 53.8 vs 56.1.
- A5: the speed tail leans at 12–18 km.
- The tropical seesaw (R6).
- Fine-scale shear is strongest just above the tropopause (R1-S3 physics).

**Why it matters.** Max-q for most sounding rockets falls at 8–14 km, i.e. right at the jet and tropopause. A tropopause 1 km too high puts the strongest shear in the wrong place relative to max-q, and missing folds remove the most extreme shear and turbulence cases (fold-related CAT).

**Solutions.**
- **R7-S1. Balloon-rank reorder (R4-S1).** Templates carry real tropopause height, sharpness and double tropopauses. First lever again.
- **R7-S2. Tropopause-relative coordinates for the realism fixes.** Fit and apply R1-S3 (sub-grid amplitude) and R2-S2 (EDR) in *tropopause-relative* height, z − z_trop, using each member's own WMO lapse-rate tropopause. That sharpens the fine structure where it belongs even if the coarse tropopause stays slightly high.
- **R7-S3. Planned items RA26 / RA64 / RA66** (tropopause anchor, folds). E4 "tropopause anchor for 9–18 km" in *Beat Earth-GRAM.md* is the same idea. Keep them in the scored queue; they change marginals.
- **R7-S4. A jet-core shape check.** Add jet core speed, height and depth to FR-0. If the cores are too shallow and broad (a typical smoothing signature), the reorder fixes the shape; a scored fix for the speed level belongs to A5.

---

### R8. One frozen column for the whole flight (time evolution)

**What is wrong.** Each simulated flight uses one column at one time. A rocket reaches 18 km in 1–2 min (fine). A balloon takes about 1.5–2 h to burst at 25–35 km. Drones and HAPS fly for hours. Recovery under a parachute takes 5–30 min.

**What exists.** `coherence.py`: an hourly Gaussian copula from ERA5 lag correlations with a nugget and shear-tercile regimes (C3). Mode F hourly leads.

**Solutions.**
- **R8-S1. Time-sliced profiles along the flight.** For flights longer than about 10 min, give the simulator a 4-D object (z, t): consecutive hourly members from the coherence copula, linearly interpolated in time, with the fine scales (GX21, turbulence) evolved by an Ornstein-Uhlenbeck process. Its decorrelation time comes from the SGP profiler: fine-scale wind decorrelates in tens of minutes, mesoscale in hours.
  - *Pass:* SGP profiler 1998–2019 lag-autocorrelation of fine-scale wind residuals at 15, 30, 60 and 120 min, within ±0.1 per band.
  - *Cost:* 3–4 h.
- **R8-S2. A diurnal BL inside a long flight.** Balloon launches near sunrise or sunset cross a BL transition. Tie the thermals and turbulence σ (R3-S1, R2) to local solar time *along the flight*, not at launch.
- **R8-S3. Observation conditioning for the day of launch** (C7 localisation, locked and untested on balloons). Keep it locked, but add it to FR-0's list so the localisation is tested on realism metrics, not only on CRPS, when it is unlocked.

---

### R9. Horizontal variability along the trajectory (4D correlation)

**What is wrong.** Rockets fly 10–100 km downrange, balloons drift 50–300 km, and the column is the same everywhere. Ensemble spread along the path is therefore perfectly correlated, which over-states some dispersions (all errors in phase) and under-states others (no spatial gust structure).

**What exists.** H9 / H9b / H9c CorrTraj is planned. Gemini's 4D playbook compares engines; its timings are synthetic. Earth-GRAM's correlation along the trajectory is the external reference.

**Solutions.**
- **R9-S1. An altitude-dependent horizontal correlation length, exact Cholesky for short paths.** A non-stationary Matérn-3/2 covariance (Paciorek-Schervish form) with L_h(z) ≈ 15–30 km in the BL, 60–150 km in the troposphere and 200–450 km in the stratosphere (to be fitted, not assumed: ERA5 ≤ 2021 increments; the NEXRAD VAD/NVW pairs on disk for the BL). Exact Cholesky for N ≤ about 500 path points, a nearest-neighbour Vecchia approximation beyond that.
- **R9-S2. Apply it only to the member's departure from the ensemble mean** (the RA28 idea in 4D). The mean stays a smooth field; the spread decorrelates along the path.
- **R9-S3. Fine scales are independent beyond a few km.** GX21 and turbulence draws re-seed when the path has moved more than about 2·L_turb horizontally. Cheap and physically right.
- *Pass:* ERA5 ≤ 2021 pairwise increment correlations vs separation within ±0.05 per band; NEXRAD/NVW BL check.
- *Cost:* 4–6 h (H9c scope).

---

### R10. Tails and rare-event loads are hard to sample

**What is wrong.** Structural design wants the 1-in-100 to 1-in-1000 load cases. With n = 100–1000 members, the max-q shear tail is sampled only a few times, and those are not specifically the worst combinations (strong jet + shear layer + turbulence patch at max-q).

**Evidence.**
- A9: Mode F near-surface tails 1.6× over-forecast (the opposite problem at the bottom).
- A5: the 12–18 km tail lean.
- IL-103: 0–1 km p99 shear 68 vs 100.

**Solutions.**
- **R10-S1. Importance sampling on a load proxy.** Re-weight or over-sample members by a vehicle-agnostic load proxy (FR-0 metric 9: ρV²·|ΔV/Δz| over 8–14 km). Draw more members where the proxy is high, and report weights so estimates stay unbiased. It works with the existing Sobol batch (`engine.sample_sobol_batch`): tilt the latent normal draws toward the proxy's gradient direction (a shift of the Gaussian latent, with exact likelihood-ratio weights).
  - *Pass:* the weighted proxy distribution matches the unweighted large-n reference (n = 20 000) at p99 within its CI, with 10× fewer samples.
  - *Cost:* 3 h.
- **R10-S2. "Design-envelope" members.** As NASA design practice does with synthetic profiles: build named envelope members (p95 / p99 shear buildup at each layer depth, plus a 1-cos gust at the worst height) from FR-0 statistics *of real balloon data*. Give them alongside the Monte Carlo set, clearly labelled as design cases, not forecasts.
- **R10-S3. Fix the near-surface tail over-forecast (A9) in Mode F as a scored item**, not as realism. It is a calibration problem.

---

### R11. The seam above 18 km

**What is wrong.** Above 18 km the API gives climatology knots, flagged as not model output. A member's T and wind at 17.5 km have no link to its values at 19 km, so the profile can jump at 18 km. A rocket going above 18 km (most sounding rockets) or a balloon going to 30 km sees an artificial discontinuity in shear and density gradient right at the handover.

**Solutions.**
- **R11-S1. Blend the member anomaly into the climatology with a decaying correlation.** Carry the member's 15–18 km anomaly upward with an e-folding of about 3–5 km toward the climatological mean (fit the decay from IGRA / GRUAN ≤ 2021 above 18 km). Then add sub-grid structure (R1 band 10–18 km, extended). That removes the step and keeps the "climatology above" contract.
- **R11-S2. The strat_ext path** (`tempest/output/strat_ext.py`, scripts/global/strat_ext.py) is the scored route. Keep it in its own queue.
- *Pass:* the distribution of |ΔV| and |ΔT| over 17.5 → 18.5 km matches the IGRA ≤ 2021 distribution for the same Δz within ±15 %.
- *Cost:* 2 h.

---

### R12. Thermodynamic and moisture realism for flight

**What is wrong / unknown.**
- RH realism matters for icing (drones, aircraft), cloud penetration (optical sensors) and the density correction (small).
- The members' RH vertical structure is untested on the card: dry layers, saturated layers, sharp hygropause near the tropopause.
- `rocketry.cloud_proxies` gives LCL and freezing-level flags only.

**Solutions.**
- **R12-S1. Add RH structure metrics to FR-0:** the share of layers with RH > 95 % (saturated), sharp dry layers (an RH drop > 30 % in 250 m) and freezing-level height. Truth: BUFR (RS41 RH is good).
- **R12-S2. Balloon-rank reorder (R4-S1)** fixes RH layering jointly with T.
- **R12-S3. A thermodynamic consistency check per member:** after any realism transform, recompute p and ρ (thermo), check hydrostatic balance within 0.1 %, and check the supersaturation cap (RH ≤ 100 % over water, with ice above the freezing level handled per the module's convention). A hard assert in the transform code.

---

### R13. Double counting and composition across options

**What is wrong.** Many opt-ins exist across two packages: GX21, Dryden on/off, Dryden fixes, Dryden modelling (IL-135), von Kármán, uw_corr, thermals, spread_scale, D1 coupling, chain_chi and so on. Nothing states which combinations are valid. Examples:
- `api(..., subgrid=True)` followed by the flight engine's default Dryden double-counts below about 1 km (R2-S1).
- The engine turns Dryden on by default, but `tempest_arknet` users who integrate the profile directly get no turbulence at all.

**Solutions.**
- **R13-S1. One "flight realism profile" switch** with three named settings, documented in the README and the trust line:
  - `"tables"`: today's API output, scored, smooth;
  - `"flight"`: the validated realism stack; sub-grid + band-limited turbulence + w + balloon-rank reorder once each passes FR-0;
  - `"physics"`: single-member physics fixes, RA22 / RA28 / KH.

  Each setting sets the low-level options consistently and adds its quality flags. Tests assert that `"tables"` is bit-for-bit today's output.
- **R13-S2. A composition self-check:** an assert in the engine that warns when the input profile already has `subgrid-wind-gx21` in its quality flags and Dryden is not band-limited.
- *Cost:* 2 h, plus tests. It changes interfaces only (opt-in).

---

### R14. Validation of flight realism against flights themselves

**What is wrong.** Only three in-domain flights with apogee records exist, and their vehicle error is 2–4× the atmospheric error (FlightSIM notes, I1–I5). They cannot show a realism gain. The atmosphere-side truths (balloons, profilers, lidar) are the real test, so FR-0 matters.

**Solutions.**
- **R14-S1. Balloon flights as "flights".** A radiosonde *is* a flight with a known vehicle model (a free balloon rising at about 5 m/s). Simulate each DEV 2022–23 IGRA/BUFR balloon's ascent through our members (rise rate from the balloon model + w; drift from u and v) and score:
  - burst-point drift distance and direction (CRPS of the 2-D landing point; energy score);
  - time to 10 km.

  This is a vehicle-level test with thousands of flights per year and an exactly known vehicle, and it tests R1 (shear integrated along the drift), R3 (w via the rise rate), R8 (time evolution) and R9 (horizontal) together.
  - *Data:* IGRA / BUFR positions (BUFR has the lat/lon drift; GRUAN too).
  - *Cost:* 4–6 h. It is the single best end-to-end check after FR-0.
- **R14-S2. The SGP profiler / lidar as "virtual drone hover"**: time series of wind at fixed heights, compared with R8's time-sliced members. Gust and turbulence statistics over 10 min windows.

---

### R15. Mode F (forecast) specifics for flight realism

**What is wrong.** At long lead (8–16 d) there is no hard relaxation to climatology, so member *structure* can drift away from both forecast and climatology. GEFS spread conditioning gave under 0.1 % (0l7). Joint structure is static or independent at lead.

**Solutions** (mostly planned; listed to keep the inventory complete):
- **R15-S1.** A1 (bounded lead basis) and A2 (AsympDK head), already planned, make the far-lead *marginals* relax correctly.
- **R15-S2.** Use climatological balloon-rank templates (R4-S1) *increasingly with lead*: blend w from the forecast-error template (M4 ECC was −2.5 % variogram score vs the Schaake template, growing with lead) at short lead toward balloon climatology templates at 10–16 d. Structure then relaxes to real climatological structure exactly where the marginals do.
- **R15-S3.** D1 coupled default (R6-S3) and D4 cross-lead coherence (low priority in the plan). For long-duration flights (R8), cross-lead coherence becomes important, so D4 deserves a priority bump if balloon and HAPS users matter.

---

### R16. Things that are fine (checked) and should not be "fixed"

- **Density and pressure consistency:** V6 within 0.5 % of balloons. Derived from each row.
- **Near-ground shear with default Dryden:** IL-164 balloon-like (1.08 / 1.12 / 0.88), which is why R2-S1 must protect it.
- **The plumbing of the flight simulator:** reproduced to 0.01 point; signs right (FlightSIM notes §12).
- **Per-height calibration:** do not trade it for realism. Every fix above is designed to keep it.

---

## 3. Recommended order of work

Effort is CPU-hours unless stated. All steps are read-only or opt-in until each passes. Each step is logged as a MASTER_PLAN row with its pass rule written before the run.

| # | Step | Issues | Kind | Effort | Why this order |
|---|---|---|---|---|---|
| 1 | FR-0 scorecard + baseline (3 seeds) + coarsened-BUFR reference | all | read-only | 2 h | Nothing else can be judged without it |
| 2 | R4-S1 balloon-rank reorder (joint, blended w, analog IGRA ≤ 2021) | R4 R5 R6 R7 R12 R15 | (a) marginals exact | 3–4 h | One change targets five issues at zero node-score cost |
| 3 | R6-S2 copula correlation map (compare with / combine with step 2) | R6 | (a) | 2 h | Cheap alternative or partner for step 2 |
| 4 | R1-S2 refit GX21 on raw BUFR + GRUAN (noise floor, two slopes) | R1 | (b) | 3–5 h | Sub-grid realism at 25–100 m |
| 5 | R1-S3 conditional amplitude (+ R7-S2 tropopause-relative) | R1 R7 | (b) | 3–4 h | Puts the shear where it belongs |
| 6 | R1-S4 rotary u-v draws | R1 R6 | (b) | 2 h | Direction realism |
| 7 | R2-S1 scale ledger, then R1-S1 GX21 on in flight paths | R1 R2 R13 | (b) | 2–3 h | Makes the flight default safe |
| 8 | R13-S1 / S2 `"tables" / "flight" / "physics"` switch + composition assert | R13 | interface | 2 h | Locks in what passed |
| 9 | R2-S2 EDR intensity aloft, R2-S3 patchiness (Thorpe on BUFR), R2-S4 L(z) | R2 | opt-in | 8–10 h | Turbulence realism aloft |
| 10 | R14-S1 balloon flights as flights (end-to-end) | R1 R3 R8 R9 | read-only | 4–6 h | First vehicle-level realism verdict |
| 11 | R1-S5 T sub-grid, then R3-S4 GW w; R3-S1 thermals (+ R2-S6 SGP scale); R3-S3 mountain waves | R1 R3 R4 R5 | opt-in | 10–12 h | w and T fine structure |
| 12 | R5-S3 MOST surface-layer interpolation; R5-S5 LLJ check / shape | R5 | (b) | 3–5 h | Pad and rail-exit realism |
| 13 | R11-S1 18 km seam blend | R11 | (b) | 2 h | Higher-flying vehicles |
| 14 | R8-S1 time-sliced flights; R9 H9c 4D correlation | R8 R9 | opt-in | 7–10 h | Long flights, downrange |
| 15 | R10-S1 importance sampling; R10-S2 design-envelope members | R10 | opt-in | 4–5 h | Rare loads |
| 16 | R1-S6 learned super-resolution (only if gaps remain) | R1 R4 R5 | (c) | 6–12 GPU h | Last resort; most expensive |

Scored items in the normal queue (not realism opt-ins): R6-S3 D1 coupled default (freeze list, after the user's go), R6-S4 skew, R7-S3 RA26 / RA64 / RA66, R10-S3 A9, R15-S1 A1 / A2, R5-S4 G1 / BR15.

**What not to do (from the ledger):**
- Do not add realism by a training loss on ERA5 targets (RA24 null; IL-151 neutral; "losses can't add information the targets lack").
- Do not narrow spread to remove unphysical layers (RA23d/e tail FAIL). Move the energy to the right scale instead (R4-S2) or reorder (R4-S1).
- Do not judge realism on the three apogee flights (I4).

---

## 4. Data and locks

Everything needed is on disk. No downloads are required for steps 1–15.

| Data | Use | Window rule |
|---|---|---|
| IGRA at 44 heights (`data/igra_heights`, 987 stations) | FR-0 coarse truth; R4-S1 templates; R6-S2 C_b; R11 | fit ≤ 2021, check DEV 2022–23; drop holdout stations |
| D11 NCEI 1–2 s BUFR (trial, seasonal 2020–21, 2017–19) | FR-0 fine truth; R1-S2/S3/S5; R2-S3 Thorpe; R3-S3 rise rate | ≤ 2021 only (that is all we have); hold the 2020–21 seasonal set out of the fits as the check; drop holdout stations |
| GRUAN RS41 2017–21 | R1-S2 refit; rotary check | ≤ 2021 fit; DEV check only if 2022–23 GRUAN is on disk, else leave-station-out |
| ARM SGP 915 MHz profiler 1998–2019 | R5-S5 LLJ; R8-S1 decorrelation; R3-S2 cross-check | fit ≤ 2021 |
| ARM SGP Doppler lidar 2010–2021 | R2-S1 BL variance; R2-S6 σw scale; R2-S7 u′w′ | **2024–26 files locked** (`data/raw/locked_2024_26`); use ≤ 2021 fit, 2022–23 DEV |
| Cloudnet 2022–23 (14 sites) | DEV check of σw only (no fit: no ≤ 2021) | DEV only |
| asos1min | R2-S5 gust peaks | fit ≤ 2021 |
| SWiFT / A2e sodars | R5-S3 surface layer | check the date windows before use |
| NEXRAD NVW, ERA5 increments | R9 horizontal correlation | fit ≤ 2021 |
| D22 sshf | R3-S1 thermals | as in DP9 |

Standing locks honoured: DEV 2022–23 only; fitting ≤ 2021; no 2024–26 scoring; no holdout stations; no downloads, commits or freeze changes without the user's OK; freeze paused for audit (the D1 default goes on the freeze list as a proposal only).

---

## 5. Sources

Literature found by web search, 2026-12-11. These are abstracts and summaries only; read the full texts before fixing numbers.
- Adelfang et al., *Simulation of small-scale wind perturbations for launch vehicle design from Jimsphere PSD*, NASA/MSFC. [NTRS 20040034028](https://ntrs.nasa.gov/citations/20040034028) ([PDF](https://ntrs.nasa.gov/api/citations/20040034028/downloads/20040034028.pdf))
- Space Shuttle gust/loads method (high-pass-filtered Jimsphere profiles). [NTRS 19810012137](https://ntrs.nasa.gov/citations/19810012137)
- Small-scale vertical wind spectra for space flight and ballistics. [NTRS 19810031871](https://ntrs.nasa.gov/citations/19810031871)
- Day-of-launch Jimsphere steering and shear loads. [NTRS 20050092294](https://ntrs.nasa.gov/api/citations/20050092294/downloads/20050092294.pdf)
- Shuttle sensitivity study: synthetic scalar profile inadequate, vector wind model. [NTRS 19820012362](https://ntrs.nasa.gov/api/citations/19820012362/downloads/19820012362.pdf)
- NASA discrete gust model (MSFC), gust magnitude vs half-wavelength and probability. [NTRS 20080014847](https://ntrs.nasa.gov/api/citations/20080014847/downloads/20080014847.pdf)
- Pritchard et al., AFFDL-TR-65-122, spectral and exceedance-probability turbulence models by altitude. [DTIC AD0483258](https://apps.dtic.mil/sti/pdfs/AD0483258.pdf)
- Saturated gravity-wave spectrum (m⁻³) and radiosonde tests:
  - [Ann. Geophys. 35, 107 (2017)](https://angeo.copernicus.org/articles/35/107/2017/angeo-35-107-2017.pdf);
  - [Ann. Geophys. 24, 1801 (2006)](https://angeo.copernicus.org/articles/24/1801/2006/angeo-24-1801-2006.pdf) (observed amplitudes far above the saturated prediction, so fit, do not assume);
  - [NTRS 19870001034](https://ntrs.nasa.gov/api/citations/19870001034/downloads/19870001034.pdf);
  - [Tsuda et al. 1989 (ADS)](https://ui.adsabs.harvard.edu/abs/1989maph...27..461T/abstract);
  - [AMT 4, 1627 (2011)](https://amt.copernicus.org/articles/4/1627/2011/amt-4-1627-2011.pdf);
  - [OSTI 81657](https://www.osti.gov/biblio/81657).
- EDR climatology, lognormal ε^{1/3}:
  - [Sharman & Frehlich, EMS2010-379](https://meetingorganizer.copernicus.org/EMS2010/EMS2010-379.pdf);
  - [ECMWF CAT index in IFS](https://www.ecmwf.int/sites/default/files/elibrary/2021/19870-experimenting-clean-air-turbulence-cat-index-ifs.pdf);
  - [ECMWF forecasting CAT](https://www.ecmwf.int/sites/default/files/elibrary/2021/20117-forecasting-clear-air-turbulence.pdf);
  - [Kim et al., AMT 13, 1373 (2020)](https://amt.copernicus.org/articles/13/1373/2020/amt-13-1373-2020.pdf);
  - [Kaluza et al. 2025, QJRMS](https://centaur.reading.ac.uk/127381/1/Quart%20J%20Royal%20Meteoro%20Soc%20-%202025%20-%20Kaluza%20-%20Climatology%20of%20upper%E2%80%90tropospheric%20turbulence%20Capabilities%20and%20limitations%20of.pdf);
  - [Frehlich et al., JAMC 2010](https://downloads.psl.noaa.gov/BLO/Air-Sea/JAGTurb/frelich_clim2010jamc2196%252E1.pdf).
- Generative super-resolution conditioned on radiosondes: [Chakraborty et al. 2025, arXiv:2506.22780](https://arxiv.org/abs/2506.22780v2); vertical profile ML enhancement of T and q: [OSTI 2518977](https://www.osti.gov/pages/servlets/purl/2518977).
- Gemini idea files in `Downloads/Gemini-Review-IdeasExpirments/` (4d_dryden_w_integration_playbook, frontier_4d_turb_is, frontier_blueprint, next_level, modef_branched). Their designs informed R2-S1/S3, R3 and R9. **Their numbers are synthetic and are not used as evidence anywhere in this file.**

Repo evidence:
- WEAKNESSES §2 and lines 160–176;
- `Downloads/final_problems.md` (2026-12-10);
- MASTER_PLAN rows 0el / 0eo / 0es (GX21), 0gh / 0gl / 0fw / 0fx (DP9), 0lm (D1), T50 / T56 / T58, 0bw;
- AUTOPILOT IL-103 / IL-164;
- FlightSIM notes §12;
- MODEF_IDEAS_2026-12-11;
- code: `tempest_arknet/subgrid.py`, `tempest_weather/flight/dryden.py`, `engine.py:292-311`, `api.py:300,321,336`, `nearterm.py:131`, `flight_sim_readers.py:70`, `tempest/calibrate/shuffle.py`, `tempest/output/whead.py`, `tempest/output/thermals.py`.
