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
| The same, plus distillation to the frozen best model | running |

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
| A station's own 1991-2020 sounding climatology at 0-1 km | still better than our generator there. This is the current focus. |
