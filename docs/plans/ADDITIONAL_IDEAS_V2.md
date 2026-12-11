# Additional ideas for Tempest 2 (written 2026-12-01)

Ideas that are **not** in `MASTER_PLAN.md` or `REBUILD_PLAN.md`. They are candidates, not plan items: none starts without the user, and each one follows the MASTER_PLAN §3 order (local bench first, gate written before scoring).

**The goal does not change:** the same tool, made more accurate. Ratings follow that goal.

| Rating | Meaning |
|---|---|
| ★★★★★ | Directly makes the model more accurate or better calibrated. Low risk. |
| ★★★★ | Likely accuracy gain, or measures accuracy on what matters, with no effect on the model. |
| ★★★ | Helps analysis or interpretation, and does not touch the model's output. |
| ★★ | A new feature with little accuracy value, or a real risk of being misread. |
| ★ | Could make the model's general accuracy worse. |

Rule for any idea that touches training: it ships only if it passes the "not worse than 1.001" check (gate §5.11).

## Summary (best first)

| # | Idea | Kind | Rating |
|---|---|---|---|
| 1 | Mix members from two training seeds | accuracy / calibration | ★★★★★ |
| 2 | Aircraft profiles (AMDAR, Mode-S EHS) as truth and training data | accuracy | ★★★★★ |
| 3 | Add training points where the model fails | accuracy (unseen places) | ★★★★ |
| 4 | Score and calibrate on the vehicle's weighted wind (ballistic wind) | measures what moves the vehicle | ★★★★ |
| 5 | Aeolus satellite winds as truth | accuracy, 18–30 km winds | ★★★★ |
| 6 | ERA5 uncertainty ensemble (EDA) as a spread target | calibration | ★★★ |
| 7 | Wind profiler networks as 0–5 km truth | accuracy near ground | ★★★ |
| 8 | Learned clear-air-turbulence probability from aircraft EDR | turbulence layer | ★★★ |
| 9 | Separate "the atmosphere varies" from "the model is unsure" | interpretation | ★★★ |
| 10 | Paired comparisons with the same noise | analysis | ★★★ |
| 11 | Rare-failure search in noise space | analysis | ★★★ |
| 12 | Post-flight reconstruction of the atmosphere flown through | analysis + own truth data | ★★★ |
| 13 | Launch-commit probability and value of an extra balloon | interpretation | ★★★ |
| 14 | What-if scenarios from climate-index inputs | feature | ★★ |
| 15 | Live in-flight landing prediction | feature | ★★ |
| 16 | Per-vehicle fine-tune on the weighted-wind loss | training | ★ |

---

## Accuracy

### 1. Mix members from two training seeds — ★★★★★
- **What.** At run time, pool the members of two independently trained seeds.
- **Why.** The difference between seeds is model uncertainty, and it is largest outside the training domain. The largest flaw today is under-dispersion: the 5–95 % miss rate is 0.18–0.23 against a nominal 0.10.
- **Cost.** One bench run if both checkpoints exist. `results/G3/generator_global_studt_s0.toml` and `s100.toml` suggest they do; check that both are on the laptop.
- **Risk.** Low. It doubles the inference cost. It is rejected if any cell gets worse.
- **Test.** DEV 2022–23 on the bench, against one seed: CRPS per variable × band, miss rate 5–95, variogram.

### 2. Aircraft profiles (AMDAR, Mode-S EHS) — ★★★★★
- **What.** Climb and descent profiles of wind and temperature from airliners at airports: millions of profiles, against about 1,000 balloon stations.
- **Why.** E6 showed that balloon-scale spread (gap A6) cannot be borrowed from neighbouring stations. Aircraft profiles cover many sites with no balloons, so they serve as truth for unseen places (A11) and as a second departure bank for T6a.
- **Cost.** Data access is the main question (WMO/NOAA MADIS AMDAR; Mode-S EHS varies by country). Large.
- **Risk.** Aircraft temperatures have known biases; correct them before use. Profiles stop near cruise altitude (about 12 km).
- **Test.** First as truth only: score 1.001 against AMDAR at about 20 airports far from IGRA stations. Use it in training only if the gap is real.

### 3. Add training points where the model fails — ★★★★
- **What.** Use the per-region error from the leave-region-out test (B3) to choose where to add the next training points, instead of a uniform HEALPix 32 grid.
- **Why.** G4 failed in specific places (Antarctic interior, ocean moisture, surface pressure at held-out stations). Points targeted there are likely to fix more per GB than densifying everywhere.
- **Cost.** Local on the mini model: a B3-style run with and without targeted points.
- **Risk.** Low, but keep the locked holdout places out of the selection, or the G4 result stops being honest.

### 4. Score and calibrate on the vehicle's weighted wind — ★★★★
- **What.** A rocket's landing point depends on a weighted integral of wind over height (the ballistic wind). Add CRPS of that integral to the bench, with 2–3 standard weighting curves, and allow spread calibration on it.
- **Why.** It turns "beats Earth-GRAM on CRPS" into "beats Earth-GRAM on what moves the vehicle". It is a stronger flight-impact claim than the B6 check, and it does not change the model.
- **Cost.** Small: one metric in `rebuild_exp` and the gate table.
- **Risk.** None as a score. Calibrating on it is optional and is gated like any calibration.

### 5. Aeolus satellite winds — ★★★★
- **What.** Global wind profiles from 2018 to 2023, to about 30 km, including oceans.
- **Why.** The only global wind observations in the 18–30 km gap ("winds above 18 km are barely observed", REBUILD_PLAN §7), and over the oceans where balloons are missing.
- **Risk.** It measures one wind component along the line of sight, with errors of about 3–5 m/s. Use it as truth for scoring, not as a training target.
- **Cost.** Medium: the ESA L2B product, and code to project model u and v onto the line of sight.

### 6. ERA5 uncertainty ensemble (EDA) as a spread target — ★★★
- **What.** ERA5's 10-member ensemble of data assimilation gives the analysis uncertainty, which differs by region.
- **Why.** It is a different route to fix under-dispersion from T6a, and it reaches places with no balloons.
- **Risk.** EDA spread is analysis error, not balloon-scale variability. It may push spread in the wrong places, and it overlaps T6a. Test only as one more arm next to T6a, not as a replacement.

### 7. Wind profiler networks — ★★★
- **What.** Continuous radar wind profiles from 0 to 5 km (the NOAA network, the European CWINDE network, the Japanese WINDAS network).
- **Why.** Dense truth for near-ground wind and shear (gap A4), at hourly resolution.
- **Risk.** Regional coverage only (US, Europe, Japan); rain contaminates the data. Use it as truth for scoring.

### 8. Learned clear-air-turbulence probability — ★★★
- **What.** Learn the probability and intensity of clear-air turbulence from aircraft in-situ EDR reports, as a function of the sampled profile. It replaces the fixed Richardson-number rule in `tempest_weather/flight/dryden.py`.
- **Why.** Earth-GRAM's patchy turbulence model is also fixed. Here it is data-driven.
- **Risk.** Low for the main model: a separate small head like `whead.py`, so the generator is not touched. EDR data access is uncertain.

---

## Interpretation and analysis (do not change the model's output)

### 9. Separate "the atmosphere varies" from "the model is unsure" — ★★★
- **What.** Report two spreads: the spread within one seed (the atmosphere) and the spread between seeds (the model). Builds on #1.
- **Why.** A range-safety reader can see whether a wide impact ellipse comes from the weather or from Tempest, which supports the validation report (A10). It also gives a data-driven "unsure" flag next to the AOA flag.

### 10. Paired comparisons with the same noise — ★★★
- **What.** Draw both options of a trade study (pad A vs B, 10:00 vs 14:00, two designs) with the same noise vectors.
- **Why.** The model maps noise to profiles smoothly, so the members are paired. The difference between options then has much lower variance: design trades need fewer simulation runs.
- **Cost.** Small: a seed or noise argument in the API, plus a test that the pairing really lowers variance.

### 11. Rare-failure search in noise space — ★★★
- **What.** Search the model's noise input, which has a known probability, for the most likely atmosphere that causes a given failure, and use importance sampling to estimate P(failure) with far fewer runs.
- **Why.** Range safety cares about 1-in-10,000 events. Earth-GRAM's random perturbations have no gradients and no usable probability.
- **Risk.** The answer is only as good as the model's tails, and those are too narrow today (1–99 % misses 0.054–0.069). Do it only after calibration is fixed, or it gives false confidence. It needs the PyTorch model, not the INT8 bundle.

### 12. Post-flight reconstruction — ★★★
- **What.** Use the vehicle's GPS and IMU data as wind measurements, with the model as the prior, to estimate the atmosphere the vehicle actually flew through.
- **Why.** It helps when investigating an anomaly. Comparing that estimate with the prediction also gives the project its own truth data from each flight.
- **Cost.** Medium. The conditioning code exists (`TempestFlightSimEngine.condition_on_observations`); it needs a wind-from-trajectory step.

### 13. Launch-commit probability and value of an extra balloon — ★★★
- **What.** At T−6 h, report P(all wind and weather launch limits are met at T−0), and how much an extra balloon at T−3 h would narrow it.
- **Why.** It turns `launch_window` from "which hour" into a decision tool. It is only as good as mode F and the calibration, so it adds no accuracy of its own.
- **Risk.** The user's launch limits are still placeholders (`tempest_weather/ranking.py`).

---

## Features with little accuracy value

### 14. What-if scenarios from climate-index inputs — ★★
- **What.** Set the climate indices by hand ("strong El Niño winter", "disrupted QBO", a later year for a warming trend).
- **Why lower.** It adds no accuracy. Settings outside the training range are extrapolation, and a future year can be misread as a forecast. If it is built, flag every output as a scenario.

### 15. Live in-flight landing prediction — ★★
- **What.** During descent, update the remaining wind profile from the measured drift and predict the landing point live.
- **Why lower.** A new real-time, safety-relevant product outside the tool's job. Its post-flight half is #12, which carries most of the value.

## Could hurt accuracy

### 16. Per-vehicle fine-tune on the weighted-wind loss — ★
- **What.** Fine-tune the generator on CRPS of one vehicle's weighted wind.
- **Why lowest.** It trades general accuracy for one vehicle, splits the tool into per-vehicle models, and breaks the "not worse than 1.001" rule easily. Use #4 (score and calibrate) instead. A **generic** weighted-wind term inside the main loss (like `derived_weight`) is acceptable to test as a T-arm; that version would rate ★★★.

## Suggested order
1, 4, 3, then 2 and 5 (data access first), then 6–8 as T-arms or truth sets. Do 9–13 after the R4 calibration passes, because they depend on calibrated tails.
