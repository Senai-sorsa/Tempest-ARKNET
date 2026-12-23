# Faults of the 18-34 km layer itself, and repairs tried (2026-12-22)

CPU only, no gate run. Scripts and logs: `scripts_strat_18_34/`. Every number is measured and comes from the log named beside it, unless marked derived or guessed. [a, b] = 95 % interval. Bias = balloon minus model. Negative CRPS change = better.

## Bottom line
1. Pooled over 1991-2021 the layer is fine (bias at most 0.22 m/s and 0.01 K, cov90 0.89-0.90; d1_splits.log). The faults show in regimes: sudden warmings, some QBO phases, the far south, and whole years.
2. **The main fault is an error shared by many stations for weeks.** The model does not know the current state of the stratosphere. Members treat the error as independent per launch, so spread for monthly means is about 3 times too small.
3. **Largest gain, needs live balloons:** correct with the recent misses of other stations. u CRPS at 23-34 km -3.3 % [-3.9, -2.7], tropics -10.8 % [-13.8, -7.8]. It passes its rule.
4. **Best repairs without live data:** eight noise matrices (PASS), a spread factor per latitude band (PASS), and a shared monthly error in the members (rule met in 7 of 8 cells).
5. All tests give the net the balloon's own 16-18 km values, so they already assume a perfect 18 km top. Gains in the full chain are not measured.

## Rows used
- Diagnosis: 45 comparison stations 1991-2021 (never trained on, but their years mostly were), and 719 other stations in 2021. The shipped net used 2021 at those other stations to stop training and to fit its noise, so 2021 there is not fully unseen by it.
- Repairs that need unseen years: small CPU copies of the net with 5-year blocks left out, judged on the comparison stations (station and year unseen), plus 2021. The copy is a fair stand-in: within 1.0 % of the shipped net's CRPS on 2021 in every band (rule was 2 %; e7_ship.log).
- DEV 2022-23: looked at only, nothing fitted or chosen on it.

## Part 1: faults
| # | Fault | Size | Who notices | Log |
|---|---|---|---|---|
| 1 | Sudden warmings, north of 50 N, days 0-15 | 1991-2021: u -2.2 / -5.2 / -7.8 m/s at 19-22 / 23-26 / 27-30 km, cov90 .87 / .82 / .81; T +2.5 K at 27-30. 2021: u -12.2 m/s, cov90 .69 at 27-30 | winter launches in the north | d1_splits |
| 2 | Bias shared by a whole year | u 27-30 km, spread of yearly bias: 0.86 m/s all, 2.26 tropics, 1.57 south of 40 S; tropics 1992 +7.7 m/s; T 0.26 K | campaigns, trend and climate users | d3_people |
| 3 | QBO phase, tropics | 1991-2021: u 32-34 km +2.0 m/s (qbo30 -20 to -8), -1.6 (-8 to 0). 2021: +13.0 m/s, cov90 .74 (-20 to -8) | tropical launches | d1_splits |
| 4 | 2021 as a whole (719 stations) | u +0.8 / +1.5 / +2.0 m/s and T -0.2 / -0.5 / -0.8 K at 23-26 / 27-30 / 32-34 km; u cov90 .85-.87; spring north of 45 N: u +5.4 at 27-30, +6.6 at 32-34 | everyone | d1_splits |
| 5 | South of 60 S | u and T cov90 mostly .84-.87; T 32-34 +0.8 K; spring u 32-34 +4.2 m/s; autumn T 32-34 cov90 .78 | Antarctic users | d1_splits |
| 6 | Polar members too rough | 60+: T roughness 2.0 x balloons, 99 % shear 1.7 x, layers steeper than -9.8 K/km 0.45 % (balloons 0), Ri < 1 in 3.1 % (balloons 0.10). With the 3 matrices of s1.138: 1.55 x, 1.25 x, 0.14 %, 0.89 % | loads, turbulence | d2b_joint |
| 7 | Tropical members too smooth | T roughness 0.77 x (3 matrices: 0.82); u wave power at 5-11 km wavelength about 0.55 x; heights tied too closely (T25-T30 correlation .37, balloons .08) | shear and wave users | d2b_joint |
| 8 | No wave link between u and T | tropics u27-T25 +.13 and u25-T27 -.15 in balloons, 0 in members | wave users; small | d2b_joint |
| 9 | No link between sites | error correlation at 30 km, 0-300 / 300-700 / 700-1500 km apart: u .81 / .65 / .35, T .77 / .64 / .51. Members at two seeds: 0; at the same seed: 1 | launch plus landing site, networks | d3_people |
| 10 | Density spread slightly narrow | bias at most 0.08 %; error 0.94 % at 25 km, 1.34 % at 30 km; cov90 .84 / .85, tropics 25 km .80 | density users | d3_people |
| 11 | Bad balloon T at 32-34 km, tropics | 53 rows beyond 5 sd, all from 3 stations (2021). They raise rms z from 1.05 to 2.08 | anyone who scores there | d2b_joint |

Faults 1, 3, 4 and 6 touch open or known rows (s1.115, s1.125, s1.126, s1.138); the sizes here are new. I did not find 2, 9 or 11 for this layer in a short search of the plan and idea list.

**DEV look:** the 2021 biases continue: u +1.5 / +1.8 / +1.6 m/s and T -0.6 / -0.8 / -0.4 K in the same bands (d1_splits.log).

**Radio occultation as second instrument** (T, 68,701 profiles 2006-2021, climatological winds as input; d4_ro.log)
- Far from balloons (over 1000 km) the model is not worse than near them. The difference is at most 0.35 K everywhere except 32-34 km south of 50 S (-0.89 K, where the far side is the better one).
- It confirms the southern fault: 25-30 km far from stations, winter +1.25 K [0.56, 2.09], spring +1.40 K [0.62, 2.11].

**Checked, no real fault** (d3_people.log)
- Burst height: at most 0.10 m/s and 0.02 K.
- Unseen stations: at most 3 of 41-44 stations beyond the flag in any band; worst u +2.9 m/s at 40 S.
- Day minus night: model and balloons differ by up to about 0.4 K at most heights (0.64 K at 30 km in the 1990s, very wide interval). Mild.
- Pressure: balloon against hydrostatic +0.01 to +0.03 %.

## Part 2: experiments
Rules were written at the top of each script before the run.

| # | Model or repair | Pass rule (short) | Result | Verdict | Live data? | Log |
|---|---|---|---|---|---|---|
| 1 | **8 noise matrices** (4 latitude bands x low/high spread) against 3 (s1.138 type) | joint log score better; step CRPS nowhere > 0.3 % worse; polar layers past -9.8 K/km at most .05 %; roughness .85-1.15 in 7 of 8 cells | joint -0.48 nats [-0.66, -0.29]; step CRPS -0.37 % [-0.47, -0.28]; polar .022 % (3 matrices .070); 8 of 8 cells | **PASS** | no | e1_noise |
| 2 | 4 matrices, latitude only | same | joint +0.11 [-0.11, +0.32]; polar .090 % | FAIL | no | e1_noise |
| 3 | Random vertical waves, small net sets their power | same | joint +0.79; polar .085 % | FAIL | no | e1_noise |
| 4 | Weather-dependent factor noise, small net | same | joint +1.62; but step CRPS -0.42 %, polar .013 % | FAIL | no | e1_noise |
| 5 | **Spread factor** per band and height (u 1.00-1.17; 1.36 at 34 km in the south) | cov90 .88-.92 for u, T at 23-34 km; CRPS at most 0.2 % worse | u cov90 .867-.877 -> .901-.903; 2021 .851-.862 -> .889-.896; worst CRPS +0.18 % (T 2021) | **PASS** | no | e6_year |
| 6 | **Recent misses of other stations**, 20-day mean, same band | u 23-34 km at least 2 % better, interval clear of 0 | see below | **PASS** at 1 and 10 days, FAIL at 30 and 90 | **yes** | e6_year |
| 7 | **Shared monthly error** in members, scored on station-month means | cov90 from < .80 to .85-.95 | .43-.56 -> .89-.96 | 7 of 8 cells (T 30 km 2021 is .96) | no | e6_year |
| 8 | Noise tied over distance, c x exp(-d/L) | difference and average of two sites better than independent and than identical noise | difference u -1.7 %, T -2.2 % against independent, about -24 % against identical; average u against identical -0.1 % [-0.4, +0.2] | FAIL, on that one cell | no | e8_space |
| 9 | Net fed with 12 numbers for the state of the stratosphere, from other stations up to the day before | u 23-34 km 2 % better; no other band > 0.3 % worse | see below | FAIL on the side rule | **yes** | nets2, scores |
| 10 | Two-Gaussian net ("mix") | as 9 | **partial**: folds 0 and 1 of 7; u at 23-34 km between -1.0 and +1.2 % (derived) | not decided, no sign of 2 % | no | nets2, nets |

**Experiment 1, more.**
- Weak spot: 35-55 degrees, joint +0.81 nats and step CRPS +0.28 % [0.20, 0.36], just inside the rule.
- DEV look: joint -0.68, step CRPS -0.70 %, polar layers .047 % (3 matrices .140). Roughness is in range in only 6 of 8 cells there (u .83 at 15-35, T 1.21 at 55+) (e1b_look.log).
- `carry_over.md` tested real balloon error columns as noise and found PASS. The two were not compared directly.

**Experiment 6, recent misses: u CRPS change at 23-34 km, %**
| Balloons known up to | all | tropics | 2021 |
|---|---|---|---|
| 1 day before | -3.33 [-3.89, -2.70] | -10.8 [-13.8, -7.8] | -4.27 [-5.77, -2.60] |
| 10 days | -2.08 [-2.50, -1.59] | -8.7 [-11.8, -5.7] | -2.51 [-3.43, -1.52] |
| 30 days | -0.74 [-1.02, -0.45] | -5.5 [-7.7, -3.2] | -0.82 |
| 90 days | +0.05 | -0.7 [-1.5, +0.5] | -0.09 |

T gains 3.0 % at 1 day and 1.6 % at 10 days; v gains nothing. North of 50 N u gains 4.8 % and south of 50 S 4.1 % at 1 day. The tropical gain passes the charter's 5 % line even at 30 days. Misses beyond 6 sd were left out of all e6 tests.

**Experiment 7, what the user would see.** The 90 % range of a monthly mean at 25 km grows from 4.1 to 11.6 m/s for u and from 1.9 to 4.9 K for T. The old range held the truth about half of the time.

**Experiment 9, state-aware net** (scores.log, left-out years)
- u 23-26 / 27-30 / 32-34 km: -2.9 / -5.8 / -5.0 %. Tropics -17.6 % [-21.7, -13.3]. North of 50 N within 45 days after a warming: u -22.1 % [-31.6, -11.7], T -23.9 % [-30.3, -17.6].
- It breaks the side rule: v 19-22 km +0.5 % [+0.5, +0.7]. **South of 50 S T gets 8.0 % worse** [+5.6, +10.9].
- Against the shipped net on 2021: u 27-30 -4.2 % [-7.4, -0.9], v 27-30 +1.3 % (e7_ship.log).
- In 2021 the stations that feed the state are among those judged, a small leak. The left-out blocks have no such leak.
- It is the strongest lead for warmings, but needs a new test with the harm removed.

## What a real launch site has
- **Needs live balloons from other stations:** 6 (up to 1 or 10 days before launch) and 9 (up to the day before). Usable for a launch in the next days. Not usable for climate mode or a date far ahead.
- **Needs nothing new at run time:** 1, 5, 7, 8.

## Ranked proposals
1. **Recent-miss correction for u and T, as an opt-in live mode.** Cost: one small table per band plus a feed of recent balloons. Pass: with the shipped net and real model tops, u 23-34 km at least 2 % better in the full chain, interval clear of 0. Kill: under 1 %, or any band more than 0.3 % worse. Risk: the feed stops; then fall back to no correction.
2. **Eight noise matrices instead of the three of s1.138.** Cost: minutes of CPU, same kind of bundle key. Pass: rule of experiment 1 with real tops, and no worse than the real-error-column noise of `carry_over.md`. Kill: 35-55 degrees more than 0.3 % worse in step CRPS, or that other noise wins.
3. **Shared monthly error in members** (new ability: honest ranges for campaign means). One draw per month and region is shared by all launches; the single-launch spread stays the same. Pass: monthly-mean cov90 .85-.95 in all 8 cells, single-launch CRPS within 0.2 %. Kill: single-launch cov90 leaves .88-.92.
4. **Spread factor per latitude band.** Cost: one table. Pass: rule of experiment 5 with real tops. Kill: spread is already wide enough there. Fit it after 1 and 2, since both change what is missing.
5. **State-aware net, second version:** state inputs for u and T only, switched off south of 50 S. That choice comes from the result above, so it needs fresh evidence (other stations or other blocks). Pass: rule of experiment 9. Kill: u gain under 2 % beyond proposal 1, or T south of 50 S worse by more than 0.3 %.
6. **Noise tied over distance, for two-site requests.** Scale about 900-1100 km for u, 1400-1700 km for T. Differences between sites under 300 km apart gain 8.2 % for u and 6.1 % for T against independent noise. Pass: difference better than independent noise and average no worse than identical noise. This is softer than the rule it failed, so test it on new pairs. Kill: cov90 outside .85-.95.
7. **Screen T at 32-34 km from the 3 tropical stations** before any scoring or refit. Kill: a second instrument supports those values.

Really new idea: treat the error as a **shared state of the stratosphere**. Estimate it when balloons are live (1, 5); draw it once per month and region when they are not (3); tie sites by distance (6).

## Killed
- Noise by latitude only; random-wave noise; weather-dependent factor noise (experiments 2-4, in these forms).
- Recent misses 90 days old: no gain. 30 days old: worth it in the tropics only.
- Burst-height, solar-angle and per-station corrections: nothing large enough to correct.

## Not checked
- Prepared but not run: state net with a 30-day delay, nearest past columns, EOF with a turning QBO phase, boosted quantiles, and stacks of these with the net. Mix folds 2-6 were stopped.
- Any repair with real model tops from the 0-18 km chain; any two repairs together.
- Whether the shared monthly error also fixes yearly means.
- Radio occultation after 2021; winds have no second instrument here.
- The cause of the bad T values at the 3 tropical stations.
- Warming results rest on few events.
