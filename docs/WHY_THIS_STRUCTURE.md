# Why Tempest-ARKNET is built the way it is (state on 2026-12-06)

This page explains each part of the system: what it is, why it was chosen over the alternatives, and which experiments decided it. Every claim points to an experiment ID. The full write-up of each experiment is in `docs/REBUILD_LOCAL_EXPERIMENTS.md` (from 2026-12-01; find it by ID) and `docs/ALL_EXPERIMENTS.md` (2026-11-04 to 2026-12-04, summarised). `docs/EXPERIMENT_INDEX_2026-12-04_to_06.md` lists the latest experiments with line numbers.

Conventions used on this page:
- **Bench.** DEV = 2022-23, 1,056 real balloon soundings at 44 IGRA stations worldwide.
- **Scores.** Numbers are % change in CRPS (or threshold-weighted CRPS, "tw") against the rebuild baseline `t43_am_daily`, unless stated. Negative = better.
- **Earth-GRAM.** Results against Earth-GRAM appear only as relative differences.
- **Noise floor.** Seed-to-seed noise on this bench is at most 0.8 % per cell (T40). So an arm must move a cell by about 1 % to count, and every adoption needs a second seed.

---

## 1. What the system has to do, and what that rules out

**The job.** For a place and a time, return an ensemble of vertical profiles: wind u and v, temperature T and humidity RH, at 44 heights from 10 m to 18 km above the ground. The ensemble drives Monte Carlo flight simulation (amateur and research rocketry first) the way NASA's Earth-GRAM does. Three requirements follow from this.

1. **Each member must be a physically coherent profile, not just a set of right marginals.** A simulator flies through all 44 heights in one go. Shear, layer-mean (ballistic) wind and density depend on how heights co-vary. This is why the loss includes vertical structure terms (energy score, step CRPS, variogram) and why the bench scores vertical structure (variogram score) next to per-height CRPS.
2. **The spread must be honest, tails included.** A go/no-go call, or a landing-dispersion ellipse, depends on the upper percentiles. The bench therefore tracks miss rates (truth outside the 5-95 % and 1-99 % ranges) and tail scores (tw CRPS above q90 or below q10). A sharper model that misses tails is worse for the user, even when its mean CRPS is better.
3. **It must work where there is no balloon, at any date.** Training targets come from a reanalysis (ERA5), which covers the whole globe. Balloons are used to correct ERA5's known errors (section 4) and to judge the model, never as the only training data.

**What this rules out:**
- **A per-height Gaussian like Earth-GRAM's** (monthly mean plus a climatological spread, with correlated perturbations). It cannot make its spread depend on the weather. Its 5-95 band misses far more than the nominal 10 % on our bench.
- **A plain analog or climatology resampler.** It cannot go past the record or condition on drivers. It is kept as a fallback and as a baseline: "station climatology" is one of the competitors on the bench.

## 2. The generator: engression, not a GAN, diffusion model or Gaussian head

**What it is.** An engression-style generator (Shen & Meinshausen 2023):
- noise is an input to the network, and each forward pass gives one member;
- training uses proper scoring rules only: a fully fair per-value CRPS plus small terms on vertical structure and tails;
- 4 residual MLP blocks, 512 wide, about 2.8 M parameters;
- a 32-dimensional noise vector shifts and scales the layer norms (FiLM), the layout of ECMWF AIFS-CRPS and DeepMind FGN;
- 4 seed members, pooled at sampling time.

**Why:**
- **Calibrated by construction.** A fair CRPS rewards honest spread directly. There is no adversary to balance, and no likelihood that would force a parametric shape on the tails.
- **Cheap enough for the hardware.** One arm trains in about 1 h on a 12 GB laptop GPU. That is what made 400+ controlled experiments possible. A diffusion model would cost 10-50x per sample and per experiment.
- **Joint by construction.** One noise draw produces the whole 176-value profile at once. Coherence is learned, not stitched on.

**Alternatives tried and rejected:**
- Low-rank level-correlated noise instead of FiLM noise: rejected.
- 8 samples per row in the loss: a tie, with slightly worse tails.
- A seed pool and two-seed member mixing: a tie, not worth the cost. T40 showed seed noise is not the limit.
- Longer training: 2x steps was adopted; 3x saturates.
- See `TRIED.md`, "Losses and architecture".

**The loss terms that stayed, and why.**
- **Fair CRPS (alpha = 1).** A small spread gain over the biased form.
- **Energy score (0.1).** Joint calibration across variables and heights.
- **Step CRPS on height-to-height differences (0.5).** Shear realism. Rocketry needs shear in the lowest kilometre.
- **Small variogram, cold-point and jet-extreme terms (T1).** These came from the Earth-GRAM comparison, which found the profile extremes weak.
- **Small along-height spectral term (T1c).** A vertical-structure gain at no cost at 0.1; dose 0.3 tested as well.
- **Rejected terms:**
  - a strong-wind tail loss (T45, T45b, T59q): its cost grows faster than its gain;
  - a ballistic-wind loss (T18): a tie;
  - shear energy-score doses (RA24: null at 0.1 / 0.3; RA24c at 1.0 / 3.0 running).
  - All of these stay in `train.py` as opt-in keys, off by default.

## 3. Inputs: what drives the ensemble

The network never sees raw lat/lon, so it cannot memorise places. It sees what makes places differ.

- **Place statics.** Orography, land fraction, coast distance, terrain roughness (no Köppen class: statics.py has none; Köppen is only a holdout-fold label).
- **Per-place climatology tables.** Harmonic mean and spread from ERA5, plus EOF scores. This gives a sensible prior anywhere on Earth.
- **Season and local solar hour.** These drive the boundary-layer and diurnal cycle.
- **Climate drivers, chosen by test:**
  - **Polar-vortex driver, T34:** polar-cap 50 hPa T. This was the largest single gain of the T-series. T34b uses its 1-month-lagged form, the forecast-time default because it is known at forecast time.
  - **ONI, QBO 30 / 50 hPa, WWV:** kept from the pilot.
  - **Daily AO / AAO:** T43 (T43a; T38 is the sub-monthly vortex index).
  - **EESC, I9 / SB4:** equivalent effective stratospheric chlorine, the ozone-hole driver. It helps the polar cold tail at 12-18 km.
  - **Tried and neutral:** a lagged vortex wind plus an annular mode (T37), a jet input (T43b), the QBO phase as a main input (QBO1: it cannot fix spread; see its design note), and cloud / boundary-layer / CAPE climatologies (I4c: FAIL).
- **Terrain at the station scale (the I5 ladder, adopted as I5f).** The model was weakest over rough terrain, where ERA5's smooth orography misses channelling and blocking. I5c added terrain statistics; I5d and I5e added directional slope at about 8 and 25 km. I5f is I5e plus the SB11n anchor. On the rough-terrain quarter (264 cases, 11 stations), u / v 0-1 km improved from -5.0 / -2.1 % (sb11n) to -6.4 / -3.4 %, with all-domain cells within 0.2 pt. The I5e gain was confirmed on two seeds (I5es, within 0.3 pt) and i5f_ft reproduces on seed 100 (I5fs).
- **Terrain ideas that failed.** Slope-tensor diagonal plus a 25 km TPI (I5h), and upslope wind (I5g).
- **Terrain ideas still open.** Terrain second moments with upslope wind (I5i) gained more on rough terrain but cost upper-air T. I5n keeps both by splitting by height across two networks. I5o tries the same in one network (`terrain_head_only`, a height-faded head).

## 4. Training data: ERA5 plus a balloon "departure bank", then a balloon fine-tune

**Why not train on ERA5 alone.** ERA5 is too smooth near the ground and at small vertical scales. Real balloons see representativeness error that a 0.25 deg reanalysis cannot. A model trained on ERA5 alone is over-confident against real soundings, which is the failure the bench measures.

**The departure bank (T22 to T46c, then T59).**
- Balloon-minus-ERA5 differences (IGRA, years 2021 and earlier) are sampled and added to the training targets. The model then learns the spread a real sounding has around the reanalysis.
- **Dose and shape were mapped, not guessed:**
  - the wind scale by height and zone (T23, T26, T33);
  - a fade near the ground (T46, T46b, T46c; T46c adopted, the first arm with no measured loss to Earth-GRAM 2016 below 18 km);
  - a cap above the top valid level (S5-006);
  - the T bank x1.7 capped at 10 km (SB2, then SB4).
- **Evidence it is needed.** Without the T bank, T misses collapse to 0.174 against a nominal of about 0.118 for a 100-member ensemble (T59d). With it they sit at 0.119-0.127.

**Balloon fine-tune (T59 line, adopted).**
- A short fine-tune on IGRA soundings from 1991-2021 at the training stations. It never uses the 44 DEV stations' data from 2022 on, nor any held-out place.
- **Is the gain real out of sample?** B5f trained both the base and the fine-tune on years up to 2018, and scored on 2019-21, which neither had seen. u / v / T at 0-1 km improved by -3.9 / -1.3 / -0.8 %, and miss rates got better or stayed equal. So the low-level gain is genuine. The upper-air "gains" seen in an earlier check were a leak and were withdrawn.
- **Does it transfer to stations it never saw?** RA38 says the station-specific part does not. The terrain inputs (I5i / RA38c) do transfer in part.
- **Related tests:** area-balanced fine-tune weights (RA40: null) and a location-only bias head (RA44: FAIL).

**Stratosphere anchor (SB11 ladder, adopted as SB11n inside I5f).**
- The balloon fine-tune helped the low levels but hurt upper tails. Two cells suffered: the QBO-easterly strong-wind tail at 12-18 km (+10.8 %) and the polar cold tail.
- SB11 anchors levels from 11 km up to the pre-fine-tune base model, with a 4.5 km taper so the seam stays continuous.
- **Results.** QBO-E tw spd>q90 12-18 went from +10.8 to -1.6 % (SB11n), and to -2.5 % in I5f. The polar T<q10 12-18 tail went to +2.2 %, against a gate of +4.5.
- **The ladder took 13 lettered rungs** (SB11b to SB11n; SB11r is a later RH anchor-mix arm): anchor height, taper, row fraction, a seam bug fixed in SB11c to SB11f, and seed checks SB11hs, SB11ks and SB11ns. This is the "5-10 variants before closing" rule in practice.
- **Upper RH at 12-18 km is still open:**
  - SB11o and SB11r gain on GRUAN, which is reference-grade humidity (SB11r -5.5 %);
  - but they lose on IGRA (SB11r +5.3 %);
  - the next rung, SB11s at mix 0.25, aims to keep most of the GRUAN gain.

## 5. Calibration and output stack

The calibration and output stack applies these maps after the generator, in a fixed and non-commutative order: station correction, then spread calibration, then tail calibration, then the Schaake shuffle for joint structure. Each map is fitted in that order, so changing the order would invalidate the later fits (`GEMINI.md` item 14).

Pressure, density and speed of sound are recomputed from the final T, RH and surface pressure. So calibration never breaks the gas law or hydrostatic balance (`GEMINI.md` item 15).

A Gaussian copula is available as an opt-in. It is not the default because it loses tail dependence.

## 6. Mode F: a separate forecast head, not the climate generator with a forecast input

**What it is.** A 0-10 day head that takes NWP forecast columns plus the climatology prior. It outputs a per-value Gaussian (a mean shift and a log spread), trained on closed-form CRPS with a small log-score weight. There are two heads: a grid head trained on ERA5 truth, and a site head fine-tuned on balloon residuals.

**Why a separate head:**
- **The climate generator is at its input ceiling for some cells.** H3a showed that a conditional climatology on the same inputs matches the generator within 0.5 pt for u at 1-5 km. Only forecast information can move those cells.
- **Earth-GRAM 2026's forecast option puts a fixed climatological spread around a good forecast.** At day 1 that covers far more than the nominal 90 %, so it is far too wide. Mode F's spread follows lead time and weather.
- **The evidence:**
  - T35: Mode F beats an emulation of GRAM's forecast option in 48 of 48 cells;
  - B2: Mode F beats a tuned per-column Gaussian around HRES by 8-19 % CRPS at days 0-10;
  - T41: a log-score weight of 0.3 fixed most of the under-dispersion;
  - T49 / T57: the climatology prior made long leads relax toward climatology;
  - T58: a grid head took 7-10 day 0-1 km strong-wind Brier skill from -0.044 to +0.020;
  - T56a: a site head on balloons.

**Next.** Compare Mode F with real Earth-GRAM runs that use a GFS mean (RK2), now that a converter exists. Forecast mode is the next phase after the recipe is final (MASTER_PLAN row 0ae).

## 7. Bench and gates: why decisions are made the way they are

- **Truth = real balloons, not the reanalysis.** The user's rocket flies through real air. GRUAN (1,277 DEV cases) is added as a reference-grade truth for humidity and the upper air (GR1, T8b).
- **DEV is 2022-23. 2024 was scored once as a confirmation (T39). 2025-26 are never scored.** Fine-tune and bank data come from 2021 and earlier, and B5-type checks use 2018 and earlier. Held-out places are locked in code. These rules keep the reported gains honest after 400+ decisions on the same years.
- **Gates are written before scoring.** Examples:
  - rough-terrain quarter: one of u / v 0-1 km at least 0.5 pt better, the other not worse;
  - polar tw T<q10 12-18 at most +4.5;
  - QBO-E tw spd 12-18 at most +6.
- **The ladder rule.** An idea is closed only after 5-10 failed variants or a proven dead end. Examples: the 14-rung SB11 ladder, the I5 terrain ladder (c to o), the WT strong-wind-tail ladder.
- **Every new option is opt-in, and the defaults stay bit-for-bit.** `tests/test_flags_off.py` is the golden test.

## 8. Where it stands against Earth-GRAM

i5f_ft against Earth-GRAM 2016 on DEV, as a relative CRPS difference (negative = Tempest better):

| cell | Tempest vs GRAM 2016 |
|---|---|
| u / v 0-1 km | -6.5 / -6.6 % |
| T 0-1 / 1-5 km | -15.2 / -5.5 % |
| u / v shear 0-1 km | -4.1 / -4.3 % |
| tw spd>q90 0-1 km | -5.3 % |
| v 12-18 km, ballistic wind u (low weighting) | ties |
| **tw spd>q90 1-5 km** | **+2.6 % (the only loss)** |

Earth-GRAM 2026 (2024b with MERRA-2, run for real) scores within about 1 pt of 2024b everywhere. Against it, Tempest is ahead or tied in every cell. The single cell where GRAM 2026 leads is v 12-18 km, inside the tie band.

**The one loss is false alarms, not misses** (T46 diagnostic, WT1). In the tropics at 1-5 km, observations above the ensemble p90 happen 9.4 % of the time for sb4_ee (nominal 10 %) and about 1.5x as often for GRAM 2026. GRAM's narrower spread wins the tail score by under-forecasting the tail. For rocketry that is the wrong trade: a missed strong-wind day costs more than a delayed launch.

The variants that tried to remove this loss in climate mode all failed:
- T45, T45b and T59q (a tail loss);
- T18 (a ballistic-wind loss);
- T59o and WT2 to WT4 (spread shrink and bank scale; not confirmed out of time).

The cell is at the climate-mode input ceiling (H3a), so forecast inputs (Mode F) are the lever.

## 9. Rocketry focus

| quantity | why it matters for amateur rocketry | i5f_ft vs GRAM 2016 |
|---|---|---|
| wind 0-1 km | weathercocking off the rail, drift under the main | -6.5 / -6.6 % |
| shear 0-1 km | stability through the low layers | -4.1 / -4.3 % |
| strong-wind tail 0-1 km | go / no-go, waiver limits | -5.3 % |
| ballistic wind, low weighting | drift and landing dispersion | tie / -2.6 % |
| T 0-1 / 1-5 km | density, so apogee | -15.2 / -5.5 % |
| strong-wind tail 1-5 km | drift on high flights | +2.6 % (false alarms; fewer misses) |
| v 12-18 km, RH, polar and QBO tails | rarely matter for amateur flights | ties |

A separate "rocketry" build pays only if one arm wins these quantities by a clear margin while losing elsewhere. No arm does yet. The general model already favours the low levels. RK1, a rocketry scorecard with an asymmetric miss / false-alarm tail cost, will decide.

## 10. Process: how the next steps are ordered (MASTER_PLAN row 0ae)

1. Finish the main recipe experiments: RA24c (shear realism), I5o (one-network terrain split) and SB11s (upper RH). Keep following each line while it shows room to improve.
2. Then run the three most important non-critical-path experiments, judged by gain on the Earth-GRAM gap and on rocketry quantities.
3. Then forecast mode: the FC series and RK2 (Mode F against real Earth-GRAM with a GFS mean).
4. Then the V2 process (MASTER_PLAN §3):
   - the local programme sets the recipe;
   - a fidelity check (B1) confirms that the small model ranks arms the way the full one does;
   - a capped cluster trial;
   - a full run on two seeds, scored once.
