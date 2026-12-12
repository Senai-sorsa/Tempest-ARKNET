# Ideas already tried (condensed)

This is a short list of ideas already tried on the local bench, so reviewers do not propose them again. Outcomes here are qualitative. The numbers for every experiment are in `docs/REBUILD_LOCAL_EXPERIMENTS.md` (from 2026-12-01), `docs/ALL_EXPERIMENTS.md` (earlier) and `docs/EXPERIMENT_INDEX_2026-12-04_to_06.md`. Earth-GRAM results appear only as relative differences. `docs/WHY_THIS_STRUCTURE.md` explains the adopted design.

- **Scoring:** "Better" or "worse" means CRPS and tail scores on the development years against the previous best arm and the reference atmosphere model.
- **Status words:**
  - **adopted:** in the current recipe.
  - **tie:** no gain worth the cost.
  - **rejected:** worse in at least one gated cell.

## Generator (0-18 km column)

### Losses and architecture

| Idea | Outcome |
|---|---|
| Variogram, cold-point and jet-extreme loss terms | **adopted**, at a small weight |
| Fair variogram for small ensembles | tie |
| Spectral (along-height) CRPS term | tie |
| Low-rank level-correlated noise instead of FiLM noise | **rejected** |
| 8 samples per row in the loss | tie; tails slightly worse |
| Fully fair CRPS (alpha 1.0) | **adopted**, small gain in spread |
| Longer training (2× steps) | **adopted**; 3× saturates |
| Ballistic-wind loss term | tie |
| Strong-wind tail weight in the loss | **rejected**: trades low-level tails for shear |
| Two-seed member mixing, and a seed pool | tie, not worth the cost |

### Representativeness: balloon minus reanalysis "departure" bank

Adding sampled balloon departures to the training targets.

| Idea | Outcome |
|---|---|
| Whole-profile departures, half and full strength | **adopted** (half strength) |
| State-matched or de-meaned departures | tie |
| Extra temperature spread (scaled departures) | **adopted** only on the anomaly part, with the mean kept; by zone it is a tie |
| Extra wind spread, height-capped at 16 km | **adopted**, at a moderate factor |
| Tropical temperature spread kept at 1× below 4 km | **adopted** |
| Near-surface wind departures switched off | **adopted**: fixes the 0-1 km false-alarm tail |
| Flow-dependent wind departures | queued |

### Inputs

| Idea | Outcome |
|---|---|
| Polar-vortex driver (polar-cap 50 hPa T) | **adopted**: the largest single gain |
| Vortex driver: lagged, sub-monthly, then a faster daily window | each **adopted** in turn |
| Vortex strength (u) and annular modes, monthly | tie |
| Daily AO / AAO input | **adopted** (small) |
| Station wind climatology (mean and SD) as inputs | tie: the information is already in the statics and climatology inputs |

### Balloon fine-tune: start from the best model, train on real IGRA soundings at or before 2021

| Variant | Outcome |
|---|---|
| Balloon u / v / T at all heights | **rejected**. Low-level wind improves, but sonde-minus-reanalysis T above 1 km biases the free-troposphere T. |
| Balloon targets only at or below 1 km | **rejected**. It keeps the low-level wind gain without the T bias, but it narrows the ensemble (under-dispersion) and blurs the tropopause. |
| The same, plus distillation to the frozen best model | **rejected**: does not restore the spread or the tropopause |
| Balloon u / v at all heights, departure bank on T only | **adopted** (first candidate that kept the wind gain without the T bias) |
| Departure-bank scale: wind ×0.5 / ×0.8, T ×1.5 / ×1.7 | wind changes tie; T ×1.7 **adopted** |
| T bank with its extra part smoothed along height (1 km, then 500 m) | **adopted** (500 m): T calibration reaches the finite-ensemble nominal, T vertical spectrum close to the balloons |
| Strong-wind tail weight on the balloon targets | tie (inside seed noise), not adopted |
| Balloon humidity (dew-point depression) departures in the bank | **rejected**: humidity improves only slightly and low-level u / v / T get worse |
| Same recipe trained only to an earlier year and scored on later years | wind gain holds out of time |

### Observation-site heads and inputs (frozen trunk)

| Idea | Outcome |
|---|---|
| Zero-initialised, altitude-decayed terrain head on a frozen trunk, grid elevation only | **rejected**: inert, nothing to learn |
| The same head fed the true station elevation (trunk still sees the grid elevation) | **null**: the head did not move from zero in training; output equals the base model. Not evidence against true elevation; the head needs a start it can learn from |
| k-nearest analog ensemble in the model's input space | diagnostic only: no sharper than the generator, so climate-mode inputs are near their ceiling for 1-5 km wind

## Mode F (0-10 day forecast head)

| Idea | Outcome |
|---|---|
| Log-score weight in the loss | small weights **adopted**; larger weights plateau |
| Climatology prior as an input | **adopted** |
| Wider network, dropout, cosine schedule, memory-lean inputs | **adopted** |
| Lead-dependent gate toward the climatology prior | small gain; being ported |
| Fine-tune on IGRA balloon residuals | **adopted** as a separate site head; first positive skill for low-level strong winds at short leads |

## Other checks

| Check | Outcome |
|---|---|
| Reference-model climatology (MERRA-2 mean / SD bins) used as a Gaussian ensemble | tie with the older reference version |
| Mode F against "deterministic forecast + reference-model SDs" | Mode F better in every scored cell |
| A station's own 1991-2020 sounding climatology at 0-1 km | the gap is now about halved by the balloon fine-tune, but the station climatology is still ahead for low-level wind and humidity. This is the current focus. |
| NASA Earth-GRAM 2026 (newest public version) against the 2024 version, same bench | about equal everywhere; conclusions from the 2024 comparison carry over |
| Time-correlated draws (noise chained between calls) | **adopted** as an opt-in `chain=` option; better on 6-12 h differences than independent draws |
| Auxiliary profile override (move the mean onto a user profile, keep spread) | **adopted** as an opt-in `aux=` option |
| Vertical power-spectrum score against balloons | built; the reference model is too noisy at 1-3 km wind, ours is within a small margin of the balloons |
| Tropopause-relative height coordinate | **rejected** early: much larger T spread |

## Added 2026-12-06 (experiments from 2026-12-04 to 2026-12-06)

| Idea | Outcome |
|---|---|
| T bank x1.7 capped at 10 km, plus the EESC input (SB2, SB4) | **adopted** (base sb4_ee) |
| Balloon fine-tune on top of the sb4 base (T59 line) | **adopted**. The gain is real out of sample (B5f: trained to 2018, scored on 2019-21) |
| Stratosphere anchor to the pre-fine-tune base from 11 km, 4.5 km taper (SB11b to SB11n, 13 lettered rungs b..n plus seed checks) | **adopted** as SB11n. It fixed the QBO-easterly and polar upper tails |
| Upper RH via the anchor (SB11o, SB11r) | open: gains on GRUAN, loses on IGRA. SB11s next |
| Terrain statistics, then directional slope at about 8 and 25 km (I5c, I5d, I5e, I5f) | **adopted** as I5f. Rough-terrain u / v 0-1 km improved, all-domain neutral |
| Slope-tensor diagonal plus a 25 km TPI (I5h); upslope wind (I5g) | rejected |
| Terrain second moments with upslope wind (I5i), split by height across two networks (I5n) or by a faded head (I5o) | open. I5i gains on rough terrain but costs upper T; I5o is running |
| Shear energy-score term (RA24 at 0.1 / 0.3; RA24c at 1.0 / 3.0) | null at the low doses; RA24c running |
| Area-balanced fine-tune weights (RA40); location-only bias head (RA44) | null; rejected |
| Transfer of the station-specific gain to unseen stations (RA38) | does not transfer; the terrain inputs (RA38c) partly do |
| 1-5 km strong-wind tail: tail loss (T45, T45b, T59q), ballistic loss (T18), spread shrink or bank scale (T59o, WT2 to WT4) | all rejected or not confirmed out of time. The loss to Earth-GRAM 2016 comes from false alarms and sits at the climate-mode input ceiling (H3a) |
| Seed noise on the bench (T40) | at most 0.8 % per cell, so effects under about 1 % are not chased |

## Added 2026-12-07

| Idea | Outcome |
|---|---|
| Upper RH via the anchor at a 0.25 RH mix (SB11s) | **adopted** |
| Post-hoc spread x1.1 for the layer-mean wind above 2 km (RA63b) and density at 5 km (DN1b) | **adopted**; per-season density factors (DN1c) rejected |
| Learned terrain head (RA75a-e: flow state on/off, physics-only inputs, weight decay 1e-2 / 1e-1, held-out-station early stop) | rejected, line parked: on-network gain only, leave-out never better than no head |
| Fair variogram term (RA78c), inversion-tail loss (RA78e) for near-surface inversions | rejected: ERA5 targets lack the inversions |
| Balloon T departures up to 1 km in the fine-tune targets (RA78f) | partial: inversions return, members 0.3-0.55 K warm; de-biased version (RA78g) running |
| Lapse-rate hinge penalties (RA23a-f), dry convective adjustment (RA23g) | rejected as training terms; post-hoc adjustment kept as a score-neutral realism option |
| Launch-day observation head on real obs (RA77b, g, h, i, j); EnKF increment as input (RA77c) | candidates (opt-in): RA77i for real obs, RA77b for exact obs; RA77c deferred |
| BUFR high-resolution 0-2 km soundings in the fine-tune (BUFR1 A/B) | tie, not adopted |

## Added 2026-12-12

| Idea | Outcome |
|---|---|
| Mode F retrain ladder: conv 64, init from plain, T / RH 12-18 km loss weights, bounded RH head, lr 3e-4 / 2e-4 / 1.5e-4 (0n9-0nn) | **adopted**: conv 64 + init + lr 2e-4 + T x3 + bounded RH |
| Weight averaging (SWA) in the ladder (0ni, 0lr B5) | rejected: no change |
| Single full-size recipe net; training from scratch (0no-0ns, 0nq) | rejected: splits across seeds; scratch loses short leads |
| Two-seed ensemble of the recipe net (0nt) | **adopted** (`mf2r_rec_ens2`); 4 members add nothing |
| D5 mix with lead-shared weights (0ny v1, v2); clim arm at 0-2 days, also with the recipe (0nz) | rejected: 24 h aloft cost on GFS inputs. Lead-banded, Q off at 0-2 d (v3) **adopted** |
| Lead-basis inputs (A1), column weight 1-5 km (F2), RH drop above a height (C2), bounded RH alone (B4), explicit shear / lapse inputs (CON-24) | rejected, closed |
| Student-t mix on the CRPS path (I12b) | rejected for CRPS; kept for the 99 % envelope |
| Card pair: convective adjustment x Gaussian reorder (block H, 4 arms) | rejected: low-Ri excess returns |
| Fine-scale time law in coherence (0mf) | rejected; re-tie variant kept opt-in (0mn) |
| Sub-grid T' (0m9) | fails 10-18 km; opt-in below 10 km |
| 18 km seam (0m1, 11 variants), LLJ (0ly), T' GW coupling (0lx), patchy turbulence (0lw), balloon-rank reorder (0lq, 13 variants) | rejected / open |
| Tropopause next-level rule retrain (AUD-105, 0mt K6) | no win; opt-in only |

## Added 2026-12-10

| Idea | Outcome |
|---|---|
| Cross-height coupling target: corr-match loss on pre-splice data (GX22d), spread-skill counterweight (GX22g), u/v-only pairs (GX22h), no frozen-base T splice above 11 km (GX22k) | **adopted** as GX22k (seed 100) |
| Cross-band variogram (GX22 v1), cross_corr on model output (GX22b), cross weight 0.1 (GX22i), low-level cross term (GX22j) | rejected |
| Deep supervision (GX17, weights 0.3 / 0.1 / 0.03, seed twin) | rejected: no cell better, seed twin also fails |
| Station-climate width inputs to the generator (GX-CS1, 2 variants) and its premise check (PX1) | rejected, closed as a dead end: ties everywhere |
| Dispersion by diurnal x season (VS1) and wind regime (VD1) | rejected: no stratum is off on both 2021 and DEV |
| Station-climate member swap below 1 km (VM1 arm B) | pass on v 0-1 km; post-hoc variants (VM2) cost vario and shear, closed. CM1c (whole-profile mix) is the adopted form |
| Mean shrink of u and v at all heights (RV1 V3), whole-profile station-climate mix (CM1c) | **adopted** in the final stack |
| Latitude-aware (WGS84) IGRA heights (C8, opt-in `--lat-aware`) | ready for the freeze retrain; shifts under 0.5 K, signs right |
| Durban warm low-level bias (A8) | closed: specific to 2025, not present on DEV; no fix |

