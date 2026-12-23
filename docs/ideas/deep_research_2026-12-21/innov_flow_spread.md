# Does the recent flow predict the spread, the tails or the layer correlation?

CPU checks only, no gate. Marks: [M] measured here, [I] inferred.

**Answer: practically no.** The signal exists on ERA5 but is worth less than 0.1 % CRPS. The one look at DEV 2022-23 failed the preset rule. What the flow still holds beyond the mean shift is in the **mean** (last table), not in the spread.

## What was done

- Predictors: 20 lagged patterns (mean of days t-9..t-5 of z500, u850, u200), plus 13 lagged local values of the 10-degree cell.
- Targets: ERA5 daily residuals after the linear mean model, at 544 places. Fit on years up to 2018, choices on 2019-21.
- Placebo: the same predictors from other years, same calendar day.
- 2019-21 numbers are slightly optimistic, because penalty and strength were chosen on those years.

## Spread: CRPS change in %, negative = better [M]

ERA5 2019-21 (patterns + local values, month-block 95 % interval) and balloons of DEV 2022-23 (1056 cases, 44 stations, draws a / b / c).

| cell (km) | ERA5 2019-21 | DEV a / b / c |
|---|---|---|
| u 1-5 | -0.025 [-0.031, -0.019] | +0.01 / +0.02 / +0.01 |
| u 5-12 | -0.024 [-0.037, -0.012] | -0.01 / -0.01 / 0.00 |
| u 12-18 | -0.037 [-0.059, -0.018] | +0.02 / +0.01 / +0.01 |
| v 1-5 | -0.038 [-0.044, -0.031] | -0.02 / -0.03 / -0.02 |
| v 5-12 | -0.065 [-0.079, -0.052] | -0.04 / -0.03 / -0.05 |
| v 12-18 | -0.092 [-0.126, -0.060] | -0.12 / -0.12 / -0.12 |
| T 1-5 | -0.046 [-0.057, -0.038] | -0.09 / -0.08 / -0.08 |
| T 5-12 | -0.051 [-0.075, -0.033] | +0.02 / +0.01 / +0.01 |
| T 12-18 | -0.049 [-0.076, -0.026] | +0.01 / +0.01 / +0.02 |

**Pass rule, written before DEV was opened:** at least one cell at -0.3 % or better with a station-block interval below 0 on each draw; no cell more than 0.2 % worse with an interval above 0; the winner beats five placebos. **Result: FAIL.** No cell reached -0.3 %, none got worse.

- Closest cell: v 12-18, draw a [-0.25, -0.01], b [-0.26, +0.00], c [-0.26, -0.00]. The draws share one ensemble mean, so they are not three independent confirmations.
- The predicted spread moves by only 3-6 % (sd of the log factor on ERA5). For a Gaussian, a spread error eps costs about 0.25 eps^2 of CRPS, so this can only be worth about 0.02-0.1 % [I].
- Slope of balloon log(error^2 / variance) on the prediction (1 = right, 0 = nothing): v 1-5 1.07, v 12-18 0.86, T 1-5 1.38, intervals above 0. The other six are 0.29-0.71 with intervals that include 0. This fits a real but tiny signal.
- Balloons 2019-21 (inside the nets' training years, description only): -0.06 to +0.06 %.
- Patterns of the **same day** (not usable) give only -0.024 to -0.115 % on ERA5, so the 5-day delay is not the main limit.
- 1500 random non-linear features: -0.006 to -0.038 %, no better than linear.

## Skew, tails, layer correlation [M]

ERA5 2019-21, change in % of the **squared error of the target** (not CRPS), patterns only.

| target | result |
|---|---|
| skew | -0.005 to -0.017; T 1-5 -0.093 [-0.122, -0.065]; T 12-18 -0.044 [-0.153, +0.041] |
| tails (4th moment) | -0.036 to +0.005 |
| layer products (700x300, 300x100 hPa) | -0.06 to -0.29, all intervals below 0; largest v 300x100 -0.286 [-0.409, -0.170] |

Local values add nothing to skew or tails. The predicted layer product moves by an sd of only 0.03-0.07, against a target sd of 1.1-1.2. This was not applied to the members.

## What is left in the mean [M]

Added after the DEV look. ERA5 2019-21 only: change in % of the squared error that remains **after** the linear pattern shift. CRPS moves by about half of it [I].

| cell (km) | local values, own slopes per place | its placebo | products of 6 patterns |
|---|---|---|---|
| u 1-5 | -0.39 [-0.52, -0.27] | +0.04 | -0.01 |
| u 5-12 | -0.82 [-1.00, -0.62] | +0.04 | -0.01 |
| u 12-18 | -1.32 [-1.69, -0.91] | +0.12 | 0.00 |
| v 1-5 | -0.09 [-0.12, -0.05] | +0.01 | +0.01 |
| v 5-12 | -0.06 [-0.11, -0.02] | +0.01 | 0.00 |
| v 12-18 | -0.13 [-0.19, -0.06] | 0.00 | -0.01 |
| T 1-5 | -1.05 [-1.30, -0.80] | +0.02 | -0.01 |
| T 5-12 | -1.91 [-2.58, -1.24] | -0.02 | -0.02 |
| T 12-18 | -1.04 [-1.66, -0.46] | +0.19 | -0.03 |

- Products of patterns: every interval includes 0.
- Random non-linear features of patterns + local values, pooled over places: -0.01 to -1.31, no better than the linear local fit. So the extra comes from the **local values**, not from non-linearity.
- The penalty was picked per cell on the scored years, separately for the real and placebo rows.

## The most that feeding the patterns into the net could add over the plain mean shift

Through spread, tails and layer correlation: about 0.1 % CRPS or less per cell, because the lagged flow moves the predicted spread by only a few percent and CRPS reacts to the square of that; even same-day patterns reach only about 0.1 % [M on ERA5 for the forms tested, I for a net]. Through a better mean, the 20 patterns alone also look used up: their products add nothing measurable [M]. The real remainder is in the lagged **local** values: 0.4-1.9 % of squared error for u and T, about 0.1 % for v, so roughly 0.2-1 % CRPS for u and T on ERA5 [I]. That does not need a net: a linear term with its own slopes per place already gets it, and a net has to learn the same thing from far fewer balloon cases. On balloons expect less, since they carry small-scale noise that ERA5 lacks, and part may overlap with the balloon update (dr.31) [I]. A net could still find a form not tried here, so this is an estimate, not a proven ceiling. Suggested next step: test lagged local values as an addition to the **mean** shift under a new preset rule, and drop the spread idea.

## Not done

- The leftover-mean result was not tested on balloons or DEV.
- No full gate and no full post stack (base: today's stack + mean shift). No RH or joint scores.
- No spread model fitted on balloons, no net trained, no other lags or pattern counts, no lagged v (not in the cached fields).
- DEV has been looked at often in this project; this adds one more look.

Scripts and logs: `scripts_innov_flow_spread/` (`fit_era5`, `nonlinear`, `dev_look`, `leftover_mean`). `nonlinear_nosklearn.log` is a failed first start (missing package), path shortened by hand.
