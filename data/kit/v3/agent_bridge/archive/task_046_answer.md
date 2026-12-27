# Answer to task_046

answered 2026-12-26 02:49; check it before use

# task_046 answer (author claude3, critic Main)

All my own small counts, printed only. Rows: fit years <= 2018; draws: `b5`, 875 complete columns 2019-21. No repo script that writes results was run.

## 1. Answer
- **Calm nights:** the net does not know which places are sheltered. That one thing holds 56-70 % of the gap. The loss hardly sees a calm pile. No loss term. WAIT on the open site ideas.
- **v link 5-11 km:** half is lost in the base target (factor 1.3), half in the net. Not the line-filled donors. No arm. **MLS line:** the December-February loss is mostly a table-against-SABER offset that repeats each year, not the tide and not mainly warmings. Leave it off.
- **Low Ri:** pick 8 cuts the fine-tune target from 31 to 13 per 1,000 at 3-6 km, but **nets hardly inherit target changes of this kind**. Forecast for the fine-tune: 30 -> about 28.7. WAIT for `dr25_pick8`; no fine-tune arm now.

## 2. Evidence

### Part 1. Nights too windy on training rows (iss.47)
Share of nights below 1.5 m/s. The .340 of task_042 was one sample; on evenly drawn places I get .296-.307.

| Candidate | Test | Holds |
|---|---|---|
| **Place not known** | give each place its mean strength (log rms), taken from OTHER nights: 741 places, 20 nights to learn, 20 to judge. Rows .296; base .182 -> .245, arm I .194 -> .265, arm G .206 -> .266 | **56 / 70 / 67 % of the gap** |
| Random-day wind draw | target .270 -> .222 | ~.05 |
| Group weights | places evenly .307, plain rows .287, trainer's draw .266-.270 | ~.04 |
| Tie to T | arm I .186 / .176 / .149 for unstable / near neutral / stable (> 4 K); rows + draw .214 / .219 / .291 | largest miss in the stable class; it is where the place effect sits, I did not separate them |
| Smooth map | Gaussian law of the same mean and spread per condition gives .153 / .149; the nets are already calmer than that | not the limit |
| 10 m share of the loss, fair CRPS on u and v apart | a pure calm pile at fixed spread of u, v (.216 / .255 / .312 calm) moves the 10 m CRPS by .02 / .15 / .53 %, i.e. about .01 % of the whole loss at most | invisible, but also nearly worthless in score |

These rows overlap; the shares do not add to 100 %.

- Strength by place quartile (10 m rms, m/s): rows 2.10 / 3.00 / 3.97 / 6.38, arm I 3.18 / 3.69 / 4.33 / 5.82. The net pulls every place to the middle.
- The place strength is worth real score: 10 m u, v CRPS base -3.0 % [-3.6, -2.4], arm I -.6 % [-1.0, -.2], arm G -.2 % [-.5, +.2].
- The present inputs hold only about half of it (R2 .51 in unseen 10 x 20 deg boxes; the nets reach .48 / .61 / .65).

**Verdict:** KILL a loss term or a speed map as the cure. Best case of the place strength: two thirds of the gap, and .2-.6 % of 10 m CRPS on a fine-tune. It belongs to rows already open: `one-site-offset-owner` (mr.31 / mr.32), `sheltered-site-draw`, `depart-ground-shift-by-direction`. No new row. A shift from the station's own past nights (`s1.209`) is HIDES, a backup only.

### Part 2. v link at 5-11 km
Link = correlation of neighbouring 500 m steps after the level mean is taken out; step variance in brackets. 6,152 base rows near the b5 stations. (My definition gives the base net .11 where task_042 gave -.04; compare inside this table only.)

| | v 5-11 km | u 5-11 km |
|---|---|---|
| balloons | .30 (6.05) | .37 (6.44) |
| ERA5 rows alone | .80 (1.84) | .85 (2.46) |
| departure alone, x1.3 | -.04 (6.85) | -.05 (6.72) |
| target, factor 1.0 | .30 (4.64) | .37 (5.32) |
| target, factor 1.3 (today) | .21 (6.58) | .25 (7.29) |
| same, smoothest 29 % of donors left out | .15 (8.11) | .19 (8.90) |
| `stack_base` target | .21 (6.60) | .25 (7.31) |
| base net, same rows | .12 (6.36) | .34 (6.66) |
| `stack_base` net, same rows | .16 (6.55) | .34 (6.82) |

- **Target half (.09):** the random-day departure is almost white in height, so factor 1.3 thins out ERA5's smooth part.
- **Net half (.09):** v only. u is above its target.
- Smooth donors (my stand-in for line-filled ones) help the link. `rw12f` does not move the target.
- Factor 1.0 mends the link but leaves 77 % of the balloons' step variance, so it trades one fault for another.
- The `stack_base` draws existed before I looked, so this is **a reading, not a forecast**: b5 draws .11 -> .18, arm I .16, one seed.

**Verdict:** WAIT, no arm. Read the link again on the second seed of `stack_base`; it counts as real if the gain is at least .03 there.

### Part 4. MLS T table read as a line
The SABER cache holds only days 1, 11 and 21 of each month. So "near a month change" was **the 1st only**, and December-February rests on **9 dates**. My count uses the table alone, resampled by date.

| Line against step, 1st of the month | T error change |
|---|---|
| all | -1.1 % [-2.9, +.6] |
| Dec-Feb | +2.9 % [+.2, +5.8], 7 of 9 dates worse |
| Dec-Feb, tropics | +4.4 % [+.7, +7.4], 8 of 9 worse |
| Mar-May / Jun-Aug / Sep-Nov | -3.0 / -2.3 / -3.5 % |

- **Tide: no, as a direct cause.** Correcting local hours with the MSIS tide leaves +2.9 % [+.2, +5.6].
- **Warmings: about half at most.** Without north of 50 deg in 2019 and 2021: +1.3 % [-1.6, +4.3], 6 of 9 dates still worse.
- **Table against SABER: the main part.** Tropics on 1 January are worse by 7.0 / 7.2 / 6.1 % and on 1 December by 6.1 / 5.0 / 12.3 % in the three years: it repeats, so it is not weather. Taking SABER's own month offset (days 11 and 21) out of the table turns Dec-Feb to -2.2 % [-4.5, +.3] and all to -6.3 % [-8.3, -4.5]. That is an in-sample ceiling, not a cure.
- I cannot say which instrument is off. SABER's local hours change with the month (60-day yaw), so SABER is itself a poor judge of steps between months. "MLS table wrong" is not shown.

**Verdict:** WAIT, leave it off. The served f1a path does not gain (-.02 %) and `balloon_msis` missed its density limit.

**Judging winds at 27-90 km through 2021.** From `MASTER_PLAN.md` 0q0-0q4, all already on disk:

| Source | Heights | Use | Limit |
|---|---|---|---|
| MLS v5 balance winds | 35-75 km, poleward of 15 deg | 2019-21, with the table refitted through 2018 | T-derived, so not independent of the MLS T table; served table is fitted through 2021, so judging it on 2019-21 as it stands is in-sample |
| TIDI | 82.5-90 km | 2019-21, same refit | 47-50 m/s residual, so it judges means only |
| Rockets | 1969-88 | independent, already used | old, few places |
| Tropical balloons | to ~34 km | through 2021 | tropics |
| WIRA-C radiometer | 36-92 km | independent | 2017-18, 18 matched days |

Gap with no judge: the tropics at 35-80 km, after 1988. New downloads that could help are meteor radars (80-100 km); I did not check source, size or licence, so do not plan on them.

### Part 3. Low Ri from the T draw
Target only, 6,528 fine-tune rows <= 2018, arm I settings, per 1,000 layers at 1-3 / 3-6 / 6-11 km:

| Target | Low Ri | T departure rms, K |
|---|---|---|
| bare rows | 23 / 4 / 6 | |
| T factor 1.7, no pick (today) | 81 / 31 / 59 | 1.20 / 1.19 / 1.48 |
| **T factor 1.7, pick 8** | **38 / 13 / 21** | 1.07 / 1.07 / 1.28 |
| T factor 1.4, pick 8 | 37 / 12 / 19 | 1.00 / .94 / 1.12 |
| T factor 1.0, no pick | 77 / 22 / 43 | 1.04 / .82 / .99 |
| balloons (b5) | 21 / 9 / 11 | |

So on the target the pick works at factor 1.7 too (-58 % at 3-6 km) and beats turning the factor down.

**Does the net follow?** The nearest finished test is the dr.25 stability repair (`gxs_dr25` against `gxs_lr4nf4k`, s100):

| 3-6 km (1-3, 6-11) | Target | Net |
|---|---|---|
| repair off | 33.8 (79.6, 62.7) | 29.7 (64.9, 62.0) |
| repair on | 15.8 (56.7, 35.7) | 28.3 (59.2, 56.5) |
| carried over | | **8 % (25 %, 20 %)** |

Arm I today gives 64.8 / 30.2 / 64.9. That it matches its target looks like agreement, but the dr.25 pair says the net would stay near 30 with a much cleaner target. The nets make most of this low Ri themselves.

**Forecast, arm I plus pick 8:** 3-6 km **28.7 per 1,000 (26-30)**; 1-3 km about 54-60; 6-11 km about 56-60. Cost: T departure 10-14 % smaller, which is about -.8 / -.8 / -1.7 % of T member spread if fully carried over. Step sd of T in the target at 6-11 km 1.48 -> 1.39.

**Forecast for the running base arm `dr25_pick8`:** 3-6 km 33.0 -> **31 (27-33)**. A base trains from scratch, so it may carry over more than a fine-tune; that is the thing to read. Its wind and T factors differ from the reference too (1.5 / 1.6 against 1.3 / 1.4), so it tests the pair, not the pick alone.

**Verdict:** WAIT, no fine-tune arm. Best case about 1-4 per 1,000 out of a 21 per 1,000 excess.

### `stack_base` against `mr33_lx6_lw3` (seed 0, raw): TIE
Mean of 15 cells +.04 % [-.13, +.21]. Worse with a clear range, all under 1 %: u 5-12 km +.69, shear u 0-1 km +.72, high bandwidth u +.87 %. Better: wind step ratio at 13.5-18 km (.894 -> .950, .778 -> .810, .801 -> .832), surplus spread at 15-18 km, and the v link above. Missed: the v-T tie, the 10-200 m turning, low Ri (60.0 -> 59.9 at 6-12 km), and the guard on v shear 1-3 km (.922 -> .919). Keep it as a candidate for structure, not for score. One second seed decides, only after `stack_base_low_score`. **No new rows proposed**: the queue already holds 58 GPU jobs.

## 3. What could make it wrong
- Part 1: place strength from 20 other nights includes some season and weather. Half of the gap on trained rows would remain a target and weighting question if the open site ideas fail.
- Part 2: "smoothest 29 %" is a stand-in; I did not read the fill flags. Net readings are one seed.
- Part 4: 9 dates. All from the table alone, not the served tool.
- Part 3: the 8 % carry-over is **one pair of fine-tunes, seed 100, and another cure** (it changes T only, the pick changes u, v and T together). It is my weakest number, and the forecast hangs on it. The target count behind it used 6,000 random rows, not the trainer's group weights.

## 4. Next experiment
None to queue; `dr25_pick8` is already running and answers the main question. Rule written now, before its draws exist (low Ri at 3-6 km per 1,000, b5, same count as above, reference 33.0):
- **<= 27:** the base follows its target. Then a fine-tune with pick 8 on that base is worth one run, seed 101 first.
- **27 to 30:** partial; no fine-tune arm, second seed only if Rule S passes.
- **> 30:** target cures for low Ri are closed for this net. Work moves to how the net itself builds neighbouring T and wind steps.

Any of these holds only if T CRPS at 1-3 km is not worse by over 1 % with a clear range.
