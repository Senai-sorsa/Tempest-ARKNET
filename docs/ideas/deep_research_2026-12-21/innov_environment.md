# innov_environment: what atmospheric science knows that the model does not use

Written 2026-12-22. CPU checks only: no training, no gate, no GPU. Scripts and logs: `scripts_innov_environment/`. Negative = better everywhere.

## 1. Bottom line

1. **One idea passed its rule: the state of the global flow about a week earlier.** 20 patterns of the 5-day mean flow ending 5 days before the date, turned into a shift for each place. On DEV balloons, on top of the current stack: u 5-12 km -1.27 % [-2.27, -0.29], u 12-18 -1.87 %, T 12-18 -1.88 %, T 5-12 -0.69 % [-1.39, +0.02]. No cell significantly worse.
2. It hardly helps v at 1-12 km: -0.25 % and -0.09 %, both intervals include 0. That cell stays unsolved.
3. It is new information (from ERA5 already on disk), not better use of the present inputs. It works only when ERA5 up to 5 days before the date exists, as `vf50` already needs. **Whether that is allowed for wind is a user ruling.**
4. The gain is uneven: for u it is mostly 2023 (2022 alone is not significant), and the DEV years have been looked at often. It needs a gate.
5. Killed: response maps of the daily indices per place. They pass on ERA5 and give nothing on the stack.

## 2. Pass rules, written before the runs

- Stage 1 (ERA5 <= 2021, unseen year groups): squared error <= -0.4 % with interval below 0 in u or v at 850-500 hPa AND at 400-200 hPa; no variable x layer worse with interval above 0.
- Stage 2 (maps fitted <= 2018, strength per cell chosen on 2019-21, shift added to the stack, DEV 2022-23): CRPS <= -0.3 % with station interval below 0 in at least one of u, v at 1-5, 5-12 km; no cell above +0.2 % with interval above 0.
- Added before stage 2 ran: a placebo with inputs taken 365 days earlier.
- The month-block, year, zone and gap-2 tables (`apply_dev2.py`) came **after** the result was known. They are descriptions, not tests.

## 3. Findings (all measured)

### 3.1 ERA5, unseen year groups (`telemap.py`, `stage1.py`, `stage1.log`)

Squared error in %, 1500 random places, layers 850-500 / 400-200 / 100 hPa. CRPS moves by about half of this.

| Step | u | v | T |
|---|---|---|---|
| index maps per place, against the same slopes as a function of the net's place inputs | -1.7 / -1.1 / -1.1 | -0.41 / -0.33 / -0.48 | -1.1 / -1.3 / -0.9 |
| flow patterns, gap 5 days, on top of the index maps | -2.3 / -3.7 / -4.4 | -0.51 / -0.64 / -1.3 | -3.1 / -3.5 / -3.6 |
| flow patterns, gap 5, against climatology + slow drivers | -4.3 / -6.6 / -7.6 | -0.84 / -1.1 / -2.0 | -4.4 / -6.2 / -6.6 |
| same, gap 2 | -8.6 / -12.1 / -14.3 | -2.4 / -3.1 / -5.2 | -8.4 / -9.5 / -9.2 |
| same, the day itself (not usable, a reference) | -15.7 / -18.5 / -20.9 | -6.4 / -7.2 / -10.9 | -12.6 / -12.7 / -11.4 |

- Both ideas pass stage 1. The intervals rest on only 7 year groups.
- **Bound:** even the same-day values of these 20 patterns would lower v CRPS at 1-12 km by only about 3-3.5 % against climatology + slow drivers. v is carried by weather systems smaller than these patterns. More patterns could raise this; not tested.

### 3.2 On the stack, DEV balloons (`apply_dev.py`, `apply_dev2.py` and logs)

Flow patterns, gap 5 days. Mean of draws a, b, c, which share one ensemble mean, so they are not three confirmations. 1056 cases, 44 stations.

| Cell (km) | Strength | CRPS %, station blocks | Month blocks | 2022 | 2023 |
|---|---|---|---|---|---|
| u 1-5 | 0.50 | -0.63 [-1.20, -0.09] | [-1.19, -0.08] | -0.18 | -1.09 |
| u 5-12 | 0.75 | -1.27 [-2.27, -0.29] | [-2.19, -0.28] | -0.65 | -1.87 |
| u 12-18 | 0.75 | -1.87 [-2.78, -1.02] | [-2.98, -0.68] | -1.20 | -2.51 |
| v 1-5 | 0.50 | -0.25 [-0.53, +0.03] | [-0.54, +0.04] | -0.37 | -0.14 |
| v 5-12 | 0.75 | -0.09 [-0.44, +0.28] | [-0.51, +0.37] | -0.20 | +0.03 |
| v 12-18 | 0.75 | -0.71 [-1.22, -0.18] | [-1.29, -0.09] | -0.89 | -0.54 |
| T 1-5 | 0.75 | -0.50 [-1.55, +0.58] | [-1.12, +0.13] | -0.50 | -0.50 |
| T 5-12 | 0.75 | -0.69 [-1.39, +0.02] | [-1.30, -0.06] | -0.75 | -0.63 |
| T 12-18 | 0.75 | -1.88 [-3.40, -0.28] | [-2.90, -0.81] | -2.37 | -1.41 |

- **Passes stage 2** through u 1-5 and u 5-12 km.
- For u, every 2022 interval includes 0 and every 2023 interval excludes it. One reading is that part of the u gain is the slow change of the Pacific in 2023 (**guess**, not separated).
- Zones: u gains most in the northern extratropics (u 5-12: -1.89 %), T in the tropics (T 5-12: -3.2 %, T 1-5: -2.5 %). The southern extratropics are not significant for u.
- Placebo: the 2019-21 bench chose strength 0 or 0.25; DEV then changed by at most +0.15 %. At full strength it was 0.7 to 2.9 % worse. So the method does not create a gain by itself.
- The 2019-21 bench lies inside the nets' training years and has no later post steps, so the chosen strengths may not be the best for the current stack.
- Gap 2 (reference): u 5-12 -2.29 %, v 1-5 -0.84 % [-1.53, -0.10], v 5-12 -0.68 % [-1.41, +0.14], T 5-12 -1.77 %. Recency is what v needs.

### 3.3 Index response maps on the stack: fail

- u 1-5, u 5-12: the 2019-21 bench chose strength 0. v 1-5 +0.21 % [-0.16, +0.57], v 5-12 +0.06 %, T 5-12 +0.11 %, T 12-18 +0.12 %.
- Added to the flow patterns they bring nothing (u 5-12 -1.10 % against -1.27 %).
- `wind_hard_cells.md` studied the same route with maps from balloons: some v gain for known stations, none it could repair for places without a station.

## 4. Ideas, strongest first

### Idea 1. Lagged global flow patterns as a shift of the members

- **Type:** neither (a) nor (b) as asked: sharper through a **new input** from data on disk.
- **Change:** for date t, let A(t) be the anomaly of z500, u850 and u200 in 10-degree cells, averaged over t-9 to t-5 days; s_k(t) = its scores on 20 patterns fitted <= 2018. For place x, level p and variable y in {u, v, T}:
  `shift(x,p,t) = sum_k s_k(t) * [a_k + b_k cos(year) + c_k sin(year)](x,p)`, ridge fit on daily ERA5 <= 2018 next to the slow drivers.
  Then `member += strength(y, layer) * shift`, interpolated in height, 0 below 1 km. All members move together, so the spread and the within-profile departures stay as they are, apart from the smooth profile added.
- **Files:** score table built like `vortex_index.py --daily`, a table entry in `tempest/ingest/vortex.py`, the maps as one array file, a post step.
- **Mechanism:** large-scale waves and tropical heating persist and spread over one to three weeks. A linear model built on observed patterns is reported to match a full forecast model at weeks 2 and 3 (Winkler et al. 2001; Newman et al. 2003: **search summary only, papers not read**; https://www.psl.noaa.gov/psd1/pubs/2001/details/winkler_01abs.html).
- **Expected in a gate (inferred):** u 5-12 about -0.5 to -1.3 %, u 12-18 and T 12-18 about -1 to -2 %, T 5-12 about -0.5 %, v 1-12 a tie. Confidence medium for u and T above 5 km, low for v.
- **Next kill test:** the standard gate on DEV with these fixed strengths, including tails, RH and joint scores. FAIL if any CRPS or tail cell is more than 0.5 % worse with interval above 0. Then the slow-signal check in section 6.
- **Cost:** CPU minutes. **Cells at risk:** v 5-12, tails of speed, and u-T consistency, because each cell has its own strength.
- **Closest tried:** T43b, one daily jet number per hemisphere (u300, 30-60 degrees, same timing) as a net input: neutral, not adopted. This differs in using 20 patterns and a response per place, which a net without lat/lon cannot learn directly. GX-I17c (NAO, PNA, MJO) gave u 1-5 km -0.3 %. `vf50` is already in the stack, so the T 12-18 gain comes on top of it.
- **Limits:** for dates without recent ERA5 the shift must be 0, so far-future use gains nothing. ERA5's first release is about 5 days behind real time (**search summary only**), so the timing is tight. The first release can differ from the final one; not tested.

### Idea 2. The same shift as an input of the net

- **Type:** as idea 1. **Change:** give the net the mapped shift profile (a few vertical scores) instead of adding it afterwards, so it can also narrow the spread and choose the strength by season and place.
- **Evidence:** guess. **Pass rule:** beats idea 1 by 0.3 % in u 5-12 or T 5-12 with interval below 0, no cell 0.5 % worse.
- **Cost:** a fine-tune, so later. The training rows need shifts from maps that did not see their year, otherwise the net trusts them too much. Do it only if idea 1 passes its gate.

### Idea 3. A shorter gap, if a faster source is ever allowed

- Gap 2 instead of 5 days: roughly twice the gain (3.2), and the only variant here where v 1-5 km is significant. ERA5 cannot supply it in real use, and new data is out of scope. Recorded as a reference only.

No type (b) idea is brought: I tested none, and those I considered are covered below.

## 5. Killed or set aside

**Killed by measurement:** index response maps per place (3.3).

**Already covered in this project:** tropopause-relative heights, jet or flow frame, Richardson-number loss, spectrum loss, lagged ENSO/QBO, lapse-rate adjustment, regime mixtures (`V3_CLOSED_IDEAS.md`, `ideas.jsonl`).

**Set aside by judgement (inferred, not measured):**

| Topic | Why |
|---|---|
| Stratospheric warmings | `vf50` already carries the polar vortex state |
| Equatorial waves, MJO | MJO indices are in; the flow patterns hold part of the rest |
| Potential vorticity, thermal wind | link T and wind to each other, but the day's flow is not an input |
| Inertial oscillation, low-level jets, similarity theory | act mostly below 1-2 km, not in the unsolved cells |
| Gravity waves, turbulence spectra, aviation turbulence | random phase: could shape members, cannot sharpen the mean; structure functions already match |
| Space weather | acts far above 18 km |
| Oceanography, planetary atmospheres, wind energy | not searched |

## 6. Open questions

1. **User ruling:** may wind and T use ERA5 up to 5 days before the date, as `vf50` does?
2. How much of the u gain is slow signal (2023)? Test: remove the 90-day mean from the scores and repeat.
3. Not scored: tails, RH, 0-1 km, joint scores, 2019-21-chosen strengths on the full stack.
4. Not tried: more or fewer than 20 patterns, other gaps, tropical rain or heating. 20 patterns hold 44 % of the 5-day variance.
5. The maps use each place's own ERA5 history. That exists everywhere on the grid, but the balloon check covers only 44 stations, all within 17 km of a stored point.
6. The scripts read a scratch folder passed as an argument; `telemap.py` rebuilds it in about 2 minutes. That 0.23 GB scratch file was loaded without the RAM lock.
