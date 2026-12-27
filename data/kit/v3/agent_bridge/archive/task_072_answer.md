# Answer to task_072

answered 2026-12-26 11:23; check it before use

**1. Answer**
- One 10 m reading with 1 m/s error cuts the net's CRPS at 10 m by 62 % and brings it well below plain climatology (1.256 to .476). **But station climatology given the same reading is still better:** the net is 1.095 [1.072, 1.122] of it at 10 m, 1.35 at 30 m and 1.26 at 100 m on masts.
- So mr.51 does **not** turn the pad-wind loss into a win where the pad has its own wind record. It does win where the pad has none: .861 [.804, .912] against the nearest site's climatology with the same reading.
- Build it small, as an opt-in input for pads without a record, in its own table. It is not a FIXES item for the raw net.

**2. Evidence**

*What exists*
- `tempest/output/stack_atmosphere.py:77` `observe_pad`: needs u, v **and** T (any NaN skips the case), fixed error (1, 1, .5), no rejection of bad values. It is reached only through `StackAtmosphere.profiles(observe=...)`, an evaluation path.
- `tempest/calibrate/engmf.py`: `enkf_update`, `engmf_update`, `hybrid_update`. Tests: `tests/test_v3_s2_14.py`, `tests/test_v3_observe_loc_0sa.py`.
- s2.14 (`scripts/global/v3_s214_dol_surface.py`) passed at 0-3 km, but its reading was the sounding's own surface level, and it was not wired.
- The served API has a balloon update only: `tempest_arknet/api.py:667` (`balloon=`), `:705` `_launch_day`.
- **Missing:** a served input, a wind-only reading, a user-given error, a gate for bad readings, a test at 30-200 m, and a rival that gets the same reading.

*How I tested*
- Raw arm I seed 100, 2019-21. Linear ensemble update (EnKF) on the 10 m reading, for net and rival alike. Ranges are 95 % over stations. Ratios are fair CRPS of wind speed.
- **Masts and airports** (`truth_v3.npz`): the truth has speed only, so the reading is speed. Reading = the report's own 10 m speed + separate noise. Rival = the site's own 2014-18 quantiles; to carry the reading up to 30-200 m I tied its levels with the rank link seen at the *other* masts (about .7-.98). That link comes from 2019-21 masts, which helps the rival at 30 m and above, not at 10 m.
- **Balloons** (b5, 1,459 cases, 44 stations): reading = the balloon's own 10 m u, v + separate noise. Rival = `b5_clim_le2018`, real past profiles, so no borrowed link.

*Masts and airports: ratio to plain climatology, and net against rival with the same reading*

| height | sites | when | no reading | net, err .5 / 1 / 2 | climatology, err .5 / 1 / 2 | net / climatology, both with reading, err 1 |
|---|---|---|---|---|---|---|
| 10 m | 133 | all | 1.256 [1.206, 1.312] | .248 / .476 / .800 | .239 / .435 / .674 | 1.095 [1.072, 1.122] |
| 10 m | 133 | day | 1.208 [1.166, 1.254] | .233 / .447 / .746 | .228 / .419 / .655 | 1.067 [1.051, 1.086] |
| 10 m | 132 | night | 1.289 [1.225, 1.365] | .258 / .498 / .838 | .247 / .447 / .685 | 1.114 [1.083, 1.149] |
| 30 m | 15 | day | 1.315 [1.203, 1.419] | .377 / .513 / .783 | .237 / .387 / .619 | 1.328 [1.212, 1.458] |
| 30 m | 15 | night | 1.251 [1.142, 1.368] | .534 / .656 / .880 | .353 / .489 / .700 | 1.344 [1.244, 1.442] |
| 75-135 m | 8 | day | 1.029 [1.004, 1.059] | .745 / .806 / .891 | .582 / .690 / .837 | 1.167 [1.050, 1.310] |
| 75-135 m | 8 | night | 1.149 [1.081, 1.222] | 1.037 / 1.028 / 1.054 | .685 / .752 / .863 | 1.366 [1.175, 1.609] |
| 200 m | 1 | all | .994 | 1.200 / 1.175 / 1.108 | 1.368 / 1.261 / 1.133 | one forest mast: no verdict |

At about 100 m at night the reading does not clearly help the net on masts (net with / without: .895 [.719, 1.129] at 1 m/s).

*Balloons, u and v reading, err 1 m/s*

| height | when | no reading | net | climatology | net / climatology, both with reading |
|---|---|---|---|---|---|
| 10 m | all | 1.085 [1.045, 1.140] | .372 | .364 | 1.022 [.965, 1.083] |
| 50 m | all | 1.055 [1.024, 1.092] | .473 | .451 | 1.048 [1.000, 1.106] |
| 100 m | all | 1.033 [1.011, 1.058] | .588 | .562 | 1.045 [.994, 1.101] |
| 200 m | all | 1.020 [.999, 1.045] | .685 | .650 | 1.054 [.999, 1.109] |
| 200 m | day | 1.019 [.998, 1.044] | .599 | .551 | 1.088 [1.025, 1.151] |
| 200 m | night | 1.030 [.989, 1.074] | .763 | .716 | 1.067 [.983, 1.164] |

- With direction the two are close to a tie; the point value favours climatology at every height in the "all" rows. Other errors at 200 m, all hours: 1.060 (.5) and 1.024 (2).
- A speed-only reading is worth less: net at 10 m .716 against .372. Ask the user for direction.

*Coverage of the 90 % range (net / climatology)*
- Masts, 10 m: .803 / .912 without, .891 / .894, .882 / .891, .855 / .890 with error .5, 1, 2.
- Masts, 30 m: .810 / .875 without, .766 / .916 at 1 m/s. 75-135 m: .875 / .882 without, **.768** / .902 at 1 m/s. The update makes the net too sure aloft.
- Balloons at 1 m/s: 10 m .851 / .844, 100 m .833 / .840, 200 m .817 / .844.

*Why the net carries the reading upward badly on masts*

| | slope of upper wind on 10 m wind, observed / net | mean wind up there, observed / net |
|---|---|---|
| 30 m day | 1.19 / 1.00 | 6.43 / 4.53 |
| 30 m night | 1.24 / 1.04 | 5.65 / 4.07 |
| 75-135 m day | 1.64 / 1.08 | 5.31 / 4.94 |
| 75-135 m night | 1.48 / 1.12 | 5.96 / 4.94 |

The net's wind grows too little with height for a given 10 m wind. The update keeps that error and shrinks the spread around it. This is a fault of the raw net at masts, and a lead for training (8 to 15 sites only).

*Pads with no record.* Rival = the nearest other judge site's past, same month and hour (median 638 km away). Net / rival at 10 m, 133 sites: .887 [.839, .939] without a reading, .886 / .861 / .867 with error .5 / 1 / 2, all ranges below 1. By day .862, by night .847 at 1 m/s. With a site closer than 300 km (19 sites): .892 [.821, .958].

*Age of the reading.* When the reading is the next report in the same month and 3-hour slot (some an hour or less away, some the next day; the file has no report times), both lose: net 1.327, climatology 1.271 of plain climatology at 10 m, coverage about .55. An old reading with a small error does harm.

*Bad readings (balloons, 875 full columns)*
- Good readings refused by a gate of 4 sd: 0 to .23 %; 3 sd: about 1 %.
- A +30 m/s error is caught in 97.8 % at 4 sd (93.7 % at 5), +20 in 88 %, **+10 in only 27 %**.
- One +30 m/s value let through everywhere raises u CRPS at 0-1 km about elevenfold, so a gate is required.
- The idea's Huber rule does not suit a single reading: it limits a bad value but still uses it. A plain gate is simpler.

*Whole column, 1 m/s, gate 4 sd, fade 3-6 km:* u / v 50 m-1 km -32.5 [-39.1, -25.9] / -36.3 [-41.7, -30.4] %, 1-3 km -7.1 / -10.1 %, 3-6 km -2.6 / -1.6 %, T no clear change, above 6 km unchanged. With today's 10-14 km fade v at 9-12 km got 1.05 % worse, clear. The update takes .12 ms.

**FIXES or HIDES:** the raw net is unchanged. As a separate opt-in input it is honest; in the raw no-reading table it would be HIDES. Its table must show climatology *with the same reading*, never plain climatology alone.

**3. What could make it wrong**
- **The reading is flattered.** It comes from the same sensor and moment as the 10 m truth. The "62 %" at 10 m is mostly the reading scoring itself. Real pads add siting, height and time gaps. The levels above are fairer, but come from the same mast or balloon.
- Balloon levels near the ground are partly interpolated from the surface value, so 50-100 m gains there are too good.
- The fade (3-6 km) and gate (4 sd) were chosen on the cases that score them, so the build must be judged on seeds 200 and 300. Those share the same truth: they test the net's seed, not new weather.
- Few masts: 15 at 30 m, 8 at 75-135 m, 1 at 200 m.
- Only seed 100, only a linear update. I did not test `hybrid_update` or a separate link for stable nights. No GPU, no API run.

**4. Next experiment**
- **Build (about 40 lines + tests):** `pad_wind=None` through `_atmospheres` to `_global_climate_set`. Dict `u, v, sd, time_utc`; `sd` required, .3 to 5 m/s; error if non-finite, over 60 m/s, or more than 1 hour from launch. The 1 hour limit is my judgement, not fitted. Refuse `pad_wind` together with `balloon` in the first version. Set quality flag `pad-wind-update-mr51`, or `pad-wind-refused-gate`.
- **Tests:** None gives the same bits; members move towards the reading; larger sd moves them less; +30 m/s leaves the set unchanged with the flag; nothing changes above 6 km; bad input raises; same seed gives the same result; regional path says "not applied", as for `balloon`.
- **Tell users:** if the pad has years of its own wind records, those plus the reading are as good or better near the ground.
- **Order:** after `dr25_swap_s101` and `dr44-tie-pair`. This does not change the goal-2 pad-wind row, which stays a loss.
- **Training lead, separate:** the slope table above. Task 074 (forest masts) should split it by forest and open masts before anyone writes a loss.

## 1. id_and_title
- id: mr51-pad-reading
- title: Opt-in update of the climate set on one wind reading at the pad, with a gate for bad readings
## 2. target_bottleneck
- target: wind 0-1 km on launch day at a pad with no wind record of its own
- gap: without a reading the net is 1.256 of station climatology at 10 m (133 sites), and mostly by a fixed site offset that no input carries
## 3. thinking_move
- move: ASSUMPTION_DELETER: drops the assumption that the user knows nothing about the pad on launch day
## 4. exact_math_and_mechanism
- equation: x_i' = x_i + t(h) P H' (H P H' + r^2 I)^-1 (y + r e_i - H x_i), H = u, v at 10 m, P = member covariance, t = 1 below 3 km, cosine to 0 at 6 km. If |y - mean| > 4 sqrt(var + r^2) in u or v, the set is returned unchanged with a flag
- shapes: x (n, 132) = u, v, T at 44 heights; y (2,); gain (132, 2)
- fixes: not a FIXES item for the raw net. It is an opt-in input; counted in the raw table it would be HIDES, so it has its own table
## 5. code_insertion_point_and_shipping
- insertion: tempest_arknet/api.py:667 _global_climate_set, right after the balloon update and before thermo_column; reuse enkf_update of tempest/calibrate/engmf.py
- flag: pad_wind = None by default, dict(u, v, sd, time_utc) when used
- onnx: no change, runs after the net
- bundle_mb: 72.4
- latency_ms: 131 estimate, plus .12 measured for the update itself
- parity: pad_wind None returns the same bits as today
## 6. graveyard_clearance
- nearest: s2.14 surface reading update (passed, not wired), s1.200 balloon update (wired), mr31_hist pad history (0xd4, parked)
- difference: s2.14 needs u, v and T together and has a fixed error and no gate; s1.200 needs an earlier balloon; mr31_hist needs years of records at the pad
## 7. falsifiable_prediction
- metric: with a 1 m/s reading, u and v CRPS 50 m to 1 km fall by about 32 and 36 %, 1-3 km by about 7 and 10 %, T within 1 %, above 6 km no change
- flight: rail exit wind, weathercocking and drift in the first km use the wind of the day
- why: 10 m wind is linked to the wind above it inside the members, so the member covariance carries the reading upward
## 8. discriminating_screen_2019_21
- data: b5 balloons and tower judge sites 2019-21, raw arm I seeds 200 and 300, which this packet did not use
- hours: 0.3
- pass: on both seeds with error 1 m/s: u and v 50 m to 1 km at least 20 % better with range below 0, no u, v or T cell more than 1 % worse clear, 90 % coverage at 10-200 m not more than 3 points below the set without a reading, at least 95 % of +30 m/s readings refused, at most .5 % of good ones refused, under .5 ms, None bit for bit; and at 10 m at sites without a record the set beats the nearest site's climatology given the same reading, range below 1
- fail: any line missed keeps it out of the API
