# Mathematics 5: control, filtering, finance, actuarial science, queues, games, online learning

2026-12-22. CPU checks only, no gate. Scripts and logs: `scripts_math_control/`. Fitted on 2021, scored on 2022, truth = ERA5, 95 % intervals from whole valid times.

## 1. Bottom line

- **Strongest result: treat a list of launch sites as a portfolio with shared risk.** With noise tied by distance and lead, days 7-10, 3 sites: strongest wind at the best site -5.1 % CRPS against today's draw, gap between worst and best site -20.4 %. **The worst site gains nothing** (+0.1 %). New ability, no training.
- This extends the two-place result of `task_design.md` (F1) to site lists; it is not a separate discovery. For plain odds ("all good", "any good") a two-number formula is as good as the joint draw in most cases.
- **Online learning with a regret bound works but brings no new size:** T 0-1 km days 1-3 -5.4 % against the served net, which the known place shift already reaches. A plain average of simple shifts is within .3 % almost everywhere.
- GARCH-type spread, a low-dimensional lead curve and learned site picking are dead or too small.

## 2. Methods

The theorem statements are textbook ones and were not looked up again. "Checked" says what the applicability verdict rests on.

| # | Method, in plain words | Object here | Do the assumptions hold? | What it gives |
|---|---|---|---|---|
| 1 | **Portfolio risk** (Markowitz): the risk of a sum depends on how the parts move together | wind at several launch sites | yes; error correlation falls with distance (checked, P1) | **tested: P1, P3** |
| 2 | **Tail risk** (value at risk, expected shortfall): how bad is the worst 5 % | 95 % limit of the worst site's wind | partly: the told tail is too thin (checked, P1) | exposes a fault that joint draws do not repair, see F3 |
| 3 | **Coherent risk / subadditivity**: pooled risk is at most the sum of the risks | limits for a site list | expected shortfall yes, quantiles no | a safe upper bound from single sites; no better forecast |
| 4 | **Fréchet bounds**: P(all good) lies between two values set by the single odds | corridor odds | always true for right single odds | today's one-seed draw is near the upper bound; the basis of the dull "blend" |
| 5 | **Regret bound** (Hedge, Bernstein aggregation): never much worse than the best fixed mixture | choice among mean shifts per place | partly: the truth comes 5 days late, and the theorem I read about does not treat delay | **tested: P2** |
| 6 | **Hedging with delayed feedback** | same | an extension for delay exists (abstract only) | supports using P2 with a delay; its constant was not checked |
| 7 | **Kalman filter for a slow bias** | place shift from past errors | roughly; valid times are 6 days apart | R30 / R90 in P2 are its fixed-gain form; the short memory is worse than the long one |
| 8 | **Particle filter** | members reweighted by new data | weights collapse in 176 dimensions | does not apply to a full column; the earlier trial also collapsed |
| 9 | **Regime switching** (hidden Markov) | error regimes per region | needs lasting regimes; recent zone errors did not help the spread (`atmosphere.md`, T4) | not worth a test |
| 10 | **GARCH**: volatility follows recent squared errors | sd per region | no: the weight chosen for recent zone z² was 0 for the u, v, T cells shown there (`atmosphere.md`, T4) | dead |
| 11 | **Implied volatility**: read the spread from market prices | spread from disagreement between forecasts | needs a second forecast; there is one run | does not apply until a second source exists |
| 12 | **Term structure / forward rates** (Heath-Jarrow-Morton): a few factors move the whole curve | ten leads for one valid time | no: 3 factors carry .82-.83, not .90 (checked, P4) | **killed** |
| 13 | **Bühlmann credibility**: shrink a client's mean to the group by n/(n+k) | place shift | yes for the mean; pooled spread failed earlier | already in use as the shrunk place offset (ST) |
| 14 | **Reserving** (chain ladder): scale up partly developed claims | later leads from early errors of the same run | no: same-run error memory from day to day is only .05-.3 (`task_design.md`) | does not apply |
| 15 | **Reinsurance / extreme-value layers** | error tail beyond the limit | about 60 dependent valid times a year is too few for a tail fit | does not apply yet |
| 16 | **Observability** (Kalman rank test) | can the full state be seen from one column? | no: one column does not fix the flow around it | explains why more inputs, not more net, are needed; no number (inferred) |
| 17 | **Risk-sensitive / robust control** (exponential cost, minimax) | go / no-go choice | needs a cost scale from the user | equals a stricter limit on the same members; no new forecast |
| 18 | **Model predictive control**: decide, wait, decide again | launch decision over days | yes, but it is the decide-or-wait output already found | nothing new |
| 19 | **k-out-of-n reliability** | "at least k of n sites or legs are good" | yes with joint draws; the independent formula is wrong for near sites (checked, P1) | an output for free once members are tied |
| 20 | **Queueing** (Little's law) | launches waiting for good weather | needs arrivals and a range schedule | does not apply: no such data in the tool |
| 21 | **Minimax game** against nature | worst-case profile | nature does not play against us | too careful; does not apply |

## 3. Findings

**F1. Error ties by distance and lead (measured; `p1_sites.log`).** Correlation of z = error / sd for u and v, 3-12 km, 2021:

| Lead | 114 km | 238 km | 381 km | 523 km | 705 km | 902 km |
|---|---|---|---|---|---|---|
| days 1-3 | .67 | .41 | .24 | .14 | .07 | .03 |
| days 4-6 | .83 | .65 | .47 | .33 | .20 | .09 |
| days 7-10 | .90 | .78 | .63 | .50 | .35 | .21 |

Law c·exp(-(d/a)^p), a in km: (1.0, 271, 1.03), (.93, 504, 1.46), (.93, 698, 1.72).

**F2. Three sites, strongest wind 0-12 km (measured).** `p1_sites.py`: 120 groups, 100 members. `p3_newplaces.py` repeats it with separate scoring code, 80 other base places, new random numbers, 200 members, and a law fitted only on pairs of places outside the scored groups. CRPS of tied draws, %, from `p3_newplaces.log`:

| Lead, score | v one seed (default today) | v separate seeds | v one fixed correlation (dull) |
|---|---|---|---|
| day 1, best site | -1.3 [-1.9, -0.7] | -0.5 [-1.0, 0.0] | -0.2 [-0.7, +0.2] |
| day 5, best site | -3.3 [-4.3, -2.4] | -2.3 [-3.3, -1.3] | -0.6 [-1.1, 0.0] |
| days 7+10, best site | **-5.1 [-6.1, -4.1]** | -3.4 [-4.5, -2.3] | -0.5 [-0.9, 0.0] |
| days 7+10, worst site | +0.1 [-0.7, +0.9] | -8.0 [-9.0, -6.9] | -1.5 [-1.9, -1.0] |
| day 5, worst minus best | -12.9 [-14.3, -11.5] | -10.2 [-11.5, -8.9] | -2.8 [-3.5, -2.1] |
| days 7+10, worst minus best | **-20.4 [-22.1, -18.6]** | -22.5 [-24.1, -20.9] | -6.1 [-6.9, -5.3] |
| days 7+10, energy score of the 3 winds | -1.8 [-2.0, -1.5] | -2.0 [-2.2, -1.8] | -0.3 [-0.5, -0.1] |

- P1 gave the same for the best site at days 7+10: -5.2 [-6.0, -4.3] and -4.6 [-5.4, -3.6]; worst site -0.3 [-1.1, +0.7] and -7.3 [-8.1, -6.4].
- P3's rule (at least 3 % against both; breakthrough at 5 % with the upper end below -4): **met**, but barely (-5.1, upper end -4.1), and only for the best site. "Worst minus best" was scored but was not part of that rule.
- One fixed correlation per lead bin (.25, .43, .58) gets most of the best-site gain. The distance law earns its place on the gap between sites.

**F3. Odds and limits (measured; `p1_sites.log`).**

- *"All 3 good", days 7+10, median limit:* seen .348; told minus seen +.020 (one seed), -.094 (separate seeds), -.039 (tied), -.015 (blend). Tied draws do not beat one seed here (Brier +0.3 % [-1.2, +1.8]).
- *"Any of 3 good", same case:* told minus seen -.064 (one seed), +.052 (separate), -.004 (tied), -.017 (blend). Tied beats one seed by 7.0 % Brier [5.3, 8.4].
- *Dull blend* w·min(p) + (1-w)·product(p): the tied draw beats it by the required 1 % with a clear interval in 1 of 16 cells (-1.2 % [-1.8, -0.6]). For odds alone, use the blend.
- *Pick 2 of 5 sites:* success +.7 points [+.3, +1.0] over one seed at days 7+10, median limit. The rule asked for 1 point: **fail**.
- *Told 95 % limit of the worst site:* the truth is above it in 7.4 / 6.6 / 6.0 / 6.2 % of cases (days 1, 3, 5, 7+10; tied) instead of 5 %. The mean excess is 1.4-1.8 times what is told. This is a fault of the single-site tail or height tie, not of the tie between places (inferred: all three arms show it).

**F4. Learner with a regret bound (measured; `p2_experts.py`, `p2_experts_2.log`).** Six shifts per place (none; fixed 2021 offset; past errors with 30 days, 90 days and endless memory; belt mean), weights updated with a 5-day truth delay, starting from the served net with a constant shift and scale fitted on 2021.

| Days 1-3, 0-1 km | v net | v best single of 2021 | v plain average |
|---|---|---|---|
| T | -5.41 [-5.78, -5.07] | -1.01 [-1.26, -0.78] | -0.72 [-0.86, -0.60] |
| RH | -4.80 [-5.05, -4.52] | -0.84 [-1.05, -0.63] | -0.49 [-0.57, -0.40] |
| v | -2.49 [-2.67, -2.31] | -0.47 [-0.62, -0.34] | -0.30 [-0.37, -0.24] |
| u | -2.06 [-2.26, -1.89] | -0.45 [-0.60, -0.29] | -0.22 [-0.28, -0.15] |

- Rule (.5 % better than both rivals): met in 1 of 48 groups (T 0-1 km days 1-3).
- "Never worse than the net by more than .1 %": **fails** in 2 groups, v 5-12 km days 4-6 (+0.22 % [+0.07, +0.37]) and v 12-18 km days 4-6 (+0.11 % [0.00, +0.21]).
- The atmosphere part's regression fitted on 2021 reaches -5.5 % for the same T group. The size was therefore known; only "no fitting needed" is new.
- The mean of all past verified errors, shrunk, is the best single shift near the ground (T -4.8, RH -4.4 %), a little better than the fixed 2021 offset (-4.5, -4.0 %).

**F5. Lead curve (measured; `p4_curve.log`).** Three factors carry .82 (u), .83 (v), .82 (T) of the variance over the ten leads in 2022; the rule asked for .90. These leads are ten different runs aiming at one time, so even a pass would not have described one run through time.

## 4. Ranked ideas

**1. Site-list output with tied members** (changes the task; no training)
- *What changes:* the caller gives a list of places and one time. Members share weather through the F1 law. Outputs: wind at the best and worst site, the gap between sites, "at least k of n good". Single places keep their distribution.
- *Mechanism:* neighbours share one weather error, and more so at long leads. Today the default seed gives every place the same noise (`tempest/output/global_forecast.py:239,268`), so the sites differ too little.
- *Evidence and size:* F2. *Cheapest kill test:* P3, passed.
- *Cost:* about one day of code and tests (guess), shared with the corridor idea in `task_design.md`.
- *May get worse:* "all good" is told too low at days 7-10 (-.039; one seed +.020).
- *Closest:* sl.05 in `V3_SPRINT_PLAN.md` (never tried) and `task_design.md` idea 1 (two places). New here: three or more sites, best / worst scores, the dull rivals, places outside the fit.

**2. Blend formula for corridor odds** (no joint draws)
- *What changes:* P(all good) and P(any good) from single-site odds and one fitted weight per lead bin and distance class.
- *Evidence:* F3, ties the tied draw in 15 of 16 cells. *Cost:* hours (guess).
- *May get worse:* gives no profiles, and was fitted for one outcome and groups of three only.

**3. Growing place shift instead of a fixed one** (T, RH and wind at 0-1 km only)
- *What changes:* the shrunk mean of all verified errors at a place replaces a fixed offset; no learner.
- *Evidence:* F4, about .2-.4 % better than the fixed offset at days 1-3. *Closest:* place offsets with shrinkage (known); this is a small refinement.
- *May get worse:* above 5 km it loses up to .8 % (RH), so keep it near the ground.

### Sideline spec: tie between places that depends on the weather

- *What:* a small head that gives the correlation length from both columns (jet, front, calm) instead of one length per lead bin.
- *Pass rule:* at least 2 % lower CRPS of "worst minus best" than the fixed law at days 5-10, both seeds; "all good" bias under .02; single places unchanged.
- *Cost:* 1-2 GPU hours (guess). *Risk:* the fixed law may already hold most of the gain, and about 60 valid times a year is little data for a tie.

## 5. Killed

| Idea | Result | Variants |
|---|---|---|
| Learner as a new source of skill | ties the known place shift; 1 of 48 groups passes | 1 (the first log, `p2_experts.log`, is void: a bug gave NaN) |
| Three-factor lead curve | .82-.83 against .90 | 1 |
| Picking sites by tied odds | +.7 points against the 1 point asked | 1 |
| Tied draws for plain odds | no better than the blend in 15 of 16 cells | 1 |
| GARCH, chain ladder | dead by other parts' measurements, not rerun | 0 |

The site tie had one variant in P1 and one repeat in P3.

## 6. What could be wrong, and open questions

- **ERA5 is the truth.** It is smooth, and its errors may be shared between neighbours, which would raise the fitted tie. Balloon pairs should check F1 before serving.
- One test year. Intervals resample valid times, not places. P3's base places are new, but some of their neighbours can also occur in P1 groups.
- The draws were rebuilt from the cached mean, sd and copula, not made with the real `sample()`. Repeat the test through it.
- One correlation serves all heights and variables. Real errors between places also obey thermal wind (`gap_and_faults.md`); these do not.
- Third sites were 129-1289 km away in P1. Launch pads a few km apart were not tested.
- Header slip in P2: it says 11 heights, the code uses 15.
- Open: why is the worst site's tail too thin in every arm? Why is "all good" told too low once the tie is right?

## 7. Literature

Read through a page-reading tool that returned extracts, not line by line:

- Feldmann, Scheuerer, Thorarinsdottir, arXiv 1407.0058, **read (extract)**: random-field errors on top of calibrated single-site forecasts. Minimum temperature over 11 stations on a road: CRPS 1.05 → .86. The same mechanism at short range; they also note that one correlation law for all terrain is too simple.
- Berrisch, Ziel, arXiv 2102.00968, **read (extract, first three quarters)**: Bernstein aggregation for CRPS with regret rates. The part read does not treat delayed truth.
- Delayed-feedback hedging, arXiv 1902.10433, **abstract only**.
