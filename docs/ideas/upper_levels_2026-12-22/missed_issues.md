# What earlier work overlooked above 12 km: audit of code and records

CPU only, no training. Scripts and logs: `scripts_missed_issues/`. Pass rules stand at the top of each script. M = measured, D = derived, G = guessed.
Years: checks of the served chain use 2021 dates (100 climate members, 10 sites, January and July). Scores use balloons to 2021, DEV 2022-23 (looked at only), b5 = 2019-21, with `strat_v2_fit2021`. MLS, SABER and lidar: 2021.

## Bottom line

1. **Largest find: the served QBO table stops at 2025-12.** Any later date, forecasts included, gets a guessed QBO. For December 2026 the guess is 12 months old. In the tropics (2 stations only) such a guess makes the u score (CRPS) at 19-34 km 55-104 % worse than the observed index does (M). A newer table is a one-line change, if newer months are on disk (not checked).
2. **A forecast stops being a forecast at 18 km.** Above that, only its 16-18 km values reach the balloon net. The IFS 50 hPa level (about 20 km) is already fetched and is not used there. If its error is 4 m/s and 1.5 K (G), using it would cut CRPS at 19-22 km outside the tropics by 11 % (u), 8 % (v), 17 % (T) (M with simulated errors). This is the only "breakthrough" candidate here, and it is unproven until real IFS 50 hPa errors are used.
3. **The mean state jumps at midnight on the first of a month**: up to 12 K and 32 m/s at 36-80 km (M). The obvious runtime fix was tried and **failed**: temperature error near month edges rose. It needs a refit.
4. **Pressure, density and temperature do not fit together at 70-85 km**: the hydrostatic balance is off by 1-9 % (M). Below 70 km it is exact.
5. No sign, hemisphere, pole, date-line, gas-law or member-order error was found.

## Issues

| # | Issue | Size | Cause | Known? |
|---|---|---|---|---|
| 1 | QBO is guessed for every date after 2025-12 | tropics u CRPS at 23-26 km: +8 % at 1 month, +39 % at 3, +72 % at 6, +104 % [68, 136] at 12 (M) | `_qbo_table` cuts at 2026-01-01; the comment says this is the scored record, so it may be deliberate | cut known, cost new |
| 2 | One member has two different QBOs, below and above 18 km (dates after the table) | correlation +0.09 at 3 months, -0.02 at 12; rms difference of qbo30 6 and 11 m/s (M) | two separate draws with different random streams | new |
| 3 | A date before 1980 crashes | `KeyError` for 1975 (M) | no check in `_balloon_extension` | new |
| 4 | Forecast above 18 km ignores IFS 50 hPa | see experiment E1 | the chain has one 18 km join for all products | new |
| 5 | The two forecast paths move a column to the site height differently | idealised columns, site 500 m above or below the grid ground: p at 18 km differs by 1.7-3.0 %, T at 10 km by 3.3 K, T at 18 km by 0-1.5 K (M) | the global path calls `_core.site_shift` (fades out near the ground); the other path re-reads values at the same altitude | new for the global path |
| 6 | Month-edge jump | 1 April, arctic 12 K; 1 May, south 10 K; 1 February, tropics u 32 m/s; a normal hour changes 0.1-2 K and under 2 m/s (M) | monthly climatologies used as steps in `_clim_cols`, `o3_column`, `_upper_wind_clim`, `_upper_T_clim` | new |
| 7 | p, rho and T inconsistent at 70-85 km | mean over runs at the worst height 1.2-9.0 %, arctic January worst (M) | p, rho and T are each blended to MSIS on their own | new |
| 8 | High ground: the F1a net is fed wrong values below the join | inputs off by up to 8.6 K and 13 m/s; output moves up to 1.4 K and 5.2 m/s at sites of 4000-4800 m, 0.2 K and 0.7 m/s at 2800 m, under the limit at 700 m (M) | F1a reads fixed altitudes, but the array starts at 18 km above ground, so lower inputs repeat the first value | new |
| 9 | High ground: balloon-net values above 34 km are replaced by F1a | mean change up to 10.5 K (south pole, July), 1-6 K at 4000-4800 m (M); which one is closer to the truth is not known | same as 8 | new |
| 10 | Relative humidity is held constant above 18 km | tropics and mid-latitudes: implies about 19-28 ppmv water at 20 km, 120-300 at 25 km, and more water than air at 50 km in the tropics; real air has 3-7 ppmv (M; real value from general knowledge) | `rh` is repeated upward | new |
| 11 | Pressure depends on the height step asked for | 0.1 % at 1 km, 0.8-1.1 % at 2 km, 2.3-3.5 % at 5 km (M) | p is integrated on the caller's grid | new |
| 12 | The extension reuses the generator's random numbers | with n = 1, 17.5 % of noise pairs correlate above 0.2 (control 0 %); with n = 100 no effect seen (M) | same seed, same first 32 normals | new |
| 13 | F1a runs cold and too narrow at 56-76 km against lidar | 2-3 K cold, 1-99 % coverage 0.82 (ledger 0qs, 0qu) | not studied here; the pilot-site runs are also 4.5-7.5 K colder than MSIS at 60 km (M; MSIS is not truth) | written down, not followed up |

Who notices: 1, 2 and 4 matter to balloon and airship users; 5, 7 and 11 to anyone using density for drag; 6 to anyone comparing dates; 8 and 9 only at high sites; 10 only users of `rh`, because density is computed dry.

## Shared root causes

- **A. Two index readers** (1, 2, 3): the climate generator and the extension each fetch their own QBO.
- **B. Height above ground against fixed altitudes** (5, 8, 9): the join moves with the site, the nets do not.
- **C. Month used as a step** (6): four functions, one habit.
- **D. State variables handled one by one** (7, 10, 11): they should follow from T by one integration on a fine grid.
- **E. One join for all products** (4). 12 and 13 stand alone.

## Experiments

**E1. Tell the extension a 20 km value** (`a2_drivers.py`, B6). Balloons to 2021, no training, simulated errors. CRPS change outside the tropics:

| error of the 20 km value | u 19-22 | v 19-22 | T 19-22 | u 23-26 | T 23-26 |
|---|---|---|---|---|---|
| 2 m/s, 1.0 K | -20.2 % | -15.6 % | -23.1 % | -6.4 % | -4.0 % |
| 4 m/s, 1.5 K | -11.3 % | -8.1 % | -17.5 % | -4.0 % | -3.3 % |
| 6 m/s, 2.5 K | -6.8 % | -4.7 % | -10.4 % | -2.5 % | -2.1 % |

The gain is almost gone at 32-34 km. In the tropics 19-22 km gains, but u above 22 km gets 1-4 % worse, so stop the update at 22 km there.

**E2. Blend the two nearest months at run time** (`c1_fixes.py`, C1): **FAIL**. Within 5 days of a month edge, T squared error rose 1-6 % in all four height bands on both MLS and SABER (3960 columns each); three of the four SABER bands are clearly above zero, no MLS band is. Mid-month days: -0.1 to -2.2 %. Only T was scored; the rule also named u, for which these files hold no truth. The likely reason is that the net was trained with the step (D).

**E3. Open plan rows**

| Row | Answer |
|---|---|
| s1.124 bias and spread by season and band | **FAIL as written**, but the rule is too tight for so few cases. Against the same balloons, 66 of 91 DEV cells and 64 of 119 b5 cells miss a limit. Only 5 (DEV) and 2 (b5) have a mean clearly outside (over 2 standard errors). Spread is more often too wide than too narrow at 20 km for u and T. |
| s1.125 by QBO phase | **FAIL**, on tropical evidence from only 2 stations. Tropical u beats station climatology in both phases (DEV -18 to -60 %, b5 -28 to -55 %). Tropical T does not always: 19-22 km east phase +1.3 % (DEV) and +1.2 % (b5, range includes 0), 23-26 km east +9.8 % (b5). u bias at 27-30 km on b5 flips from -2.1 (east) to +2.6 m/s (west); on DEV there is no flip. Tropical v ties or is worse (up to +11.6 %, DEV west phase, 27-30 km). Outside the tropics u and T beat climatology or tie and v ties, but u bias at 27-30 km on b5 also flips (-1.5 to +0.6 m/s). The bias stays with the balloon's own 18 km values, so it comes from the net. |
| s1.126 sudden warmings | **Not testable**: 3 DEV and 5 b5 cases within 10 days. b5 coverage 1.00, except u at 27-30 km 0.79. |
| s1.127 no kinks at joins | **PASS**, except the arctic in January at 34 km (19 % of runs too rough in density, 12 % in sound speed, 5 % expected). No southern reference at 34 km. |
| s1.128 neighbour pairs | **Not testable**: 4 usable pairs, 5 needed. |
| s1.129 stations by band | 90-60S 6, 60-30S 6, 30-0S 8, 0-30N 8, 30-60N 8, 60-90N 8. Total 44, one of 45 not accounted for. Only 2 stations within 15 degrees of the equator have cases. |
| s1.130 pilot sites to 80 km | **PASS**: no gaps, p and rho always fall, T within -34 to +26 K of MSIS. |
| s1.131 member matching | **PASS** (synthetic). |

**Passed checks:** gas law (within 0.6 %), hydrostatic 18-70 km, date line, member order, density always falling, value ranges.

## Records never followed up

- Weak pass never wired in: F1a vertical noise length of 4 km (0vz).
- Upper T spread layer (0qa, MLS CRPS -29 %) passed but was not wired in; F1a has mostly replaced it. Its lidar check was never run.
- The F1a wind weight 0.5 was chosen on DEV with `strat_v1`, which was trained on 2022 (0qx, 0qy). The default F1a switch was also judged on DEV (0qs). These DEV numbers are not clean evidence.
- "Truth arbitration" for the WIRA wind disagreement (0r4) is still open. `v3_post` stays opt-in (0wg) and changes only u, v and T, so p and rho must be recomputed after it.
- The recipe members and the dr.01 blend passed but are not in the api.

## Ranked proposals

| Rank | Smallest fix | Test (pass) | Cost, risk | Drop it if |
|---|---|---|---|---|
| 1 | Serving reads the index table to its last published month; scoring keeps the cut. Draw the QBO once and pass it to both layers. Clear error or flagged neutral value before 1980. | B2 correlation 1.0; B4 without a crash; scores to 2025 unchanged | hours; the owner must confirm the cut is not a lock | newer months are not available |
| 2 | Condition the extension on IFS 50 hPa for forecasts (to 22 km in the tropics) | real archived IFS 50 hPa against balloons, fit to 2021, DEV looked at: at least 5 % better u and T at 19-22 km | days; 50 hPa errors at long lead are unknown | gain under 5 % |
| 3 | Integrate p from T on a fixed 250 m grid; derive rho; blend only T to MSIS | A2 at most 1 % to 85 km; A3 at most 0.1 % | hours; density at 70-85 km moves by some %, so rerun its score | density score gets worse |
| 4 | Give F1a the run's own column below the join | B5 difference below 0.5 K and 0.5 m/s | hours; output at high sites changes | MLS/SABER error over high ground rises |
| 5 | Use the re-read shift in the global forecast path | C2 difference 0; balloons at sites over 300 m from the grid ground | hours; changes 0-18 km too, so it needs a gate | balloons prefer the present way |
| 6 | Interpolate climatologies between mid-months in the next F1a refit | A9 jump under 1 K and 2 m/s; MLS/SABER error not worse | part of a refit | error rises by over 1 % |
| 7 | Water: fade to about 5 ppmv above 18 km, or give no `rh` there | A4 between 2 and 10 ppmv | an hour | none |
| 8 | Separate seed for the extension | B1 at most 1 % | minutes; every seeded output changes, so do it with another release change | none |

## Ideas killed

- Month blending at run time without a refit (E2).
- Seed reuse as a cause of wrong spread: no effect at n = 100.
- A 20 km value as a cure above 30 km: gain about zero.

## Not checked

- Whether the index files hold 2026 months, and whether the 2025-12 cut is a deliberate lock.
- Real IFS errors at 50 hPa.
- No live forecast was run: the forecast path was read, and only its site shift was run, on idealised columns.
- Height type of the TIDI winds; members other than recipe a; which net is right above 34 km at high sites.
- Changes made after a first look: the lidar reference minimum went from 200 to 100 columns (s1.127), and s1.124 and s1.125 were rerun because short climatology balloons had been counted as failures.
