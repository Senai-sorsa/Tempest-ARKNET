# History: the research brief as it stood from 2026-12-03 to 2026-12-17

**Old text, kept for the record. The current brief is [RESEARCH_BRIEF.md](../../RESEARCH_BRIEF.md), and it wins wherever the two disagree.**

Superseded claims in the text below:

| Old claim | Now (2026-12-23) |
| --- | --- |
| 18-80 km is "planned, not built" (section 1) | Built and served: regression chain 18-34 km, second chain 36-76 km, then MSIS. See the current brief, section 2 |
| Best arm is T46c, I5f or GX22k | The recipe of record is GX25b plus dr.01, dr.26 and dr.02 |
| Trajectory output, humidity extras and Monte Carlo corridors are "unbuilt" | Built as options (rows 0pd to 0pk, 0r0 to 0sab, s2.x) |
| TR1-TR4 come next; T59e and other runs are "running" | Status of that day only. For the present state see `docs/plans/V3_SPRINT_PLAN.md` |
| The ranked weaknesses (section 3) | Replaced by the issue report `docs/results/report-2026-12-23.md` and by `docs/ideas/issues.jsonl` |
| The comparison target is Earth-GRAM 2024b | Earth-GRAM 2026 is the target below 18 km. Above 18 km only Earth-GRAM 2016 has been compared |

---

# Research brief: where Tempest stands against Earth-GRAM, and why (2026-12-03, updated 2026-12-07)

This file gives a researcher the measured state of the system: what works, what loses, and what we believe the causes are. Read it with `TRIED.md` (ideas already tried) and `ROADMAP.md` (the stages). All numbers are relative CRPS changes on our development bench unless stated. Negative = better.

## 1. The system in one page

**Task.** Given a place (any lat/lon/elevation on Earth) and a time, generate an ensemble of realistic vertical profiles of u, v, T and RH. The profiles are used for launch-vehicle and balloon trajectory work, the same job NASA's Earth-GRAM does.

**Vertical grid.** 44 heights above ground: 10, 50, 100, 150, 200, 300, 500, 750, 1000, 1250, 1500, 2000 m, then every 500 m from 2.5 to 18 km (`tempest/profiles/to_heights.py`). There are 4 variables, so a profile has 176 values. Above 18 km (to 80 km) is planned, not built.

**Generator** (`tempest/generator/model.py`, `train.py`, `s25_losses.py`):
- An engression-style generator (Shen & Meinshausen 2023): noise is an input to the network, and training uses proper scores only, with no adversary and no likelihood.
- Layout follows ECMWF AIFS-CRPS and DeepMind FGN. It has 4 residual MLP blocks, 512 wide, about 2.8 M parameters. One 32-dimensional noise vector (8 of the dimensions are Student-t, nu = 4) shifts and scales every block's layer norm.
- There are 4 independently trained seed members, pooled at sampling time.
- **Loss:** a fully fair per-value CRPS (alpha = 1, 4 samples per row), plus these extra terms:
  - 0.1 × joint energy score;
  - 0.5 × CRPS on height-to-height steps (shear);
  - small variogram, cold-point and jet-extreme terms;
  - a derived-quantity term;
  - a small along-height spectral CRPS term.
- **Inputs** (72 cond inputs in the shipped bundle_v3; 168 in GX22k, i.e. 72 + 96 rebuild extras):
  - place statics (orography, land fraction, coast distance, terrain roughness), with raw lat/lon hidden from the network;
  - season and solar hour;
  - climatology inputs: per-place harmonic mean and spread tables built from ERA5, plus EOF scores;
  - climate indices: ONI, QBO 30/50 hPa, WWV;
  - a polar-vortex driver (polar-cap 50 hPa T, daily, lagged);
  - daily AO/AAO.
- **Training data:**
  - targets are ERA5 profiles (1991-2021, about 1 M rows at about 1,000 global points, one hour per day);
  - plus a **departure bank**: sampled balloon-minus-ERA5 differences (IGRA, years ≤ 2021) added to the targets to restore representativeness error.
- **Best arm on 2026-12-03 (T46c; superseded, see the 2026-12-06 update):** the bank is at half strength for winds near the ground and full strength from 1 km, with winds × 1.3 from 3 km. The bank is height-capped at 16 km.

**Mode F** (`tempest/forecast/modeF_global.py`): a separate 0-10 day head. It takes deterministic or ensemble NWP forecast columns plus the climatology prior and outputs a per-value Gaussian (mean shift, log spread), trained on closed-form CRPS with a small log-score weight. It has two heads:
- a **grid head**, trained on ERA5 truth;
- a **site head**, fine-tuned on IGRA balloon residuals.

**Bench.**
- **Data and scores:** DEV = 2022-23 at 44 IGRA comparison stations worldwide, 1,056 cases, truth = the real balloon sounding. Scores:
  - CRPS by variable and height band (0-1, 1-5, 5-12, 12-18 km);
  - threshold-weighted CRPS for tails (speed > station q90, T > q90, and so on);
  - variogram score (vertical structure);
  - profile metrics: tropopause minimum T (minT 5-18), jet maximum (jetmax 5-16), shear;
  - miss rates (truth outside the 5-95 % and 1-99 % ensemble range; nominal 0.10 / 0.02).
- **Locks:**
  - Nothing is tuned on 2024 or later.
  - 2025-26 are never scored.
  - There is a list of held-out stations.
  - Fine-tune data is from 2021 or earlier.

**Competitors on the same bench:**
- Earth-GRAM 2016 (NCEP data);
- Earth-GRAM 2024b, run for real with its MERRA-2 data (the current public release; this is the target);
- a station's own 1991-2020 sounding climatology;
- a plain MERRA-2 monthly climatology used as a Gaussian ensemble.

**Hardware:**
- A laptop: RTX 5070 Laptop GPU (12 GB) and 32 GB RAM, of which about 6-8 GB is usually free while jobs run. At most one GPU job and one CPU job at a time.
- Rate on the laptop: one generator arm trains in about 1 h and is benched in about 40 min.
- Larger runs go on a university A100 cluster with a limited service-unit budget: short capped trials first, full runs only after a local win.

## Update 2026-12-17

- Work paused at a clean stopping point for a replan and restructure; everything below is committed and tested (1060 passed).
- F1a: training T on 2005+ (and winds above 60 km on 2005+) is confirmed on 2 seeds; spread calibration passes; judged on NDACC lidar and MLS DEV 2022-23. Opt-in API extension `balloon_msis_f1a` with F1a winds.
- A tropical MERRA-2 upper-wind layer failed an outside check against WIRA-C radiometer winds and stays opt-in.
- Boundary-layer depth: the physics scheme loses to an ERA5 climatology; climatology plus a surface heat-flux anomaly passes, but the gain is small.
- Blueprint fixes: hydrostatic pressure re-integration, exact Dryden Nyquist and a 10-14 km height taper on the observation update are defaults; Gaspari-Cohn localisation failed.
- Review questions: should the 11.8 MB BL table ship by default? Is a heat-flux anomaly worth its runtime input when the gain is this small? What independent BL truth is best for stage 2?

## Update 2026-12-16

- V2 was frozen on 2026-12-12. Its Mode F layer port (s150 + T10e tables) passed and is served.
- V3 aims at one model to 80 km with all of V2's accuracy and the full Earth-GRAM output set. Stage 1 (data under 2 GB) is mostly done; see docs/TESTING_AND_RESULTS_2026-12-16.md.
- The 18-80 km network (F1a) works, but MERRA-2 upper T has a regime break at 2004-08 (MLS assimilation), so it will train on 2005-2019 only.
- Review questions: is MLS-era-only training enough data for 70-80 km winds? Is a per-band fallback to the shipped climatology layer the right guard? How should the overconfident upper spread be calibrated?

## Update 2026-12-12

- **Mode F retrain done (block C).** Recipe confirmed on two seeds: conv 64, init from the plain net, lr 2e-4, T 12-18 km loss weight x3, bounded RH head (0nl). A single full-size net splits across seeds; a two-seed ensemble (`mf2r_rec_ens2`) passes every rule (0nt). The D5 mix stays, with lead-banded weights and the clim arm off at 0-2 days (0ny v3, confirmed on a second clim seed in 0o0).
- **Final combination blocks:** A/B, D, F/G and I pass (A misses the strict v 0-1 km bar, decision D2). Block H, the card pair, closed after 4 arms.
- **Flight realism:** 10 FR tests pass (flights scored as flights, lidar time decorrelation, correlation length, importance sampling, design envelope, thermals, mountain waves). Sub-grid T' fails one band (10-18 km) and ships as opt-in below 10 km. The 18 km seam and the low-level jet stay open.
- **Audits:** all 140 external findings triaged, 0 open code items. Winner's-curse check passes on 3 seeds.
- **Gap found: transfer by region.** The models are global and the bench is worldwide, but every score is pooled. Transfer tests TR1-TR4 (per region, leave-one-region-out refits, the no-station path, Mode F by region) are next. Details: `docs/TESTING_AND_RESULTS_2026-12-12.md`.

## Update 2026-12-10

- **Final combination (draft for the freeze; nothing frozen).** Generator GX22k (seed 100), then RV1 V3 (mean shrink of u and v at all heights, per-band k), then CM1c (station-climate member mix, weight 0.85 on the model). All three are opt-in; the defaults are unchanged. Sheet: `docs/results/FINAL_COMBINATION.md`. Every trial, gate and test since 2026-12-07 is summarised in `docs/TESTING_AND_RESULTS_2026-12-10.md`.
- **GX22k** fixes weakness A3: the fine-tune no longer splices a frozen-base T draw above 11 km (`ft_anchor_fade` T = 3 km). It passes on seeds 100 and 200; seed 0 costs +0.7 % on two tail cells (seed noise).
- **Leave-one-out:** every layer earns its place (dropping CM1c +1.4 % T 0-1 km, V3 +0.7 % u shear 0-1 km, GX22k +0.9 % vario v). Full stack vs the previous base: u 0-1 km -2.0 %, T 0-1 km -1.4 %, v 0-1 km -0.9 % (the strict gate wants -1.0; open decision D2).
- **Earth-GRAM 2026, ratios only:** better in 12 of 15 cells, ties in the other 3, no cell worse.
- **Independent truth:** ARM lidar and Cloudnet 0-2 km winds (never seen by the sonde bench) pass on 3 of 3 seeds. The 2019-21 bench passes on 2 of 3 seeds.
- **Engineering:** 653 tests pass, 4 skip (they need data or models that are not on this branch). Opt-in runtime `tempest.output.stack_atmosphere.StackAtmosphere` matches the bench to 0.0. ONNX FP32/INT8 export passes. Speed 7.2x GRAM per profile on a flight path.
- **Dead ends closed since 2026-12-07:** GX17 deep supervision, GX22 v1/b/i/j cross-height variants, GX-CS1 station-width inputs, PX1 premise, VS1 / VD1 dispersion strata, VM2 post-hoc member swaps. See `TRIED.md`.

## Update 2026-12-07

- **Recipe:** `sb11s_i5f_rhmix025` (i5f_ft + SB11s upper-RH anchor), plus two post-hoc spread fixes: RA63b (layer-mean wind x1.1 above 2 km; miss .155 -> .123) and DN1b (density at 5 km x1.1; CRPS -1.0 %).
- **The four main weaknesses are written up in `docs/results/WEAKNESSES.md`.** Short version:
  1. **0-1 km (OPEN-04).** Members have too few near-surface inversions (0.19 vs 0.26-0.27), so boundary-layer height is barely better than the baseline (-0.1 to -1.7 %) while the station's own balloon climatology gets -16.5 to -20.4 %. Root cause: the fine-tune T targets were ERA5, which lacks the inversions (RA78e). Balloon T targets up to 1 km restore them (RA78f, share 0.24) but run 0.3-0.55 K warm, from a station-vs-grid offset. RA78g (offset removed per station and month) is training.
  2. **Member realism.** Turning, Ri < 0.25 excess (8 % vs 4.2 %), smoothness below 300 m. Lapse-rate penalties fix the physics but cost the cold tail (RA23d/e). Dry convective adjustment removes all T instability yet the Ri excess stays (RA23g), so the rest is shear-side and untouched.
  3. **Places with no station (OPEN-03).** Learned terrain heads (RA75a-e, including early stopping on 162 held-out stations) gain on-network but never off-network: they learn station identity. Parked until independent off-network truth (IAGOS aircraft profiles) exists.
  4. **1-5 km strong-wind tail.** The only cell that loses to Earth-GRAM 2016 (+2.6 %), from false alarms; at the climate-mode input ceiling. The lever is forecast mode (RK2).
- **Launch-day observation head (RA77) closed:** on real ASOS obs, RA77i beats the EnKF on u, v and T; the obs-error share is a single dial between exact-obs and real-obs skill.
- **BUFR high-resolution soundings:** IGRA does not under-read inversions (twin check), and a BUFR fine-tune A/B ties. Not adopted.

## Update 2026-12-06

- **Current recipe: `i5f_ft`.** The base is sb4_ee: the T bank x1.7 capped at 10 km, plus the EESC input. On top: the balloon fine-tune, the I5e terrain inputs (directional slope at about 8 and 25 km), and the SB11n stratosphere anchor from 11 km with a 4.5 km taper. Against `t43_am_daily`:
  - u / v 0-1 km: -3.3 / -1.8 %;
  - rough-terrain quarter, u / v 0-1 km: -6.4 / -3.4 %;
  - tw spd>q90 0-1 km: -13.5 %;
  - polar T<q10 12-18 km: +2.2 % (gate +4.5);
  - QBO-easterly tw spd 12-18 km: -2.5 %.

  It reproduces on a second seed (I5fs). The fine-tune gain holds out of time (B5f: trained to 2018, scored 2019-21; u / v / T 0-1 km -3.9 / -1.3 / -0.8 %).
- **Against Earth-GRAM 2016:**
  - u / v 0-1 km: -6.5 / -6.6 %;
  - T 0-1 / 1-5 km: -15.2 / -5.5 %;
  - tw spd>q90 0-1 km: -5.3 %;
  - the only loss is tw spd>q90 at 1-5 km, +2.6 %. It comes from false alarms, not misses (Tempest misses fewer strong-wind events). Eight climate-mode variants have failed on it, and the analog test puts it at the input ceiling. Forecast mode is the lever.
- **Against Earth-GRAM 2026:** ahead or tied in every cell. The only cell where GRAM 2026 leads is v 12-18 km, inside the tie band.
- **Open, running or next:**
  - RA24c: shear energy-score doses 1.0 / 3.0;
  - I5o: the terrain split by height inside one network;
  - SB11s: upper RH 12-18 km, which gains on GRUAN but loses on IGRA so far;
  - off-network transfer of the station-specific gain (RA38: it does not transfer; the terrain inputs partly do).
- **Then:**
  1. the three most important non-critical experiments, including RK1, a rocketry scorecard with an asymmetric miss / false-alarm tail cost;
  2. forecast mode: the FC series, and RK2, Mode F against real Earth-GRAM runs with a GFS mean.
- **Rationale and full results:**
  - `docs/WHY_THIS_STRUCTURE.md`: why each part is built as it is;
  - `docs/results/REBUILD_LOCAL_EXPERIMENTS.md`: every experiment since 2026-12-01, in full;
  - `docs/results/ALL_EXPERIMENTS.md`: the earlier experiments;
  - `docs/EXPERIMENT_INDEX_2026-12-04_to_06.md`: a line index of the latest experiments.

## Update 2026-12-04

- **New candidate T59p** (balloon u / v fine-tune at all heights, departure bank on T only, T bank ×1.7 with its extra part smoothed over 500 m). Against Earth-GRAM 2026 (Suite 2.2.0, MERRA-2) on the same bench: 21 cells better, 14 ties, **0 losses**. Earth-GRAM 2026 is within about 1 point of 2024b in every cell. u and T miss rates are at the finite-ensemble nominal (.118 / .039 for 100 members); v is slightly above (.125 / .039).
- **Station climatology gap (§3.1):** the u 0-1 km gap shrank from +5.8 % to +2.3 %; 0-1 km u-shear is still +4 %. The wind gain holds out of time (trained to 2018, scored 2019-21).
- **Humidity is now the largest measured gap:** station climatology beats every model on RH CRPS by 3-12 %. Adding balloon humidity departures to the bank helped RH only slightly and hurt low-level u / v / T, so it was rejected. IGRA RH above about 10 km is unreliable, so a fix needs a model-side route and better reference data (bias-corrected reference sondes).
- **True station elevation into an observation head (frozen trunk):** null. The zero-initialised head never moved in training. Open question for reviewers: the best way to let a small site head learn the site-vs-grid offset without destabilising the trunk.
- **New opt-in tools:** `chain=` (time-correlated draws, GRAM CorrMonte parity) and `aux=` (auxiliary profile override, GRAM AuxAtmosphere parity). Both default off.

## 2. Scoreboard against Earth-GRAM 2024b (MERRA-2), 0-18 km

**Generator T46c vs GRAM 2024b-MERRA-2:** 25 cells better, 9 ties, 1 loss.

| Cell | T46c vs GRAM 2024b |
|---|---|
| u / v 0-1 km | −3.7 % / −4.4 % |
| T, all bands | −3.5 % to −10 % |
| variograms | −7 % to −12 % |
| 0-1 km speed > q90 (tail) | −23 % |
| u 12-18 km | −4.8 % |
| **v 12-18 km** | **+1.2 % (the only loss; +0.6 %, a tie, with another seed)** |

**Miss rates, 5-95 % range (u / v / T):**

| Model | u | v | T |
|---|---|---|---|
| T46c | .124 | .130 | .125 |
| GRAM | [GRAM value withheld] | [GRAM value withheld] | [GRAM value withheld] (higher than T46c in all three) |
| nominal | .10 | .10 | .10 |

Our ensemble is better calibrated than GRAM's, but still not calibrated. At the 1-99 % range T46c misses .038 / .044 / .042 against a nominal .02.

**GRAM 2024b vs GRAM 2016:** ties or slightly better per height. Its variograms are worse, and its 0-1 km strong-wind tail is much worse (+28 %).

**A plain MERRA-2 monthly climatology as a Gaussian ensemble** ties GRAM 2016 on every per-height CRPS cell. GRAM's marginal skill is basically "monthly mean ± SD". T46c **only ties** that plain climatology on u/v CRPS at 1-12 km (−1.2 % to +0.2 %). **So our wind marginals above 1 km are no sharper than a 20-year monthly climatology.** We win on T, on structure (variograms and profile metrics) and on tails.

## 3. The main weaknesses, ranked

1. **0-1 km against a station's own sounding climatology.** A station's 1991-2020 balloon climatology (empirical, by month and hour) beats T46c at 0-1 km, and beats GRAM 2024b by more (+7 to +14 %):

   | Cell | Station clim vs T46c (T46c worse by) |
   |---|---|
   | u | +5.8 % |
   | v | +2.4 % |
   | T | +3.5 % |
   | u-shear | +7.3 % |

   GRAM's RRA option is exactly this kind of site climatology, so a user with a local record has a better near-surface prior than either model.
   - **Cause (believed):** ERA5 smooths the boundary layer. Its inversions are too weak (mean 10 m-1 km lapse rate: 4.5 K/km in ERA5 vs 3.3 K/km in balloons), its low-level shear is too small (0-1 km u-shear SD: 4.3 m/s vs 5.5 m/s) and its superadiabatic layers are too rare. The model is trained on ERA5, so it inherits all of this.
   - The departure bank adds spread but not *conditional* skill. At 0-1 km the bank made the ensemble over-dispersed with no discrimination: the share of members above the q90 speed threshold is 0.188 when the obs is below q90 and 0.209 when it is above.
   - Taking the bank off near the ground fixed the false alarms (T46c) but not the gap.
2. **Wind marginals at 1-18 km are only climatology-sharp** (§2). Climatological wind inputs (station mean/SD per height as 32 extra inputs, T54) changed nothing. The input-side climatology is exhausted; whatever is missing is flow information or model capacity.
3. **Balloon fine-tuning breaks spread and structure.** Fine-tuning T46c on real IGRA soundings (targets = ERA5 + the height-interpolated balloon departure):

   | Arm (vs T43a) | u 0-1 km | T 5-12 km | Variogram v | minT 5-18 | T miss 5-95 / 1-99 |
   |---|---|---|---|---|---|
   | T46c | +0.1 % | +0.1 % | +0.7 % | +0.5 % | .125 / .042 |
   | T59a (balloon targets at all heights) | **−3.1 %** | **+4.4 %** (sonde T bias vs ERA5) | +0.1 % | −0.8 % | .138 / .048 |
   | T59c (balloon targets ≤ 1 km only) | **−3.1 %** | +0.4 % | **+13.1 %** | **+8.5 %** | **.163 / .066** |

   T59c halves the station-clim gap (u +5.8 → +2.3 %), but training on about 670 k balloon-time rows alone collapses the spread and blurs the tropopause.
   - **Running now (T59e):** the same data, plus distillation to the frozen T46c (energy distance to 8 teacher samples, weight 1:1).
   - A real answer probably needs a principled way to learn from about 670 k sparse, biased, noisy point soundings *and* about 1 M smooth gridded reanalysis rows at once, without losing either one's strengths.
4. **Calibration is not nominal.** The 1-99 % miss rates are about 2× nominal for every variable. Post-hoc widening is a backup; we want the model itself to be calibrated.
5. **Unbuilt, where Earth-GRAM 2024b/2026 has capability we lack:**
   - **18-80 km** (GRAM's MERRA-2 reaches 0.1 hPa; NRLMSIS above). The 0-80 km store is not yet built. Its known weakness (OPEN-12): GRAM's 30-80 km density spread is under-dispersed and fixed only by a manual 1-2× knob.
   - **Time-correlated draws (CorrMonte):** GRAM gives hour-to-hour (L-3 h vs T-0) wind pairs; we have independent draws only.
   - **Trajectory-correlated sampling** along a 3-D path, for up and down legs and several bodies.
   - **Humidity tails** and a boundary-layer σw output.
   - **Spectra:** GRAM uses a Dryden k⁻² model; real mesoscale spectra are near k⁻⁵ᐟ³ (OPEN-06). We have no spectrum score yet.
6. **Flow dependence (OPEN-01).** GRAM's forecast mode shifts the mean only; its spread stays climatological. Mode F already moves both. It is not yet scored head-to-head against "GFS mean + GRAM SD" because we lack archived GFS.

## 4. What the evidence says about model families

- **Proper scores beat alternatives here:**
  - The fair CRPS, the energy-score share and the step-CRPS (shear) were each clear wins.
  - A full-covariance "low-rank level-correlated noise" design lost to FiLM noise.
  - Tail-weighted losses trade one tail for another.
- **Data-side spread (the departure bank) worked better than loss-side spread.**
- **Inputs with physical lead time won big:** the polar-vortex driver was the largest single gain, and making it faster (daily, lagged) helped each time.
- **More samples per row, longer training beyond 2× steps, seed mixing and seed pools:** saturated or tied.
- **Fine-tuning on real observations** (Mode F site head, generator T59) gives the clearest low-level gains, but only Mode F has done it without side effects.

## 5. Data available without new downloads

- **ERA5 global store** 1991-2025, 0-18 km (pressure levels interpolated to heights), plus surface fields and statics.
- **IGRA 2 soundings** (mandatory and significant levels, coarse in the boundary layer).
- **Indices:** ONI, QBO 30/50, WWV, AO/AAO daily, polar-cap 50 hPa T.
- **WeatherBench2 HRES forecasts** 2016-2022.
- **Regional:** ASOS/ISD surface, NEXRAD VWP, one USCRN site, sodar at two sites.
- **Earth-GRAM 2016 and 2024b**, run locally (their data is not redistributable and is not in this repo).

**Candidate data the owner is considering** (ranked; downloads need the owner's OK):
- high-resolution 1-2 s radiosondes (NWS HVRRD, GRUAN bias-corrected);
- boundary-layer lidar/profilers (ARM SGP, NOAA profilers);
- GEFS reforecasts and archived GFS;
- ERA5 and MERRA-2 to 0.01 hPa;
- COSMIC/COSMIC-2 radio occultation;
- MLS/SABER limb T;
- NDACC lidar;
- aircraft profiles (AMDAR/Mode-S);
- Aeolus line-of-sight winds.

## 6. Hard constraints any proposal must respect

- **Defaults never change:** every new idea is an opt-in flag, so old results reproduce.
- **No leakage:**
  - nothing from 2024 or later in training or selection;
  - 2022-23 is the development bench;
  - fine-tune data is from 2021 or earlier;
  - held-out stations are never used;
  - indices are available only up to the row time minus their real publication lag.
- **Must run** on one 12 GB laptop GPU, with 32 GB RAM shared with other work. One arm should train in about 1-2 h. Inference must stay cheap: a 1,000-member draw at a site in seconds on CPU (a numpy-only runtime exists).
- **Gates before scoring:** an arm is adopted only if it wins its target cell and no gated cell gets worse (miss rates, variograms, minT, jetmax, tails).
