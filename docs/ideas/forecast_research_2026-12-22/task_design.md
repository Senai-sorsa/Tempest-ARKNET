# Is "one place, one time, 44 heights, CRPS per height" the right task?

## 1. Bottom line

- **For one place and one time, mostly yes.** The served members already give good odds for drift, strongest wind, freezing level and density (measured).
- **Not for two places or several hours.** One seed ties members completely, two seeds not at all; both are wrong. The right tie between places was measured here and passes its test: 6-23 % better than either choice on place-to-place differences at 150-300 km, days 5 and 10.
- **Best next step:** open the existing climate-mode corridor and launch window (`tempest_arknet/corridor.py`) to forecast mode. No training. Places can be built now; hours need a small download to pin down.
- **Largest wind shear over 1 km is wrong today**: the 90 % range holds 61-76 % of truths, and at day 10 it is 19 % worse than climatology.
- **Dead: "release a balloon now, get a better profile in 6-48 h" at the same place.** The error forgets too fast.

## 2. Findings

Scripts and logs are in `scripts_task/`. Unless stated: fit on 2021, look at 2022, truth = ERA5, 95 % ranges resample valid times. "Served" = mean, sd and copula of the served net, redrawn by my code; `sample()` itself was not run.

**F1. Members at two places (measured; `f1_two_places.log`).** Pairs under 600 km. "Field" = noise correlated by one number per lead and distance, taken from 2021 errors:

| Noise correlation | 0-150 km | 150-300 km | 300-600 km |
|---|---|---|---|
| day 1 | .50 | .29 | .15 |
| day 5 | .74 | .60 | .39 |
| day 10 | .85 | .75 | .58 |

CRPS of the difference between the two places, field against one seed / against two seeds, %:

| | strongest wind | drift east | density 5 km |
|---|---|---|---|
| day 1, 0-150 km | -7.6 / -6.4 | -17.1 / -12.1 | -22.5 / -4.2 |
| day 1, 150-300 km | -8.6 / -1.1 | -20.1 / -3.7 | -22.5 / -1.0 |
| day 5, 0-150 km | -1.6 / -21.6 | -6.4 / -32.8 | -14.9 / -20.2 |
| day 5, 150-300 km | -8.4 / -6.4 | -18.7 / -12.8 | -17.6 / -8.5 |
| day 10, 0-150 km | -1.8 / -33.1 | -9.9 / -44.9 | -10.7 / -34.6 |
| day 10, 150-300 km | -9.9 / -13.0 | -19.5 / -22.8 | -14.0 / -20.0 |

- Rule (at least 5 % better than both, 2 of 3 outcomes, 2 of 3 leads): **pass** on days 5 and 10 in both distance bins; day 1 passes only below 150 km.
- The mean of the two places gains little (0 to -5 %, a few cells up to +1 %).
- "Calm at both places" is not improved over one seed: at day 10, 150-300 km, seen .556, told .541 (one seed), .508 (field), .460 (two seeds).
- Only 44 pairs lie below 150 km, and the ranges do not cover the choice of pairs.

**F2. How the seed works today (read, not run).** `global_forecast.py:268-270` draws the noise from the seed alone (default 0). Within one lead bin, member 7 has the same noise at every place and hour. `api.py:960` `launch_window` returns mean profiles only. `corridor.py` has correlated members and `go_window`, but its header says "Climate mode only: the forecast corrector has no code to share". Its climate length (985 km, MASTER_PLAN 0pd) is too long for forecast errors.

**F3. User outcomes at one place (measured; `b1_outcomes_2.log`, 9 outcomes, days 1-10).**

| Outcome | Truths in the 90 % range | Against raw HRES + its own error table |
|---|---|---|
| Drift, east and distance | .84-.93 | ties on days 1-3 (HRES table up to 1.5 % better on day 1), served 13-16 % better at day 10 |
| Strongest wind 0-12 km | .81-.87 | served 4-16 % better |
| Height of strongest wind | .93-.95 | served about 26 % better |
| Shear 0-6 km | .84-.86 | served 6-21 % better |
| **Largest 1 km shear** | **.61-.76** | served 6-7 % better to day 7, **3.5 % worse at day 10** |
| Freezing level | .87-.90 | served 14-18 % better |
| Density 5 km | .86-.89 | served 4-18 % better |
| Peak dynamic pressure | .79-.86 | served 8-22 % better |

- By the strict rule (.85-.95) drift, wind, shear and dynamic pressure also miss at some leads, by .01-.06.
- A shift and stretch fitted on 2021 repairs coverage, but CRPS improves by 2 % or more only for the largest 1 km shear (-2.3 to -10.2 %).
- The mirrored copula gains under 1 % except on that same outcome (-2.8 % day 7, -7.2 % day 10).
- Dropping the copula costs 8-85 % on drift, strongest wind and dynamic pressure (nothing on shear 0-6 km), so it matters.

**F4. Go / no-go value (measured; same log).** Strongest wind below 20, 30 or 40 m/s. Value 1 = perfect forecast, 0 = climatology.

- At a cost ratio of .3 the members are worth .85-.89 on day 1, .45-.67 on day 5 and .22-.30 on day 10.
- A plain yes/no from HRES is far below zero when a miss is expensive (cost ratio .02-.05): -.5 to -7.4 on day 7. **Odds, not a single profile, are what the user needs.**
- Small odds are too small: told 5 %, seen 4-10 %; told about 0, seen up to 2 %. For X = 30 at cost ratio .02 the value on day 7 is -.13.

**F5. When to say "I do not know" (measured; `e1_know_and_window.log`).** CRPS against the climatology of the same place and half year (2021 only, about 30 cases, so a weak climatology and flattering skill):

| | day 5 | day 7 | day 10 |
|---|---|---|---|
| Freezing level | -70 % | -58 % | -40 % |
| Drift east | -66 % | -49 % | -29 % |
| Strongest wind | -54 % | -39 % | -21 % |
| Height of strongest wind | -27 % | -18 % | -8 % |
| **Largest 1 km shear** | -19 % | -6 % | **+19 %** |

Only the largest 1 km shear fails (days 7 and 10). For the others there is skill left where the tool stops (240 h).

**F6. Memory of the error in time.**

- *Measured* on real same-run pairs, West Texas and Denver boxes, raw HRES with a linear correction (`a1_same_run.log`; fit 234 starts, 2022 45 starts). Correlation of the error on day 1 with day 2, fit years (2022 is similar): u, v at most .12, T .06-.18, RH .07-.28. From days 4-6 to the next day: .04-.36. After 3 days about 0. MASTER_PLAN 0mi found no such pairs in the *global* stores; `data/modeF_ens*` has them at 24 h steps.
- *Inferred* for 3-12 h from the spatial pattern carried by the wind (`d1_taylor.log`). It matches the measured 24 h value within .10 in 8 of 9 cells. Above 1 km on day 1: .29-.47 after 3 h, .14-.31 after 6 h, .06-.18 after 12 h.

**F7. Windows.**

- *Days (measured; `c1_windows.log`, 90 starts, two US boxes):* for "calm on any / all of 7 days", independent days are nearly right. "All calm" is told .03-.06 too low (seen .16, told .09 at 25 m/s); one seed is closer there but .05 too low for "any calm" at 25 m/s.
- *Hours (answers compared, no truth; `e1_know_and_window.log`):* "below X in all 7 hours", cases in doubt: one seed says .50-.56, the inferred memory .21-.30, separate seeds .08-.11. The user can get .5 or .1 for the same question by the choice of seed. The forecast was held constant through the window, and the hourly law may forget too quickly, so do not read the middle number as truth.

**What is identified without a download**

| Quantity | Status |
|---|---|
| Error tie between places, same time | identified, measured (F1) |
| Error tie between runs for the same valid time | identified (other reports) |
| Error tie at 24 h steps, same run | identified in two US boxes only |
| 3-12 h | not identified; inferred through the wind |
| Downstream value of a balloon | not identified: boxes are about 300 km wide |
| Same-run tie from run / ERA5 identities | **not** identified: needs the error to be unrelated to the later forecast, which is false (says .94 where the truth is .18) |
| Climatology coherence as the long-lead limit | an assumption |

## 3. Ranked ideas

**1. Forecast corridor: several places and routes.** *New ability, no training.*
- Change: `GlobalForecast.sample` accepts given noise; `Corridor` accepts forecast mode, with the F1 correlations by lead.
- Mechanism: nearby places share one weather error; the tie grows with lead.
- Expected: launch site against recovery site or along a route, 6-23 % better differences at 150-300 km from day 5. Single places unchanged.
- Kill test: run, **passed**. Before serving: the same test through the real `sample()`, and one number per height band (aims at the "calm at both" miss).
- Cost: about a day of code and tests (guess).
- May get worse: "calm at both" against one seed at days 5-10. Real errors also obey thermal wind between places (`gap_and_faults.md`); this noise does not.
- Closest: V3-20 corridor (climate mode, done) and sl.05 (climate generator). This is forecast errors, with a much shorter length on day 1.

**2. Launch window with odds.** *New ability, no training, one small download to finish.*
- Change: per hour P(go), P(go in all / any hour), from user limits on outcomes, using noise with memory. Pairs with "decide now or wait" in `math_probability.md`.
- Evidence: F4 (odds are worth much more than yes/no), F7 (answers .5 against .1).
- Until the memory is measured: per-hour odds are safe to show; for "all hours" show both ends as a range.
- Sideline step: same-run forecasts at 6-48 h. MASTER_PLAN 0mi names GEFS reforecast control, about 25 GB. **Pass:** correlation at 6, 12 and 24 h within .10 of the law on 2022, and told minus seen within .05 for 6-24 h windows. **First cheap check:** one month, about 2 GB (guess): does the 6 h correlation fall in .14-.31 (day 1, above 1 km)? GEFS is a stand-in for HRES.
- Closest: `go_window` (climate mode).

**3. Repair or flag the largest 1 km shear.** *Small fix.*
- Change: shift and stretch per lead at outcome level, and "no better than climatology" from day 7.
- Evidence: -2.3 to -10.2 % CRPS, coverage .61-.76 to .86-.88; at day 10 still worse than climatology.
- May get worse: the number no longer equals what the user computes from the members. A repair in the copula is cleaner; the mirrored copula gets part of it.
- ERA5 is smoother than balloons, so check against balloons first.

**4. One model for climatology and forecast (sideline, training).**
- Change: the climate generator gets the forecast column plus its noise level as a hint. Hint dropped in 10-20 % of training rows, noise raised with lead.
- Limits: endless noise must give the climate generator back; low noise must give the served net back. The change is smooth, so there is no jump at day 10.
- Why: F5 shows drift, wind and freezing level still 21-40 % better than climatology at day 10. If the day 7-10 trend goes on, drift skill ends near day 14 (extrapolation, a guess).
- **Pass:** within 1 % of the served net on days 1-7, at least 3 % better on day 10, within 1 % of the climate generator without a hint; 2 seeds.
- Data: HRES 2016-21 to day 10; `gefs_rf_long` has leads 264-384 h but only 2019. Cost: a full training run on the GPU.
- **First cheap check (CPU):** the best linear blend of served members and climate members at day 10. If it gains under 2 %, stop.
- Closest: gx1, which routes to a station climatology and only with `station=`.

## 4. Killed

| Idea | Why |
|---|---|
| Balloon now improves the profile at the same place in 24-48 h | needed error correlation .45, measured at most .19 (u, v, T); worth under 2 % |
| The same at 6-12 h | needed 10 % gain at 6 h in 2 of 9 cells, got 0; inferred gain 1-5 % above 1 km, about 8 % for T and RH in the lowest km. 3 h: 4-18 % for u, v, T. Exception not tested: a balloon at lead 0-3 h |
| Same-run memory from identities between runs and ERA5 | overstates badly (F6) |
| Day-to-day memory for multi-day windows | changes answers by .01 or less |
| Outcome-level recalibration for everything | under 1.5 % except the largest 1 km shear |

## 5. Open questions

- Hourly error memory: is it nearer .3 or .6 after 3 h? Only new data can say.
- Does a balloon help **downstream**? Needs same-run errors over a wide area.
- Why is "calm on all days" told too low even with one seed? Spread that persists from day to day is one guess.
- F3-F5 use ERA5 as truth. Do the outcome odds hold against balloons?
- No papers were read for this part; nothing here leans on one.
