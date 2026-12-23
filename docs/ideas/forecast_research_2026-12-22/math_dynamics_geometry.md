# Mathematics 2: dynamics, differential equations, geometry, Lie groups, topology, calculus of variations

Scripts and logs: `scripts_math_dynamics/`. Fit 2021, score 2022, truth = ERA5, u / v / T only, raw net output without the balloon layers. Minus = better. "Dull" is explained per test. All intervals resample whole valid times (60 in 2022).

## 1. Bottom line
- **No breakthrough on the main score.** The best result here on it is older runs of the same valid time: -0.1 to -2.7 % CRPS by cell on days 3-8.
- **A real fault, repairable without training:** members have too much shear, because one correlation table serves the whole globe. A table per lead and zone cuts the CRPS of the largest 1 km wind shear by 8.2 % (days 3-9) and 14 % (day 9). Single-place scores do not change, and thin-layer scores change by 3 % at most.
- **The geometric idea fails.** Stretching, turning, scaling or sideways-moving the forecast profile says nothing about the shape of its error beyond a placebo.

## 2. Findings

### Test A: error shape from the tangent directions of profile transformations (theorems 6, 7, 13; `tangent.py`)
Correlation of the residual = fixed part + directions computed from today's forecast (height shift, turn, amplitude, thermal-wind T), or from the difference to yesterday's run ("lag"). Marginals unchanged. Dull = own table per lead x zone.
Rule set before: >= 2 % in >= 3 of 6 shear and layer-difference cells on days 3-7, and twice the placebo. **FAIL** (measured, 5 variants).
- Geometric directions: same score as the placebo to within 0.05 % in every cell on days 3-7. They are given 0-2 % of the wind variance and 7-9 % of the T variance, and so is the placebo.
- Lag directions: they hold 16-19 % of the residual variance against 1-4 % for the placebo. So **the error does line up with the difference between runs** (Oseledets in spirit). It buys at most 0.6 % CRPS over the same table without them, and nothing useful over the dull table.
- One caution: the tangent arms used one global table plus directions, the dull one a table per zone. Test E repairs this and agrees.

### Test B: older runs of the same valid time (theorems 1, 2, 16; `lag.py`)
Runs started 24 h and 48 h earlier; dull = shift and scale per lead x height. Four variants (slope, 30 patterns, spread, patterns + spread) and a placebo.
Rule: >= 2 % in >= 4 of 12 cells at some lead of days 3-8. **Passes only narrowly:** at day 8, exactly 4 cells, in two variants; every other lead fails. With 4 variants x 6 leads tried, treat this as "small and real", not as a win.
- Patterns + spread: -0.1 to -2.7 % over days 3-8, best at 0-1 km on days 7-8 (-2.0 to -2.7 %). Placebo: 0 to +0.3 %.
- The net should move 14-22 % of the way toward yesterday's run. Spread alone gives 0.1-0.5 %.
- Size agrees with the closed test BR13b (-0.7 to -1.6 %). A straight-line use will not reach 5 %.

### Tests C and E: shape of drawn members (theorems 8, 10, 11; `extremes.py`, `extremes2.py`)
50 members per case, 1500 cases per lead (E). C mixed two effects; E repaired it, with new rules written before the run but after C had been seen on 2022.

CRPS change against the served table, mean of days 3-9 (* = interval off 0):

| Arm | Jet speed | Jet height | Cold point T | Cold point height | Largest 1 km shear |
|---|---|---|---|---|---|
| Served, output recalibrated | -0.3 | +3.5* | -0.8* | 0 | -5.6* |
| **Own table per lead x zone** | -0.4 | -1.1* | +0.2 | -1.3* | **-8.2*** |
| Own table, output recalibrated | -0.4 | +1.6* | -0.8* | -1.3* | -10.5* |

- Rule for the zone table (>= 5 % on largest shear): **PASS.** By lead: -2.1, -3.8, -5.2, -7.0, -14.0 % (days 1, 3, 5, 7, 9). A plain recalibration of the output gets only about half.
- Rule for random warps or tangents (>= 3 % over the recalibrated zone table in 2 of 5 outputs): **FAIL**, 0.0 to +0.2 %. Truly moving the profile and its linear form score the same.
- Unstable layers, share with Ri < 0.25 above 1 km:

| Day | Truth (ERA5) | Served | Zone table |
|---|---|---|---|
| 1 | 0.11 % | 0.28 % | 0.29 % |
| 5 | 0.14 % | 1.02 % | 0.74 % |
| 9 | 0.15 % | 2.61 % | 1.41 % |

**Cause** (`copula_check.py`): the served table matches the globally pooled residuals well, so it is not a wrong fit. But at day 9, over most of the column above 1 km, neighbouring heights are 2-4 times less alike in the tropics than in the northern extratropics. The pooled table gives mid-latitude columns, where the spread is large, tropical roughness.

### Test D: what should the table depend on? (`zones.py`)
Closed-form scores against the served table; rule: >= 5 % in >= 3 of 6 cells on days 3-7. **FAIL**: at most -2.1 % on days 3-7 and -3.3 % at day 9 (1 km shear). Layer differences and means gain under 0.4 %.
- Six latitude groups are best (log score -13 to -23 nats per column), then zone x spread. Season adds nothing. Own lead without zones gives a tenth to four fifths of the zone gain, depending on the day.
- `gap_and_faults.md` 3.4 found the same small gain on single-place scores. The two agree: the fault shows in the **largest** value over a column, not at a chosen height.

## 3. Ranked ideas

**1. Correlation table per lead and latitude group (post-processing, no training).**
- *Changes:* the copula in `tables.npz`: per lead, six latitude groups, instead of four global tables. `math_algebra_discrete.md` T1 and `gap_and_faults.md` D add the hemisphere mirror for v; one table should do both.
- *Mechanism:* pooling mixes rough tropical and smooth mid-latitude errors.
- *Size:* largest shear -8 % (days 3-9), -14 % at day 9 (measured with 3 zones; six groups not yet measured on this output). Main score: 0 by construction.
- *Kill test:* with the balloon layers on and balloons as truth, largest-shear CRPS must drop >= 3 %. *Cost:* minutes to fit, small code change.
- *May get worse:* **balloons have more fine shear than ERA5**, so smoother members could be worse against them. Check this first. Also possible jumps at group edges; blend across latitude.
- *Closest:* 0ls (map toward balloon correlations); T5 in `atmosphere.md` tests the same idea on layer outcomes.

**2. Change of task: forecast column extremes directly (sideline spec).**
- *What:* largest 1 km shear, jet speed and height, cold point get their own calibrated distribution, trained on CRPS of the output itself, with members then drawn to agree with it.
- *Why:* a maximum is not linear, so good marginals do not give a good maximum. A two-number recalibration already gives another 2.5 % on largest shear after idea 1 (10.5 against 8.2).
- *Pass rule:* >= 5 % over idea 1 + recalibration, on >= 2 of 5 outputs, days 3-9, both seeds. *Cost:* one small head on frozen features, 1-2 GPU hours (guess).
- *First cheap check:* regress the 2021 residual of each output on served sd, lead, latitude and forecast shear; stop if it gains < 2 % on 2022.
- *May get worse:* members and the direct forecast can disagree. *Closest:* `extremum-warp` (moves the height axis; tests C and E speak against that route for Mode F).

**3. Older runs as a second input column (sideline spec).**
- *What:* feed the 24 h and 48 h older runs through the same conv layers and let the net learn when they help. *Why:* test B; the error lines up with them.
- *Pass rule:* >= 2 % in >= 6 of 16 cells on days 5-10 over the same net without them; stop if it only repeats the 1-2 % of the straight-line fit. *Cost:* one training per seed, and a cache of older runs in service.
- *Expected size:* 1-3 % (inferred). *Closest closed idea:* BR13b and the lagged-input variants. The only new part is the nonlinear use, so rank it low.

**4. Timing error (sideline check, theorem 5).** Use the same run at +-6 h around the valid time as a direction or input. Not testable on this sample (valid times are 6 days apart). *First check:* one month with neighbouring hours; stop if the tendency explains < 5 points of residual variance above a placebo. Test A lowers my expectation.

## 4. Killed ideas
- Flow-dependent correlation from tangents of the forecast profile (A, E): equal to placebo.
- Members made by random height warps (C, E): 0 %.
- Season-dependent correlation table (D): 0 % on top of zone.
- Spread from the difference between runs (B): 0.1-0.5 %.
- Pooled refit of the table per lead only (D): <= 1.1 %.
- Not repeated, closed before: logistic error-growth router (0ow), lead basis.

## 5. Open questions
1. Does the zone table also win against balloons, with the balloon layers on? It decides idea 1.
2. Even with the zone table, unstable layers are about 9 times too common at day 9. What is left: the Gaussian shape, or roughness that varies inside a zone?
3. 2022 has now been looked at by five tests here; the 8 % needs a confirmation on data not used in this folder before it is adopted.
4. Local dimension of the large-scale map as a predictability number (theorem 3) needs maps and was not tested.

**Sources.** Read in part: Jankov, Gregory, Ravela, "Partition of Forecast Error into Positional and Structural Components" (NOAA repository 30970; excerpts): displacement is about 50-70 % of sea level pressure error variance at 12-84 h. That is horizontal displacement, which one column cannot see. Faranda et al. 2019 (PMC6428824; read through an automatic summary): local dimension. Ott et al. (physics/0203058; excerpts): low local dimension of ensemble differences. Search summary only: Patil et al. 2001; Ravela, Emanuel and McLaughlin 2007; Plu 2013. The theorems below are textbook statements from memory unless a source is named.

## 6. Theorem list (18)

"Holds?" says whether the assumptions are met in our problem. "Tested" points to section 2.

| # | Theorem, in plain words | Object here | Holds? | What it gives |
|---|---|---|---|---|
| 1 | **Takens embedding.** Enough delayed readings of one quantity rebuild the full state of a deterministic system. | Older runs for the same valid time, seen from one column | Only in spirit: noise, very high dimension, delays far fewer than 2d+1 | Older runs carry hidden state. Tested (B) |
| 2 | **Oseledets.** Small errors grow along fixed ordered directions, at fixed mean rates. | Shape of the residual, growing with lead | Holds for the global model and tiny errors; one column is a projection, and errors at days 5-10 are not tiny | Residual should line up with flow-dependent directions; differences between runs are a cheap stand-in. Tested (A "lag", B) |
| 3 | **Extreme value law for recurrences** (Freitas-Freitas-Todd, Faranda). Closeness of near-repeats of a state follows a generalised Pareto law whose scale gives the local dimension, and whose clustering gives the persistence. | Local predictability of today's column | Asymptotic; needs a long archive and a large map, not one column | A per-day predictability number with no ensemble. Published for sea level pressure maps (local dimension about 12-13 over the North Atlantic); the paper read gives no size for the link with spread. Needs maps: not tested |
| 4 | **Koopman.** A nonlinear system is linear when it acts on functions of the state. | Residual at lead L to lead L+1 | Always true, but infinite-dimensional; truncation is the whole problem | A linear state model across leads. The lead basis tried before is the closest closed idea |
| 5 | **Shadowing lemma.** Near a noisy path of a hyperbolic system runs a true one, possibly with a shifted clock. | "Right weather, wrong hour" | Atmosphere is not hyperbolic; shadowing holds for limited time | Timing error as one more tangent direction (the same-run tendency). The sample has no neighbouring valid times, so not testable here |
| 6 | **Noether.** Each continuous symmetry gives a conserved quantity. | Potential temperature and potential vorticity along air parcels | Adiabatic, frictionless flow only | Errors move air instead of creating it, so T errors should follow vertical T gradients. This is the reason for the tangent model in A |
| 7 | **Orbits of a Lie group and their tangent space.** Small transformations of a profile span a linear space given by the generators applied to the profile. | Stretching, turning, scaling, sideways move of the forecast column | Yes for small moves; fails when the move exceeds the layer depth | A covariance that depends on the flow, from the served input alone. Tested (A, E): no gain |
| 8 | **Elastic shape analysis** (Srivastava-Klassen square-root velocity). Splits the difference of two curves into a height warp and an amplitude part, with a true distance. | Forecast profile against truth | Yes for one scalar curve; u, v, T need one common warp | Members made by random warps. Tested (C, E): no gain |
| 9 | **Riemannian geometry of covariance matrices.** Straight averaging of covariances swells the determinant; the affine-invariant or log-Euclidean mean does not. | The four copulas, one per lead bin | Yes | A smooth path between lead bins instead of steps. Own table per lead gives <= 1.1 % (D), so smoother paths can give no more |
| 10 | **Morse theory and stability of persistence** (Cohen-Steiner, Edelsbrunner, Harer). Extrema come and go in pairs; their prominence moves by no more than the largest change of the curve. | Jet cores, inversions, tropopause in members | Yes | A noise-proof count of layers to judge members. Used in C |
| 11 | **Jensen for a maximum** (convexity). The maximum of the mean is below the mean of the maximum. | Jet speed read off the mean profile | Always | The jet must be read from members, not from the mean |
| 12 | **Hairy ball and winding number.** A continuous wind field on the sphere has a calm point; direction has no global continuous angle. | Wind direction output | Yes | Never average or regress an angle; keep u and v. Already done here, so no gain |
| 13 | **Frenet and the thermal wind.** Turning of the hodograph with height is set by temperature advection. | T error linked to wind shear | Extratropics, above the boundary layer, large scales | The "front" tangents in A; supports the open wind-temperature tie (dr.37) |
| 14 | **Gronwall and logistic error growth** (Lorenz, Dalcher-Kalnay). Error is bounded by an exponential, then saturates. | Spread against lead | Bound holds; the logistic form is empirical | Closed: the router built on it failed (0ow). Not repeated |
| 15 | **Pontryagin / optimal perturbations.** The worst small push solves a two-sided problem with the adjoint. | Fastest-growing errors | Needs the adjoint of the forecast model | Out of reach without a forecast model |
| 16 | **Averaging and homogenisation; Mori-Zwanzig.** Removing fast variables leaves drift, noise and memory. | One column cut out of a global state | Exact identity, but the memory term is unknown | Says the missing part appears as memory: older runs are the natural input. Same test as 1 |
| 17 | **Stefan problem.** A phase boundary is an unknown to solve for, not a value on a fixed grid. | Tropopause height | Analogy only | A model that predicts the height of the boundary plus smooth fields on each side (sideline sl.01 has the axis, not the uncertain boundary) |
| 18 | **Whitney / Sard: folds are generic.** A smooth family of curves loses or gains an extremum pair at isolated parameters. | Jump of the tropopause between two heights (double tropopause) | Yes | Height of jet and cold point is bimodal on some days: a single Gaussian cannot show it, members can |
