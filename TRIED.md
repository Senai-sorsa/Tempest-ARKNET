# Ideas already tried (condensed)

This is a short list of ideas already tried on the local bench, so reviewers do not propose them again. Outcomes are qualitative. Numbers, logs and case lists are kept privately.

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
