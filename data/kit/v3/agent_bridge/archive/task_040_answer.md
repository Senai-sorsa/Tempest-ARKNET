# Answer to task_040

answered 2026-12-25 20:25; check it before use

# task_040: repaired mr.44 swap, and fill_mask

## 1. Answer

1. **The cure PASSES the Crucible.** With the mixed layers masked, no active loss term pays for a wrong spread (best factor .9-1.2 for each term alone, 1.0 for the sum, in both row kinds). Without the mask the old shear tail alone pays for .6-.7.
2. **The 10-50 m wind step is still taught, but at airport-like places only by 197 stations (33 % of the land draws there).** Numbers for the `_v2` arms are in 2.3, written while no `_v2` score existed (12-25 20:24).
3. **`fill_mask`: KILL as a cause of iss.03 and iss.08** (best factor .9-1.1, gain at most .00004). **10-m-only airport rows: WAIT**, no blueprint: balloons say the 50 m departure is mostly real.

## 2. Evidence

### 2.1 Question 1: each term alone

Method: 2,500 real rows per kind (1991-2018). Members = 8 other rows of the same place within 45 days (same hour +-3 for airports), spread about the place mean times c = .4-1.3. My own replica of the loss terms, no departures added. "Gain" = loss at c = 1 minus loss at the best c.

| Term | kind 0 (control) | kind 1 (ERA5 land) | kind 2 (airport) |
|---|---|---|---|
| level CRPS, 10 m CRPS, energy score | 1.0-1.1 | 1.0 | 1.0 |
| step CRPS | 1.0-1.1 | 1.1 (gain .00016) | .9 (gain .000017) |
| **shear tail, old** | 1.0-1.1 | **.7** (gain .0123) | **.6** (gain .0062) |
| shear tail, masked | same as old | 1.0 (.6 is worse by .0156) | 1.0 |
| derived (coldest T, strongest wind) | 1.0-1.1 | 1.0 | 0 by construction |
| spectral | 1.0-1.1 | 1.1 (gain .00003) | 1.0 |
| layer score | 1.0-1.1 | 1.0 | 1.0 |
| **sum, old / masked** | - | .9 / **1.0** | .8 / **1.0** |

With only the wind at 10-300 m scaled (kind 1): old sum .8, masked sum 1.0. There the energy score sits at 1.2 and the layer score at 1.3, but both are flat (gain at most .000006).

- **Crucible verdict: PASS.** `ground_swap_mixed` (`train.py:542`) and the mask in `shear_tail_loss` (`train.py:1440`) remove the whole reward for narrowness.
- **Strongest remaining objection:** the pull towards the right spread is weaker in swapped rows. For low-level wind, .6 costs .0228 in kind 1 against .0339 in the control. That is less restoring force, not a wrong optimum. The b5 guard (sd of u at 50 m within 10 %) covers it; keep it.
- **Small gap in the refuse list** (`train.py:1630`): it does not name `derived_weight`, `rh_loss_weight`, `wind_vec_weight`, `bwind_weight`, `spd_tail_weight`, `patch_es_weight`. Only `derived` is active in this arm, and the table shows it is harmless. I did not test the other five; test one before an arm combines it with a swap.

### 2.2 Question 2: who teaches the 10-50 m step

Share of training draws after group balancing: sea .421, kind 1 .285, unswapped land .153, airport .140.

- A real 10-50 m step (both ends the net's own) is in .715 of all draws and in 51 % of the land draws. Inside the airports' terrain range it is in 33 %, all of it from airport rows.
- In kind 1 the step term at 10-50 m turns into a second 50 m LEVEL term, about 2-3 times as strong as the level term itself (estimated from weights and sd, not measured). It gives no gradient to the net's own 10 m wind.

The two land pools teach different things (day / night, m/s):

| Target | airport rows | kind 1 within 150 km of an airport, departure as trained |
|---|---|---|
| speed 10 m | 3.92 / 2.69 | 3.83 / 3.33 |
| speed 50 m | 4.72 / **4.30** | 4.70 / **4.99** |
| speed step 10-50 m | .80 / 1.61 | .87 / 1.66 |
| vector step 50-100 m | **2.79 / 2.86** | .55 / .90 |
| calm share (< 1.5 m/s) | .141 / .342 | .144 / .166 |

- **False kink at 50-100 m in airport rows:** 50 m carries a full bank departure, 100 m is plain ERA5 (`build_airport_rows.py`, `all_targets` call). The mask on that layer is therefore needed for the target's sake too, not only for fairness.
- **The pools disagree by .69 m/s on 50 m wind at night (14 %).** The net will land between them. Part of this can be a real difference between places.

### 2.3 Predictions for the `_v2` swap arms (before any score)

| Quantity | Prediction | Range | Base |
|---|---|---|---|
| sd of u at 50 m, b5 | 3.3 | 3.1-3.5 | 3.37 (guard passes) |
| speed step 10-50 m, land judge airports, day | .85 | .70-1.00 | .83 |
| same, night | 1.45 | 1.25-1.65 | 1.24 |
| 50 m wind at night, airport-like places | 5-8 % lower | 2-12 % lower | - |
| night calm share, swap | .31 | .27-.35 | .228 (reports .393) |
| night calm share, swap + w10 | .34 | .30-.38 | .228 |
| open towers, CRPS 30 m | +3 % | 0 to +8 % | - |
| open towers, CRPS 100 m | +1 % | -2 to +4 % | - |

My earlier calm forecast for swap + w10 was .36 (.32-.40). I lower it because w10 alone came in at .262 and because the void arm's .372 came with a collapsed spread.

### 2.4 Question 3: `fill_mask`

Method: kind-0 ERA5 rows with an imposed top at 5, 7, 9, 11, 13, 15, 17, 18 km, same members, spread scaled at all heights.

| Term | best factor over the eight tops |
|---|---|
| coldest T, 5-18 km | .9-1.1 |
| strongest wind, 5-16 km | .9-1.0 |
| shear tail | 1.0 at every top |
| total | 1.0 at every top |

- Largest gain anywhere: .00004. Share of iss.03 or iss.08 it could explain: about 0.
- Why the shear tail is safe here and was not in the swap: `fill_mask` replaces STEPS (`train.py:1482`), and the shear tail reads only steps. Every layer is wholly own or wholly true, so no mixed layer exists. The swap replaces LEVELS.
- **Verdict: KILL** as a cause of both issues.

### 2.5 Question 4: a cleaner use of airport 10 m wind

Form examined: airport rows that teach only the 10 m wind (kind 2 swapped from 50 m up instead of 100 m).

- **Cost:** about one line in `ground_swap_levels` (`train.py:533`); nothing at serving.
- **Loses:** the 10-50 m tie and shear tail at airport-like places. Nothing else teaches them there (33 % to 0).

I expected the borrowed 50 m departure to be an artefact of line-filled balloons. **The count mostly refutes that.** Balloon pairs up to 2018, unlocked places, slope of the departure (sonde minus ERA5) at height z on the one at 10 m:

| Night rows | n | 50 m | 100 m | 200 m |
|---|---|---|---|---|
| all | 173,944 | .97 | .85 | .65 |
| straight line 10-150 m (filled) | 4,465 | 1.01 | .96 | .80 |
| measured level below 100 m | 39,785 | **.89** | **.73** | .51 |

- Measured minus filled at 50 m: -.12, 95 % range -.20 to -.04 (places resampled). So a fill artefact exists but is small. With a mean night 10 m departure near -.6 m/s it is worth roughly .05-.1 m/s of the .69 m/s gap.
- Where the sonde's 10 m wind is over 1 m/s below ERA5, measured rows are 2.29 m/s lower at 50 m too, and 1.78 lower at 100 m. **So plain ERA5 at 100 m, not the 50 m value, is the larger error in airport rows.** The swap already keeps that level out of the loss.
- **Verdicts:** 10-m-only rows **WAIT**. Donors restricted to measured low levels **KILL** (at most about .1 m/s).

## 3. What could make it wrong

- The spread test scales all heights by one factor around a place mean. A net can be narrow in one layer only; I tested that for 10-300 m wind, not for the few km under a balloon top.
- I did not count how often real balloon tops fall at 5-18 km, nor test the extra loss terms of the ftK arms.
- My loss replica left departures out. The trained arm adds them with probability .7.
- Slopes say how departures move together, not the mean bias. Balloon 10 m wind is usually a surface report, not the sonde. Masts point the other way (base too weak at 30 m), so 50 m stays unsettled.
- "Measured level" is inferred: 50 m wind more than .15 m/s off the 10-100 m line. A fill between other heights could pass that test. The two table classes leave most rows unclassified.
- The predictions are judgement from the target table, not a fitted model.

## 4. Next experiment

No new arm now. Read the queued `_v2` arms with this trigger, fixed here before the scores:

- **Leave the 50 m level in airport rows** if the b5 guard passes and open-tower CRPS at 30 m is less than 3 % worse, or its 95 % range includes 0.
- **Build the 10-m-only arm (seed 0)** only if the guard passes, night 10 m CRPS at the judge airports improves with a clear range, AND open towers at 30 m are at least 3 % worse with a clear range.
- **That arm passes** if, against the `_v2` swap arm with the same seed on 2019-21: open towers at 30 m improve with a range clear of 0, night 10 m CRPS at land airports is at most 1 % worse, and the 10-50 m night step stays within 1.25-1.65 m/s. **It fails** if any one of these misses.
- If the guard itself fails, neither applies: the narrow spread then has another source than the loss terms tested here.
