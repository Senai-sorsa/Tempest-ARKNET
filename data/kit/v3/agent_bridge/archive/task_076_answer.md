# Answer to task_076

answered 2026-12-26 15:12; check it before use

# task_076: low Ri at 6-12 km, seven times too many: cause

## 1. Answer
1. The excess is made by adding another day's T departure in kelvin to an ERA5 profile. Three quarters come from the departure at factor 1, the rest from the factors 1.4 (T) and 1.3 (wind). ERA5 rows (.1 to .5 per 1,000), float16 steps (0) and wind spread are not the cause.
2. It costs no Rule S cell, peak shear or flight measure. **But 6-12 km carries half of the excess in the goal-2 low-Ri guard** (5.2 times, 0xde), so it can be ranked below 0-30 m, not dropped.
3. **Close, no Blueprint.** The best target I found should bring the net from about 57 to 44 per 1,000; the guard needs about 11. A target repair alone cannot meet that guard.

## 2. Evidence
Low Ri (< .25) per 1,000 layers. Chain: rows through 2018, belts weighted as b5. Nets: b5 2019-21.

**Q1. Chain**

| Step | 6-9 km | 9-12 km |
|---|---|---|
| Balloons through 2018 | 5.6 | 6.7 |
| Balloons 2019-21 | 9.2 | 8.0 |
| ERA5 rows | .1 | .5 |
| ERA5 rows in float16 | .1 | .5 |
| + another day's departure, factor 1 | 46.9 | 47.9 |
| + wind factor 1.3 only | 58.2 | 58.9 |
| + T factor 1.4 only | 78.7 | 72.1 |
| Both factors, every row | 89.9 | 83.4 |
| Real target (70 % of rows take a departure) | 63.0 | 58.7 |
| Net `mr33_siteT10_lw3` | 57.6 | 60.8 |
| Net `dr25_swap_s101` | 49.3 | 52.8 |

Belts below 30 / 30-60 / above 60 deg, then winter / summer half year of the own hemisphere:

| | 6-9 km | 9-12 km |
|---|---|---|
| Balloons 2019-21 | 8.1 / 9.4 / 10.3; 10.5 / 8.0 | 11.1 / 11.2 / 1.7; 9.1 / 6.9 |
| Real target | 63.7 / 73.8 / 51.9; 69.2 / 56.7 | 75.9 / 81.0 / 18.4; 57.3 / 60.0 |
| Net | 55.0 / 68.7 / 49.8; 63.6 / 51.8 | 76.1 / 87.5 / 18.6; 59.7 / 61.9 |

Every belt and season has it. The net sits at the level of its target (-5 and +2), but see "clean target" below: that does not mean the net adds nothing.

**Q2. Which part of the net is wrong?** I gave the net the balloons' distribution of one quantity at a time and kept the ranks.

| Taken from balloons | 6-9 km | 9-12 km |
|---|---|---|
| Nothing (net as it is) | 57.6 | 60.9 |
| Shear distribution | 53.0 | 56.1 |
| Rank link of shear and stability | 47.9 | 52.5 |
| **Stability (N2) distribution** | **17.4** | **21.2** |
| All three | 5.4 | 6.7 |

- So it is the T gradient. Wind spread gives -8 %, the missing tie -14 to -17 %, N2 -65 to -70 %.
- It is the **cold tail of the gradient, not its width**. Net sd of dT/dz is at or below the balloons' in five of six boxes. The .1 % point is -9.4 to -10.6 K/km in balloons and -13.4 to -16.5 in the net. Balloons stop at the dry adiabat; an added departure crosses it. Layers with N2 below 0: 33 to 36 per 1,000 in the net.
- It is not a weak gradient near the tropopause: 6-9 km is as bad as 9-12 km, and the polar 9-12 km box, where the tropopause sits, is the best one.

**A clean target does not cure the net.** The dr.40 arms use the balloon's own T with no random departure of T or wind. Counted like the guard, 875 complete cases:

| Net | 6-9 km | 9-12 km | Guard ratio (all layers from 1 km) |
|---|---|---|---|
| Balloons | 8.8 | 10.3 | 1 |
| `mr16_s100` (its reference) | 53.4 | 69.6 | 5.65 |
| `dr40_ownTraw_nw_s100` | 33.6 | 56.2 | 4.56 |
| same with `ss_link_weight` .05 | 27.5 | 49.2 | 4.18 |
| `dr25_pick8` | 37.3 | 50.6 | 4.68 |
| `dr25_swap_s101` | 48.7 | 57.7 | 5.01 |
| `dr25_stlaw_s101` | 55.2 | 61.1 | 5.23 |

The best of them is still 4.2 times. Caution: these are short fine-tunes from a net trained on the old target, and their T is spliced to that net high up, so 6-9 km is the fairer line. The rest is what the net and its noise head do by themselves (0xc0 found the same for false layers).

**Q3. What it costs**
- Mean peak layer shear, balloons / net: .0101 / .0091 at 6-9 km, .0118 / .0106 at 9-12 km. Too low, not too high.
- `dr25_swap_s101` has 14 % less low Ri here, and no cell, peak load or flight measure changed (0xdf).
- Diagnosis only, not a product: lifting every low-Ri layer out of finished members made T CRPS .23 and .30 % worse. There is no hidden score to win.
- What shows it: soundings with any such layer, 4 % in balloons and 21 % of members; and the guard. Arm I seed 100, share of the guard's excess by height:

| 1-3 km | 3-6 | 6-9 | 9-12 | 12-18 |
|---|---|---|---|---|
| .18 | .10 | .23 | .27 | .22 |

Seeds 200 and 300 agree within .01. **3-6 km, where most work has gone, is only a tenth of the guard's excess.** Even a perfect 3-6 km would leave the ratio near 4.8.

**Q4. Best repair of the target, and its ceiling.** 4,478 balloon-ERA5 pairs through 2018, every row takes a departure, wind factor 1.3:

| Target | 3-6 | 6-9 | 9-12 km | N2 < 0 | sd of N2 (1e-4) |
|---|---|---|---|---|---|
| Balloons | 8.7 | 11.8 | 13.2 | 2.9 / 2.3 / 2.8 | .70 / .97 / 1.60 |
| Kelvin, factors 1.3 / 1.4 (now) | 65.9 | 101.8 | 96.9 | 41.9 / 66.1 / 63.6 | .88 / 1.13 / 1.79 |
| Kelvin, T factor 1 | 27.7 | 53.4 | 57.2 | not printed here | .70 / .98 / 1.55 |
| Log ratio of N2, shift .2e-4 | 18.9 | 33.9 | 37.6 | 2.9 / 2.6 / 3.2 | .71 / .99 / 1.58 |

- The log ratio takes the donor's N2 over its own ERA5 N2 and multiplies the row's N2: `N_new = (N_i + c) exp(r) - c`, `r = log((N_obs,j + c) / (N_era,j + c))`, c = .2e-4 s^-2. It is the shifted form named as next variant in the open idea `depart-log-stability`. It matches the balloons' N2 spread and unstable share, and cuts target low Ri by 61 to 67 %.
- Earlier target changes reached the net with a factor of about .38 (0xcc). That gives -23 to -25 % in the net, about 57 to 44. This is an estimate, not a measurement.

**Also owed: `mr33_lx10_lw3_b2`, second seed, rule 0xd1**

| Line | Seed 0 | Second seed | Read |
|---|---|---|---|
| 1. Turning gap closed (asked .40, mean of seeds) | .81 | .83 | met |
| 2. v-T tie 0-1 km (asked .24) | .313 | .317 | met |
| 3. Low Ri 3-6 km | -.6 [-1.2, +.1] | .0 [-.6, +.7] | met |
| 4. No clear cell over 1 % worse | met | speed above q90, 12-18 km **+1.10 % [+.09, +2.08]** | **missed** |

By the letter this is a **fail on line 4**. For your decision: the same cell was -.38 % [-1.47, +.66] on seed 0, so the two-seed mean is +.36 %. The score is a tie (mean of 15 cells +.04 %), stability passes, and there is one new advisory flag (SH-5, T 15-18 km). I recommend: record the fail, do not adopt, no third seed only to rescue it. The turning and v-T gains are real on both seeds, so the idea stays worth carrying into a new base, with this cell named in the rule beforehand.

## 3. What could make it wrong
- **Yardstick.** Balloon profiles are straight lines between reported levels, which can hide thin low-Ri layers. The true excess may be below 7 times. I did not test this here; it is the first step of task_083, part 2.
- The .38 factor comes from 3-6 km. If more passes through at 6-12 km, the ceiling is better than I say.
- In the log-ratio screen I did not check the spread of T at the levels, and the bank does not hold the donors' ERA5 profiles, which this form needs. The T factor 1.4 is dropped in it, so T spread could fall.
- The rank swap treats the three parts as separate; they add up only roughly.

## 4. Next experiment, with a pass rule written first
None now. Reopen `depart-log-stability` (shifted form) only if you decide to go for the low-Ri guard, and then as a **new base from step 0**, because fine-tunes keep the old net's habit.
Free check first, no training: the bank with the donors' ERA5 T added, target only, through 2018. Pass: low Ri 6-12 km at least 55 % lower than the present target; sd of T at 1, 3, 5, 10 and 15 km within 3 % of the present target in each belt; column mean T within .05 K. Any miss closes it.
If it passes, one seed (101). Pass: low Ri 6-12 km at least 20 % lower with the range below 0, and no Rule S cell more than 1 % worse clear. I expect the guard to stay missed even then.
