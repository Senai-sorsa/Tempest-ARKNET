# Answer to task_087

answered 2026-12-26 19:59; check it before use

## 1. Answer
The lack is real in the target, but **the finished nets do not inherit it**: they give 1.06-1.59 times the observed share above 8 m/s at 2019-21 land balloons, and .87-1.23 times at airports. My answer 084 suggested a net fault; that inference was wrong.
Largest single cause in the target: the ground factor on wind departures (today .5, not .75). Setting it to 1 closes .52 (1991-94) and .84 (2019-21) of what is left, but makes the target too windy on average.
Recommendation: **do not repair the 10 m tail of the target, no blueprint, reword iss.59.** The lack the base net does have is at 200-500 m; arm I already fills it, slightly past the mark.

## 2. Evidence
All on land. "Ratio" = share of cases above the limit, divided by the same share in the observations. Ranges are 95 %, resampling places. Fit and judge years are named per table; nothing after 2021 was read.

### 2.1 Where and how high (ERA5 against balloons)
10 m:

| years | >6 | >8 | >10 | >12 | mean wind |
|---|---|---|---|---|---|
| 1991-94 | .59 | .39 | .25 [.19, .32] | .11 | .88 |
| 2009-18 | .69 | .46 | .31 [.24, .38] | .22 | 1.00 |
| 2019-21 | .75 | .49 | .30 [.22, .39] | .15 | 1.02 |

From 2009 on the mean is right and only the tail is missing.

By height, reported levels only, ratio above the balloons' own top-2 % limit:

| m | 50 | 100 | 150 | 200 | 300 | 500 | 1000 | 3000 |
|---|---|---|---|---|---|---|---|---|
| 2009-18 | .49 | .44 | .30 | .24 | .22 [.17, .29] | .50 | .73 | .87 |
| 2019-21 | .82 | .62 | .26 | .29 | .27 | .57 | .77 | .92 |

- The lack is worst at 150-300 m, half gone at 500 m, small from 1 km. Mean wind there: .81-.85 at 200-300 m, .89-.90 at 500 m, .95 at 1 km.
- **30 m cannot be answered:** the grid has no 30 m level; 50 m is the nearest.
- Reported levels could be reported because the wind was notable. At places that report at least 90 % of the time the lack stays: 300 m, 123 places, .19; 200 m, 28 places, .34. At 50-150 m only 4-6 such places exist, so those three columns are weak.

Splits of the 10 m ratio above 10 m/s, 2009-21:

| split | ratio |
|---|---|
| winter / summer | .37 / .22 |
| day / night | .30 / .34 |
| within 50 km of the coast / inland | .39 / .21 |
| latitude 0-30 / 30-45 / 45-60 / 60+ | .10 / .29 / .42 / .46 |
| terrain spread inside the grid cell 0-21 / 21-69 / 69-575 m | .40 / .40 / .17 |

No split is free of it; the tropics and rough terrain are worst. When a balloon shows more than 10 m/s (median 11.6), ERA5 has a median of 7.4.

**The balloon tail is not a balloon fault.** At 48 places with an airport within 15 km (6,660 pairs, up to 2018) the share above 10 m/s is .0197 at the balloon, .0204 at the airport and .0096 in ERA5. ERA5 against all airports up to 2018: .38 [.23, .52] above 10 m/s.

### 2.2 The nets
Balloon launches 2019-21 on land, 8,000 launches, 8 members, 10 m:

| | >8 | >10 | >12 | mean |
|---|---|---|---|---|
| ERA5 | .53 | .29 | .18 | |
| `mr33_siteT10_lw3` | 1.36 | 1.56 [1.24, 2.14] | 1.71 | 1.19 |
| `mr44_swap_v2` (no airport weight) | 1.14 | 1.27 | 1.28 | 1.12 |
| `mr44_swap_aw10` | 1.06 | 1.18 [.94, 1.62] | 1.23 | 1.08 |
| arm I, `mr33_ftI_noix_lr1_s100` | 1.59 | 1.93 | 2.25 | 1.23 |

Airports 2019-21, 10 m:

| | >8 | >10 | >12 | mean | calm share, net / observed |
|---|---|---|---|---|---|
| judge airports (117), `siteT10_lw3` | 1.11 | 1.07 [.80, 1.61] | .97 | 1.12 | .164 / .232 |
| judge airports, `swap_w10_v2` | 1.02 | .97 | .86 | 1.05 | |
| training airports (187), `siteT10_lw3` | 1.23 | 1.42 [1.14, 1.75] | 1.57 | | |
| training airports, `aw10` | 1.00 | 1.13 [.97, 1.34] | 1.22 | 1.02 | .221 / .225 |

So the airport rows do help, but by removing an **excess** of wind, not by filling a lack. `aw10` has no draw at the judge airports (its rows were cancelled under 0xb2), so its gain is shown only at airports it trained on.

**The remaining airport error is place, not amount.** Judge airports, sorted by observed share above 10 m/s: the net gives .014 at the calmest fifth (observed .000) and .111 at the windiest fifth (observed .135). Rank correlation of the site shares: .50 for `siteT10_lw3` at judge airports, .75 for `aw10` at its training airports. That is the site offset of 0xe0 and task_086, not iss.59.

Higher up, balloons 2019-21, reported levels, ratio above the top-2 % limit:

| m | 100 | 300 | 500 | 1000 | mean wind at 300 m |
|---|---|---|---|---|---|
| `siteT10_lw3` | 1.70 | **.70 [.56, .89]** | .83 | .99 | .88 |
| `aw10` | 1.77 | **.74 [.60, .94]** | .84 | 1.00 | .85 |
| arm I | | 1.20 | 1.20 | 1.28 | .96 |

**Why the nets have more than their target.** On the same 8,000 land training rows (up to 2018), share above 10 m/s:

| | ERA5 | target | `siteT10_lw3` | `aw10` |
|---|---|---|---|---|
| all | .0182 | .0212 | .0279 | .0279 |
| 30-60° | .0024 | .0037 | **.0147** | .0129 |
| 60°+ | .0992 | .1097 | .1188 | .1219 |
| coast | .0116 | .0147 | .0259 | .0263 |

The net gives four times its own target at 30-60°. Two errors of opposite sign cancel. The cause of the overshoot is **not proven**; the fifths above fit a net that mixes windy and calm places, and heavy-tailed noise is the other candidate.

### 2.3 Causes in the target, one switch at a time
Donor days 2009-18 from half of the places, judged on the other half; 10 m; peak = largest wind change per km between 10 m and 3 km, in m/s per km. "Closes" = share of the gap between today's target and the balloons, above 10 m/s. Read the rows against each other: this is a rebuild on balloon places, so "today" (.28 / .41) is not the exact target file.

| target | 1991-94 ratio >10 | closes | 2019-21 ratio >10 | closes | calm 2019-21 (obs .413) | mean 2019-21 | peak 2019-21 (obs 32.6) |
|---|---|---|---|---|---|---|---|
| ERA5 alone | .22 [.13, .34] | | .31 [.20, .43] | | .358 | 1.03 | 33.5 |
| today: factor .5, chance .7 | .28 [.17, .40] | 0 | .41 [.30, .56] | 0 | .323 | 1.09 | 37.0 |
| ground factor .75 | .41 | .19 | .56 | .26 | .296 | 1.15 | 39.6 |
| **ground factor 1** | .65 [.50, .87] | **.52** | .90 [.67, 1.29] | **.84** | .270 | 1.23 | 42.7 |
| departure on every row (chance 1) | .31 | .04 | .44 | .06 | .308 | 1.11 | 38.5 |
| donor by the day's wind, turned | .23 | -.07 | .32 | -.14 | .404 | .98 | 33.9 |
| factor 1 + donor by wind | .48 | .28 | .66 | .43 | .394 | 1.02 | 37.7 |
| all three | .61 | .47 | .82 [.61, 1.20] | .70 | .410 | 1.01 | 39.5 |

Ranking:
1. **ERA5 grid mean** is the source: alone it misses .78 (1991-94) and .69 (2019-21) of the observed share. Today's departures win back only .06 and .10 of the observed share.
2. **Ground factor .5** is what keeps the departures from filling it: .52 and .84 of the rest.
3. **Departure chance .7**: .04 and .06.
4. **Donors that ignore the day's wind** do not cause the lack. Choosing by wind makes the tail slightly thinner, but repairs calm share and mean in 2019-21.
5. **Too few balloon rows in the loss** cannot be switched in the target. Arm I, trained on balloon launches, moves further from the observations at 10 m (1.56 to 1.93), so more balloon rows are not a cure there.

### 2.4 The best single repair, and why not to build it
Best single switch: ground factor 1. Ceiling .65 / .90 of the observed share. In 2019-21 it costs calm share .323 to .270 (observed .413), mean wind 1.09 to 1.23, peak change 37.0 to 42.7 (observed 32.6). In 1991-94: calm .251 to .218 (observed .242), mean .93 to 1.02, peak 39.8 to 45.2 (observed 26.8).
All three together keep calm and mean right in 2019-21, but not in 1991-94 (calm .363 against .242, mean .85), and still raise the peak.

A net trained on either would start from 1.2-1.6 times the observed strong winds and be pushed further up, and largest wind change, iss.58, would get worse. **Verdict: close as a net repair.**

Proposed text for iss.59: "The training target lacks strong 10 m wind over land (.28-.42 of balloons), but the nets do not (1.18-1.56). Two errors cancel: do not repair the target alone. Open part: base nets lack strong wind at 200-500 m (.70-.84), filled by arm I (1.20)."

## 3. What could make it wrong
- Net ratios have wide ranges: at the judge airports .80-1.61 also allows a small lack.
- The target table uses 4 draws per launch and 205 and 309 places; peak is computed on filled levels too, so use only its differences between rows.
- The 2009-18 donors serve 1991-94 as well; the real bank does the same in kind, but its cells may differ from my 30° x month cells.
- The overshoot at 30-60° is measured on 8,000 rows with 8 members; I give no range for it.
- Not checked: seeds other than the ones named, gusts, sea, and the calm and mean cost inside a trained net.

## 4. Next experiment, with a pass rule written first
**None for the GPU.** One reading should be added to scores that run anyway: the share above 10 m/s at 10 m and above the top-2 % limit at 300 m, over land, reported levels, 2019-21.
Rule for any future change to the ground departures or donors: the net's 10 m ratio above 10 m/s must not move further from 1 than its paired base, with a range clear of 0, and the 300 m ratio must not fall. If a future change removes the net's own overshoot (ratio of net to target at 30-60° below 1.5), iss.59 becomes a net fault again and "factor 1 + donor by wind" is the first arm to try.
