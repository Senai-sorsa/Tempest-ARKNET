# Tempest rebuild: 0–80 km, and every Earth-GRAM advantage closed (written 2026-12-01)

**User frame (2026-12-01).** The balloon strat extension (strat_v1) is not pursued. The model is rebuilt **later** to reach 80 km. "Beat Earth-GRAM" means removing **every** advantage Earth-GRAM still has, not only winning CRPS at 0–18 km. This plan lists those advantages, the measured gaps, and the stages, data, gates and SU budget that close them. **No work starts from this document unasked.** Nothing here changes the current tools (bundle_v3, modeF_v1, tempest_arknet).

**Versions and order of work (user, 2026-12-01).** The current system (regional models + `models/global/bundle_v3`) is **Tempest 1.001 "Initial Tempest"** (`tempest_arknet.MODEL_VERSION`). Post-hoc improvements that pass the local bench ship as 1.00x point releases. The rebuild is **Tempest 2**: 0–80 km, closing every Earth-GRAM advantage, and **not worse than 1.001 in any check** (better or tied). Earth-GRAM **2016 is the latest release** (newer guides exist, no newer software), so it is the baseline throughout.

> **Target redefined (user, 2026-12-01, later the same day): Earth-GRAM 2026.**
> - The bar is GRAM 2016 run for real, **plus every documented 2016→2026 upgrade, credited at its published value** (best case for GRAM).
> - Those upgrades: MERRA-2, NRLMSIS 2.1 + NO, middle-atmosphere perturbation scale, variable γ, Ballistic/Earth Correlator, GFS ingest, RRA 2019 incl. Brownsville.
> - "Beat" = feature parity (MASTER_PLAN §1.1a) **and** beating its documented open limits OPEN-01..14 (§1.1b).
> - Wherever this plan says "Earth-GRAM 2016" as the bar below, read "GRAM 2016 run + 2026 upgrades credited". **MASTER_PLAN §1.1 governs.** **Solutions are fine-tuned and hard-set on the local bench (laptop, 0 SU; `docs/results/REBUILD_LOCAL_EXPERIMENTS.md`) before any cluster trial**; a cluster trial only confirms a fixed recipe, it does not search.

How to read the numbers: every number below is measured in this repo (sources in §1). Every proposed gain is a **hypothesis** with a test and a gate fixed before the test runs (same verdict rules as GLOBAL_PLAN: gain beyond seed spread, no band worse, shape rule).

---

## 1. Where we stand (0–18 km, 704 IGRA cases, 44 stations, 2024–25, site elevation on)

Sources: `docs/results/GLOBAL_EARTHGRAM_COMPARISON.md` §7, `docs/results/global_gram_elev/`, `docs/results/GLOBAL_STRAT_EXT.md`, `docs/results/GLOBAL_MODEF.md`, and the 2026-12-01 scratch analyses (variogram, recalibration, derived quantities, tails, blend; numbers copied here because scratch is not durable).

### 1.1 Already better than Earth-GRAM 2016 (NCEP)

| Check | Tempest | GRAM | Verdict |
|---|---|---|---|
| CRPS u / v / T (all heights) | 4.448 / 4.342 / 2.054 | 4.504 / 4.425 / 2.196 | 7 var×band cells better, 5 tied, 0 worse |
| Stations where Tempest wins | 37 of 44 | | |
| cov90 T | 0.836 | 0.795 | better (both under 0.90) |
| Wind speed CRPS 0–18 km | 4.102 | 4.173 | −1.7 % better (0–1 km −4.6 %, 5–12 km −1.9 %) |
| Shear 5→12 km u / v | 5.673 / 5.371 | 5.857 / 5.668 | −3.1 % / −5.2 % better |
| Tail misses outside 1–99 % (nominal 0.02), u / v / T | 0.054 / 0.069 / 0.066 | 0.087 / 0.092 / 0.114 | better, but both too narrow |
| Speed, 100 members (laptop) | 0.73 s | 1.45 s | 2× faster (1000: 2.6 s vs 5.6 s); first call ~10 s model load |
| Mode F forecast 0–10 d | 80 % skill vs climate day 0–1, 55 % day 5, 15–20 % day 10 | none (climatology only) | GRAM has no forecast |
| Anywhere / any date offline | global climate fallback in `tempest_arknet` (2026-12-01) | yes | closed (G4 gate failed: flagged) |

### 1.2 Where Earth-GRAM is still level or better (the targets)

| # | Gap | Measured | Likely cause |
|---|---|---|---|
| A1 | **Altitude**: GRAM to orbit (MAP above 30 km, thermosphere models); Tempest stops 18 km above ground, std-76 shape above | — | model domain; ERA5 store only to 50 hPa |
| A2 | **v profile shape** (variogram score p=0.5) | v +8.6 % worse (significant); u +1.5 % tie; T −4.0 % better | members too smooth / wrong vertical correlation in v; the loss has no multivariate-shape term besides energy score |
| A3 | **Tropopause temperature** (min T 5–18 km) | CRPS 2.432 vs GRAM 2.213: **+9.9 % worse**; station climatology 2.132 | the 44-level grid is 500 m above 2.5 km and the model smooths the cold-point kink; known warm, overconfident T near the top (strat_v1 inherited +1.3 K at 19–22 km) |
| A4 | **Near-ground wind shear** u 0→1 km | +2.9 % worse | winds are not re-read at site elevation (`reindex` moves T/RH only); grid boundary layer |
| A5 | **Jet maximum** (max speed 5–16 km) | +2.9 %, tie | members too smooth to hold the peak (same root as A2) |
| A6 | **Station balloon climatology** beats both at 0–1 km winds (u 0–1 km CRPS clim lower) and in tails (cov 1–99 u 0.051) | — | ERA5-trained model does not learn local balloon-scale variance; no pooled balloon correction in the global model |
| A7 | **Trajectory input** with correlated perturbations along a path (GRAM's trajectory mode, rpscale/ruscale) | none | Tempest answers one column per call |
| A8 | **Species / composition** (O3, H2O, N2, O2, ... ; GRAM gives number densities) | only RH | not modelled |
| A9 | **Perturbation scaling knobs** (rpscale, ruscale, patchy) used by range safety for stressed dispersion | none (only `sigma(k)`, not physical) | not offered |
| A10 | **Heritage / acceptance**: NASA-MSFC tool, documented, used by ranges | a research tool with internal reports | no validation report written for outside readers |
| A11 | **Unseen places**: G4 gate failed (some held-out regions below climatology) | FAIL | lattice density / terrain generalisation |
| A12 | **Versions**: Earth-GRAM 2016 is the latest software release (newer user guides only, per the user 2026-12-01); our comparison used **GRAM 2016 + NCEP** | — | closed for the *runnable* baseline. The target is now Earth-GRAM 2026 (MASTER_PLAN §1.1): 2026-only upgrades are credited at published values. Use every atmosphere option the 2016 build offers (NCEP; MERRA-2/RRA if present) and take the best per check |

### 1.3 Tried and not shipped (don't repeat as is)

- **Mean shift + spread scale per var × band** (fit 2024, score 2025): no worthwhile gain.
- **Mixture with the station's own balloon climatology**, one weight per var × band fit on 2024: the 2025 result is unstable. It helps where the weight is moderate (v 0–1 km −7.9 % vs GRAM, T 0–1 km −13.1 %, T 12–18 km −7.4 %, all better than GRAM) but the 2024 fit picks w = 1.0 in bands where that hurts in 2025 (T 5–12 km +44.8 % worse than the model). Conclusion: a **fixed global blend weight does not transfer between years**; a blend has to be conditioned (station record length, season, regime) and regularised toward the model. Also: 2025 has now been looked at twice, so it is no longer a blind test year for anything fitted on these 44 stations.
- **strat_v1 balloon extension 19–34 km**: far better than std-76 but failed its gate (warm bias from the model top). Lesson: the top of the generator must be right before anything is stacked on it → train one model through the whole column.
- **RRA site atmospheres** in GRAM: not better than NCEP in our tests.

---

## 2. Design of the rebuilt model (R-model)

One global column generator, same family as bundle_v3 (Engression residual MLP, noise FiLM, afCRPS 0.95 + energy score + step CRPS + shear tail, EMA), changed where §1 says it fails.

| Topic | bundle_v3 | Rebuild | Closes |
|---|---|---|---|
| Top | 18 km above ground | **80 km** above MSL (above ground in the lowest 3 km, MSL above, blended; one coordinate per level stored with the sample) | A1 |
| Height grid | 44 levels; 500 m spacing from 2.5 km | ~110 levels: 0–2 km as now (12), 250 m to 20 km (~72), 1 km to 50 km (30), 2 km to 80 km (15). **250 m through the tropopause** | A1, A3, A5 |
| Inputs | location SH, statics, time, climate indices | + QBO (30 and 50 hPa, ≤ 2025-12), SAO phase, polar-vortex strength (10 hPa zonal-mean u at 60°), solar F10.7 (above 50 km), ENSO kept; days since last SSW as an optional input | A1 |
| Loss | afCRPS + energy + step CRPS + shear tail | + **variogram score term (p = 0.5)** on u, v, T separately, weighted per layer; + a cold-point term (CRPS of min T and of its height in 5–20 km); + jet term (CRPS of max wind and of its height) | A2, A3, A5 |
| Members during training | 4 | 8 (variogram and extremes need more members to have signal); keep 4 if the trial shows no gain | A2 |
| Noise | student-t | keep; test a **level-correlated noise** (noise vector through a small learned low-rank height covariance) against plain FiLM noise | A2 |
| Site elevation | T/RH re-read after the model (`reindex`) | site elevation and Δz as **model inputs** for the lowest 3 km (the terrain head B proposed in GLOBAL_PLAN §2), so winds and shear come out at the site | A4 |
| Balloon correction | none in the global model | **pooled covariate correction** fitted on IGRA (ERA5 → balloon departures from shear, N², Ri, z/BLH, sdor, record length), not per station; plus a regularised mixture toward the station's balloon climatology whose weight is a learned function of record length, season and band, shrunk to 0 without data | A6, A4 |
| Calibration | spread map | quantile calibration to cov90 = 0.90 and cov98 = 0.98 per band, **conditioned on height and latitude band, fit on years ≤ 2023 only**; tails via the pooled EGPD shear tail | tails, cov90 |
| Sampling density | 7,483 points (HEALPix 16 + IGRA + terrain) | add HEALPix 32 backbone (the G4 upgrade already planned) and every IGRA station with ≥ 5 years, minus the locked holdout | A11 |

### 2.1 Data for 0–80 km (verified 2026-12-01 where marked; the rest to confirm in R0)

| Source | Top | Use | Notes |
|---|---|---|---|
| ERA5 pressure levels (37 levels) | 1 hPa (~48 km) | training target 0–48 km | existing store has 13 levels to 50 hPa; need 7/5/3/2/1 hPa (+ 70/30/20/10) |
| ERA5 model levels (137) | 0.01 hPa (~80 km) | training target 48–80 km | known poor above ~1 hPa (sponge layer, few observations): **use as a prior only, never as truth above 50 km** |
| MERRA-2 (72 model levels) | 0.01 hPa | second target / cross-check 30–80 km | Earth-GRAM 2023 offers MERRA-2 as a global option (NASA 2023 user guide, verified); so GRAM's climatology above 30 km will be MERRA-2- or MAP-based depending on the run |
| IGRA balloons | ~35 km | truth 0–35 km, pooled correction | already have `data/igra_heights` (re-extract to 35 km and 250 m spacing) |
| GNSS radio occultation (COSMIC-1/2, Metop) | ~40 km (T, dry) | truth T 5–40 km, global, incl. oceans | fills the ocean/polar balloon gap |
| Aura MLS, TIMED/SABER | 15–100 km (T) | truth T 30–80 km | coarse vertically (~3–4 km); compare after smoothing the model with the instrument kernel |
| NDACC Rayleigh lidar | ~30–80 km (T) | truth T at ~10 sites | best vertical resolution above 30 km |
| Meteor radar / rocketsondes (historical) | winds 80–100 km / 20–80 km | winds above 35 km | **winds above 35 km are barely observed**: the plan accepts this and reports wind skill above 35 km against MERRA-2/ERA5 only, flagged |
| US Standard Atmosphere 1976 / NRLMSIS 2.0 | >80 km | above-top extension and species | MSIS gives N2, O2, O, Ar, He, H number densities (closes most of A8 above 80 km) |
| ERA5 ozone mass mixing ratio, specific humidity | 0.01 hPa | species O3, H2O | closes A8 for 0–80 km cheaply (extra output channels) |

**Storage budget.** The current int16 store (13 levels, 7,483 points) is 11 GB. 37 + ~12 model levels with 5 variables (u, v, T, r/q, z) plus O3 ≈ 4× → **~45 GB** at the same points; with HEALPix 32 added ~1.6× → ~70 GB. That does not fit beside `data/raw` under the 100 GB cap on this laptop. **Build and keep the store on the cluster scratch** (see memory: HPRC quota); the laptop keeps only the trained bundle and kit npz files. Pull per month with the existing `tempest/ingest/fetch_global.py` pattern (spatial group, cost independent of point count).

---

## 3. Things outside the model that GRAM has (A7, A8, A9, A10, A12)

| # | Item | Plan | Size |
|---|---|---|---|
| A7 | Trajectory mode | `tempest_arknet.trajectory(path_df, n, seed)`: path = (time, lat, lon, alt) rows. Draw the generator once per column along the path with **one shared noise vector per member** and interpolate; for long horizontal paths, blend members between columns with a GaussianCopula whose correlation length comes from ERA5 (horizontal decorrelation per height band, already measured by group C). Output one atmosphere per member along the path. Test: correlation of the drawn perturbations vs ERA5 at 50/200/500 km separations | small |
| A8 | Species | O3 and H2O from the model (new channels); N2/O2/Ar number densities from p, T and the standard mixing ratios below 80 km; NRLMSIS above 80 km (pip `pymsis`, no new heavy dependency) | small |
| A9 | Dispersion knobs | `perturbation_scale=` (scales each member's departure from the ensemble mean per variable, like rpscale/ruscale; flagged "scaled, not calibrated") | one line + test |
| A10 | Acceptance | `docs/results/VALIDATION_REPORT.md`: method, data, every gate, every failure, side-by-side vs Earth-GRAM (current release), plots per height, flight-impact numbers; written for range-safety readers; version-stamped bundle hashes | writing |
| A12 | Current GRAM | 2016 is the latest *runnable* release; 2026 upgrades are credited per MASTER_PLAN §1.1. Rerun `scripts/global/earthgram_global.py` with every option the 2016 build offers and keep the best per check as the bar | R0 |

---

## 4. Stages (R0–R6; names do not clash with G0–G6)

Every stage: a **short capped trial job first** (≤ 1 h A100, ~150 SU) before any long FASTER run; gates written into `results/R*/gates.json` **before** scoring; existing results never overwritten (new folders `results/R*`, `models/rebuild/`).

### R0. Locks, baselines and data checks (CPU, ~0 SU)
- Lock the tests **before** anything is fitted (§5). New holdout years: the rebuild may not tune on 2025 any more (looked at twice); 2024–25 remain the comparison years vs GRAM only for models that never fitted on them, and the **final** test window is the one GLOBAL_PLAN locked (2026-07-01 →, G6 rules; still not to be opened without the user).
- Earth-GRAM 2016 is the latest release: rerun the 704-case comparison with every atmosphere option the build offers → baseline table, best option per check.
- Score Tempest 1.001 on every Tempest 2 check (0–18 km) → the "not worse than 1.001" bar.
- Re-extract IGRA to 35 km at the new grid; fetch GNSS-RO, MLS, SABER, NDACC lidar samples for the 44 comparison stations and the holdout places only as truth (not training).
- Station-climatology and ERA5-direct baselines at 18–80 km (the bar the model must clear).

### R1. Store (cluster CPU)
- Fetch ERA5 37 PL + the model levels above 1 hPa + O3, int16, same points + HEALPix 32. Verify one month end to end before the full pull. Optional MERRA-2 for 30–80 km.
- Gate R1: round-trip error of int16 + height conversion < 0.1 K / 0.1 m/s at all levels.

### R2. 0–18 km fixes on the existing store (cheapest, done first; GPU trial ~150 SU, full ~1,500 SU)
Train bundle_v3's set-up with, one at a time (each a 1-seed trial, then 2 seeds if it passes): (a) variogram term; (b) cold-point + jet terms; (c) 250 m grid in 5–20 km (needs only the existing 13 levels + interpolation for a first look); (d) site elevation as input; (e) level-correlated noise.
- Gate R2 (fixed now): vs bundle_v3 on ERA5 validation and on IGRA 2022–23 (not 2024–25): variogram v −5 % or better, tropopause T CRPS −5 % or better, no var×band CRPS worse beyond seed spread. Keep only the parts that pass.

### R3. 0–80 km model (GPU; trial ~150 SU, full ~3,000–4,000 SU)
- Train through the whole column on the R1 store with the R2 parts that passed and the stratosphere inputs.
- Gate R3: 0–18 km not worse than the R2 model (extend, never replace); 18–48 km beats ERA5 climatology and std-76 on ERA5 validation and on GNSS-RO / lidar T; 48–80 km beats MSIS/std-76 on lidar/MLS/SABER T; QBO phase reproduced at 20–35 km in the tropics (sign agreement ≥ 80 % of months); SSW months: polar 10 hPa T and u spread covers the observed value ≥ 90 %.

### R4. Calibration and balloon correction (CPU, ~0 SU)
- Pooled covariate correction and the regularised station-climatology mixture (§2), quantile calibration per height × latitude band. Fit ≤ 2023, check on 2024 IGRA.
- Gate R4: cov90 within 0.87–0.93 and cov98 ≥ 0.96 for u, v, T in every band; 0–1 km winds not worse than station climatology (A6).

### R5. Unseen places (fix G4) and the tools
- Leave-region-out at HEALPix 32 + terrain points; MoE only if specific regimes fail (GLOBAL_PLAN rule). Gate = G4's original gate.
- Mode F: retrain the corrector on the new grid; keep modeF_v1 until the new one passes the same gate.
- `tempest_arknet`: trajectory mode, species, `perturbation_scale`, top 80 km from the model (std-76/MSIS only above), CLI flags. Tests for each.

### R6. Comparison and acceptance (CPU)
- Blind comparison vs Earth-GRAM 2016 (best option per check) and vs Tempest 1.001 on the R0-locked cases, 0–80 km, every check in §1 plus the 18–80 km layers against GNSS-RO / lidar / MLS / SABER.
- Flight-impact test (as in `docs/results/EARTHGRAM_COMPARISON.md`): dispersion of the flight sim with each atmosphere set; impact-ellipse error vs the balloon-driven truth.
- Write the validation report (A10). Final 2026-H2 window only with the user's go-ahead.

---

## 5. The "beat Earth-GRAM in every manner" gate (fixed now, scored once at R6)

| # | Check | Pass |
|---|---|---|
| 1 | CRPS u, v, T, every band 0–18 km | no cell worse than GRAM 2016 (best option); ≥ 9 of 12 better |
| 2 | Variogram score u, v, T | not worse than GRAM (v closes the +8.6 %) |
| 3 | Tropopause T, jet max, near-ground shear | not worse than GRAM |
| 4 | 18–48 km T vs GNSS-RO/lidar, 48–80 km T vs lidar/MLS/SABER | CRPS better than GRAM |
| 5 | Winds 18–80 km | vs MERRA-2 analysis: not worse than GRAM (flagged: weakly observed) |
| 6 | Coverage | cov90 0.87–0.93, 1–99 % misses ≤ 0.03 (GRAM 0.087–0.114 today) |
| 7 | Speed | 1000 members 0–80 km on this laptop ≤ GRAM's time |
| 8 | Features | anywhere/any date, forecast 0–10 d, trajectory, species, dispersion scale, 0–80 km (+ MSIS above) |
| 9 | Flight impact | impact-ellipse error ≤ GRAM's |
| 10 | Documentation | validation report done, every failure listed |

| 11 | Tempest 1.001 | every check above that 1.001 can be scored on (0–18 km, coverage, speed, features): Tempest 2 better or tied (within seed spread) |

A failed row is reported as a failure, not dropped.

---

## 6. SU budget (A100 ~144 SU/h; trial first, always)

| Stage | Trials | Full | Total |
|---|---|---|---|
| R1 store | CPU | CPU (~200 SU) | ~200 |
| R2 (5 parts × trial, 2 survivors × 2 seeds) | 5 × 150 | 2 × 2 × 400 | ~2,400 |
| R3 (1 trial, 2 seeds) | 150 | 2 × 1,800 | ~3,800 |
| R5 (G4 rerun, Mode F retrain) | 2 × 150 | 1,500 | ~1,800 |
| **Total** | | | **~8,000 SU** (stop and ask before any stage exceeds its line by 25 %) |

---

## 7. Risks

- **Above 50 km the reanalyses are weak** (ERA5 sponge, MERRA-2 constrained mostly by MLS). The model can only be as good as its target; the gate measures against lidar/MLS/SABER, not against the training target.
- **Winds above 35 km are barely observed** anywhere; GRAM has the same problem. Report it, don't claim skill.
- **2025 is no longer blind** for these 44 stations; anything fitted after 2026-12-01 must be checked on other years or other stations.
- **Disk**: the 0–80 km store does not fit on this laptop; cluster scratch quota must be checked before R1.
- **Extend, never replace**: the R-model ships only if 0–18 km is not worse than bundle_v3; otherwise bundle_v3 stays for 0–18 km and the R-model serves 18–80 km with a blend band.
