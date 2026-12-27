# Answer to task_035

answered 2026-12-25 19:13; check it before use

# Answer to task_035: four upper-level issues without a candidate

## 1. Answer in 3 lines
- **iss.43:** almost none of the error is a wrong answer to inputs the net has (0 m/s, 0 K recoverable in my test). Tropics: the missing part is the QBO at other levels, so build **s1.174**. Warmings: state of the day, **WAIT** for live data.
- **iss.18:** the step at fault is the **one correlation matrix** in `strat_ext`. Run **s1.161**, but expect the three matrices to win: on 2019-21 the eight fail their own kill rule at 35-55 deg.
- **iss.15:** not under 5 % (u -32 % at 19-22 km with a true top), so it does not close by your rule, but it has no cure of its own: **WAIT**, merge with the polar 12-18 km work. **iss.38:** leave it above 90 km (**KILL**), keep s1.160 for 78-90 km.

No blueprint: the largest reachable gain (tropical u 27-34 km, about -20 % CRPS offline) is s1.174, which already has a mechanism, a rule and an offline pass. A second one would be a copy.

## 2. Evidence

### iss.43: state of the day, or a wrong answer?
Error of `strat_v2_fit2021` given the balloon's own 16-18 km, 45 comparison stations, 1992-2021, 114,339 rows. "Shared" = sd of the error common to all stations of the belt in that month, or on that day (day includes month).

| cell | RMSE | shared, month | shared, day |
|---|---|---|---|
| u 28 km, <15 | 6.95 m/s | **4.39** | 4.76 |
| u 28, 15-35 | 7.41 | 2.01 | 2.72 |
| u 28, 35-55 | 7.95 | 1.23 | 1.72 |
| u 28, >55N | 7.99 | 2.96 | **4.13** |
| u 28, >55S | 8.89 | 3.96 | 4.85 |
| u 32, <15 | 9.19 | **6.06** | 6.31 |
| u 32, >55N | 9.62 | 3.71 | **5.48** |
| T 28, <15 | 2.41 K | .67 | .97 |
| T 28, 35-55 | 3.31 | .63 | .90 |
| T 28, >55N | 4.88 | 1.55 | **2.52** |
| T 32, >55N | 5.47 | 2.04 | **3.20** |

- **Wrong answer to known inputs: about 0.** I regressed the error on season x QBO30/50, their squares and latitude, cross-fitted in 3-year blocks. RMSE gain 0.0 % in nearly every belt and height; the two exceptions are both >55S: u 28 +.8 % worse [+.2, +1.4], u 32 -1.2 % [-6.8, +5.4]. Refitting on the same inputs: **KILL**.
- **Tropics = QBO state, and it is knowable.** With seven QBO levels of the month before, the shared monthly sd at u 28 km falls 4.39 -> 3.37 m/s (RMSE -3.7 % [-10.0, +1.8], not clear of 0; a linear add-on on 2 stations). The full refit is far stronger: u 27-34 km CRPS -19.9 % [-24.3, -15.8], 2021 alone -11.3 % (`V3_SPRINT_PLAN.md:512`). **Candidate: s1.174.** T gains nothing.
- **Poles = vortex on the day, not knowable from our inputs.** North of 55N, Jan-Mar and Dec are 25-35 % of rows but 57-60 % of u and 67-70 % of T squared error (2001-21). Recent misses of other stations recover u -3.3 % at 1 day (s1.163, `:501`). **WAIT**, opt-in live mode only. s1.164 (`:502`) covers the monthly error shared by launches of one campaign.

### iss.18: one count per step
sd of 2 km steps, drawn / balloon, balloon's own top. Values are u at 24-30 km, 2001-21 (90,184 rows).

| step | count | at fault? |
|---|---|---|
| training data | training / comparison step ratio .93-1.04 outside the tropics (1.24 in the tropics, 2 stations) | no |
| noise size | correcting it: 35-55 1.14 -> 1.17, >55N 1.34 -> 1.40 | no, slightly worse |
| join at 18 km | join steps 1.00-1.06; the excess is there with a true top | no |
| knots of `EXT_M` | excess already at 24-30 km, where knots are 1 km apart | no |
| **one correlation matrix** | matrix per belt and low / high spread: 35-55 1.17 -> .98, >55N 1.40 -> 1.12 | **yes** |

**New check of the cure on 2019-21.** Matrices fitted on other stations 2009-18, judged on 5,995 comparison rows that reach 30 km. Difference from the three matrices (s1.138 form); minus = better:

| | all | <15 | 15-35 | 35-55 | >55 |
|---|---|---|---|---|---|
| served, step CRPS % | +1.08 [.76, 1.42] | +.68 | +.52 | +.46 [-.11, 1.20] | +2.94 [2.56, 3.30] |
| eight, step CRPS % | -.40 [-.60, -.21] | -.28 | -.08 | +.12 [-.05, .29] | -1.44 [-2.01, -1.01] |
| served, joint nats | +1.28 [1.04, 1.53] | +1.70 | +1.00 | +.37 [-.38, 1.03] | +1.99 |
| eight, joint nats | **+2.88 [.69, 5.36]** | -.57 | -.38 | **+.63 [.09, 1.13]** | **+12.0 [6.6, 15.9]** |

- Three against served: about 1 % of step CRPS, 3 % poleward of 55. CRPS at single heights cannot change. That is the best case for iss.18.
- Eight against three: steps a little better, whole column worse. The 35-55 kill clause of s1.161 (`:499`) is met again, and the polar loss is new: `strat_18_34.md` had -.51 there on 1991-2020. I did not find its cause; a near-singular matrix is my guess.
- Left over with the three, poleward of 55, 24-30 / 30-34 km: v 1.30 / 1.42, T 1.38 / 1.38 (served 1.62 / 1.81, 1.55 / 1.61). u is cured (1.02 / 1.07). So iss.18 shrinks but does not close.

### iss.15: what a right 18 km would give
From `scripts_carry_over/issue1_b5_a.out` (stack b5, 2019-21), CRPS change with the balloon's own top:

| | 19-22 | 23-26 | 27-30 | 32-34 km |
|---|---|---|---|---|
| u | -32 % | -19 | -11 | -3 |
| v | -33 | -22 | -14 | -6 |
| T | -32 | -13 | -4 | -2 |

- It sits poleward of 50: u -54 / -39 / -25 / -9 %. At 0-25 deg u is -14 / -3 / -1.
- `strat_ext` is not the fault: its response to the top matches the balloons' within .05. Reweighting, shrinking and a rebuilt join did not recover 5 %; a climatology top is worse (dr.18); mr.24 failed (`:734`).
- These are ceilings with a perfect top, not expected gains.

### iss.38: spread above 85 km
- **No flight measure we report needs it.** The max-q-alpha search is 2-18 km (`tempest_arknet/certify.py:29`), the gate profile is 0-80 km (`V3_SHIPPING_GATE.md:23`), and I found no use above 85 km by searching `tempest_arknet`.
- **78-90 km is already covered by s1.160** (`:498`): offline density -42 %, T -30 %. No new data needed.

| source | gives | size | licence |
|---|---|---|---|
| [SABER L2A](https://wind.nasa.gov/mission/draft-metadata/VITMO/NumericalData/TIMED/SABER/L2A.xml) | T, p, density, about 10-105 km, 2002 on | about 94 MB a day ([v2.07 note](https://cdaweb.gsfc.nasa.gov/data/timed/saber/level2a_netCDF/Version-2.07-Release-Notes)), so about 200 GB for 2016-21 | "Open Data" |
| [Aura MLS T v5](https://earthdata.nasa.gov/data/catalog/ges-disc-ml2t-005) | T, 261-0.001 hPa | not found | shared without restriction |
| [TIMED TIDI](https://catalog.data.gov/dataset/timed-tidi-vectors) | winds | not found | US government works notice; terms page not opened |
| [ICON-MIGHTI](https://icon.ssl.berkeley.edu/Data) | winds, about 90-300 km, Dec 2019-2022 | not found | not confirmed |

SABER, MLS and TIDI caches are already on disk. If someone later needs 90-105 km T and density, extend the s1.160 table; TIDI's residual sd of 47-50 m/s includes its own noise, so it cannot set a wind spread directly.

### Verdicts
| issue | verdict | best case |
|---|---|---|
| iss.43 QBO | candidate exists: s1.174 | tropical u 27-34 km about -20 % |
| iss.43 warmings | WAIT for live data | u about -3 % at 1 day |
| iss.43 refit on known inputs | KILL | 0 |
| iss.18 | candidate exists: s1.161, three matrices expected | step CRPS about -1 %, polar -3 % |
| iss.15 | WAIT, merge with polar 12-18 km | ceiling in the table above |
| iss.38 above 90 km | KILL | no measure uses it |
| iss.38 78-90 km | s1.160 as planned | density -42 %, T -30 % offline |

## 3. What could make it wrong
- **Two comparison stations in the tropics.** All tropical shares rest on them.
- **"Shared" is a lower bound for state.** Where a belt is wide, local weather lands in the rest, not in the shared part.
- **"0 recoverable" is for a smooth linear correction.** A sharp interaction could hide from it. My first version, with a fixed penalty, overfitted and made everything worse; I replaced it with a penalty chosen inside the training blocks.
- **Not fully out of year.** `strat_v2_fit2021` saw other stations through 2021, so its mean and spread are favoured on 2019-21; only the matrices were fitted through 2018.
- **True 16-18 km inputs** in iss.43 and iss.18, not model tops.
- **The matrix result depends on the fit sample.** Fitted on 2018 alone, the eight give joint +.56 [.18, .94] overall and +1.66 at >55, not +12. The sign holds, the size does not.
- Rows were capped per station, and the new check needs balloons that reach 30 km, which favours calm days.

## 4. Next experiment
**s1.174 first, then s1.161.** Both rules are already in the plan; keep them. Two additions, to be fixed before any run:
1. **s1.174:** also report cov90 of tropical u at 24-34 km on comparison stations with real model tops. Pass: .88-.92, or no further from .90 than the two-level net. This is the check the row still owes.
2. **s1.161:** add the whole-column joint score per latitude band. Pass for any winner: no band worse than the three matrices with a range clear of 0. On today's numbers the eight fail this at 35-55 and >55, so if time is short run only served against three.
   - Kill for iss.18 as a whole: three matrices less than 0.5 % better than served on 2 km step CRPS with real model tops.

**Not checked:** real model tops, unstable layers of the 2018-fitted matrices, the cause of the polar joint loss, the file sizes marked "not found", and how the 1.1-1.4 polar roughness that remains would be cured. South of 55S the day shares rest on few stations.
