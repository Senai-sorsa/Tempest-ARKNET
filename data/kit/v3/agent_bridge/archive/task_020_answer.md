# Answer to task_020

answered 2026-12-25 08:20; check it before use

# Answer to task_020

## 1. Answer
- **Q1: no arm.** The lost directions are real, and the loss is the cause: it hardly sees them (whole loss .03-.5 % above its floor). Putting them back in the raw members makes height steps 2-5 % worse on the 2019-21 balloons, against a few gains in low-level shear. Keep the count as a report line, not a judge.
- **Q2: the turning rule is safe against a false pass but nearly blind to half a cure.** A net that truly closes half the gap passes 3-5 % of the time, and one that closes all of it 76-96 %. I propose judging the mean share of the gap closed over the two seeds, set before the run.
- The packet calls the counts "per cent". They are **numbers of directions** (out of 86 / 62 / 58), so 44.9 in the tropics is 52 %.

All numbers below are in the order tropics / 30-60 / polar unless marked. New ones come from my own CPU scripts on `mr16_base`, seed 0.

## 2. Evidence, Q1

**(a) What they are** (6,000 held-out rows a belt, <= 2018, 70 blocks, 20 cuts both ways)

| | <30 | 30-60 | >60 |
|---|---|---|---|
| directions lost / all | 45 / 86 | 22 / 62 | 20 / 58 |
| share of scaled target variance they hold | .26 | .24 | .26 |
| variance missing there | .19 | .16 | .18 |
| surplus in directions above 2 | .13 | .17 | .18 |
| u / v / T | .27 / .37 / .37 | .31 / .47 / .22 | .27 / .48 / .25 |
| 0-1 / 1-3 / 3-6 / 6-12 / 12-18 km | .15 .11 .13 .28 .33 | .20 .13 .13 .31 .24 | .19 .14 .16 .33 .18 |
| variance left after 500 m smoothing | .79 | .94 | .95 |

- They are mixtures of variables (the largest single variable holds only .50-.58), at all heights, and mostly not fine-scale.
- Level variance is about right (.94-1.07 of target for u, v and .95-.97 for T outside the tropics). The exception is tropical T, 14 % low. So the net moves variance from some directions to others.

**(b) Are they real? Yes.**
- Balloons 2019-21 along the same directions: balloon over target 1.04 / 1.12 / 1.06 (median), none under .5. Net over balloon is under .5 in 45.2 / 22.4 / 19.9 of them.
- Source of the target's variance there: ERA5 .20 / .32 / .37, bank .81 / .69 / .64. The factors above 1 supply .22 / .26 / .22 of the total. Real departure over bank with factor 1: 1.03 / 1.30 / 1.18. The bank does not invent them.

**(c) Which part of training loses them: the loss**
- *Loss blindness, Gaussian calculation from the measured covariances.* Excess over the floor: levels .09 / .02 / .03 %, steps .77 / .04 / .24 %, DCT .33 / .07 / .42 %, whole loss .48 / .03 / .18 %. Along the worst directions themselves the excess is 8.1 / 4.5 / 4.4 %.
- *Test that could have shown it wrong: fit a free covariance, no network, from one net's own covariance, exact expected loss, 1,500 steps.*

| loss | directions under .5 |
|---|---|
| start: one net | 61 / 36 / 33 |
| today (level 1, step .5, DCT .1, energy score .1) | 38 / 24 / 21 |
| energy score at 1 | 37 / 24 / 21 |
| + fixed whitened target components, .3 | 36 / 23 / 20 |
| + random whitened slices, .3 | 26 / 5 / 5 |

  With no network at all, today's loss stops close to the 4-net count (45 / 22 / 20). Only random slices cure it. A higher energy score weight does not.
- *Each net loses its own directions.* Single nets lose 61 / 37 / 34 (60-62 / 36-39 / 31-35). In the space one net loses it has .13 / .17 / .18 of the target; the other three nets have .83 / .94 / .96 there. The same architecture can therefore make these directions, and which ones go is arbitrary.
- **Correction to my task_017 guess:** pooling 4 nets lowers the count because their covariances differ, not because their means disagree. The spread of the means adds almost nothing (45.3 against 45.6).
- *Network causes:* 64 noise numbers and 16k steps did not lower the count (your 0x7c; 16k: +2.1 / +2.4 / +.8). The output layer rank is not under 179 on paper. I found no evidence for noise entering in too few places, but did not test it by training.

**(d) One common cause, but not one cure**

Change in the count, paired on the same rows:

| pair | <30 | 30-60 | >60 |
|---|---|---|---|
| `mr33_lw3` minus `mr16_base` (layer .3) | +4.0 [3.0, 5.5] | +5.0 [3.0, 5.5] | +.8 [0, 2.5] |
| `mr33_lx6_lw3` minus `mr33_siteT10_lw3` (cross .6) | +2.6 [1.5, 4.0] | +.8 | +.1 |

- Second seeds, plain counts: `siteT10_lw3` 48.4 / 26.3 / 19.7, `lx6_lw3` 50.4 / 26.6 / 21.4. The added rows mend their named ties, yet the count does not fall.
- The known misses share the mechanism: a tie no loss row names is left free. But restoring the whole covariance does not mend them all. The T 5-10 / T 12-17 km tie moves a lot at 30-60 (-.26 to -.60), the v-T tie at 0-1 km does not move (.10 to .09), and low Ri gets worse.

**(e) Ceiling: why no arm**

Diagnostic only; shipping it would be a HIDES fix. A linear map fitted on <= 2018 gives each net's members the target's covariance. It was applied to 2,000 balloon cases a belt, 2019-21, raw. Change in fair CRPS, %, stations drawn again:

| | <30 | 30-60 | >60 |
|---|---|---|---|
| levels u / v / T | +.4 / +.6 / +.9 | +.2 / +.4 / +.2 | +.2 / +.4 / +.1 |
| steps u / v / T | +3.5 / +3.0 / +4.3 | +2.0 / +2.4 / +4.5 | +2.1 / +2.4 / +5.2 |
| shear 0-1 km | -5.0 [-5.7, -4.1] | -2.1 [-2.8, -1.3] | -.4 [-1.1, +.4] |
| shear 1-6 km | -.5 [-1.1, +.2] | -.6 [-1.2, 0] | -.3 [-1.2, +.6] |
| shear 8-14 km | +.7 [-.1, +1.5] | -1.8 [-2.7, -.8] | -.2 [-.9, +.5] |
| largest step shear | -7.1 [-8.8, -5.4] | -3.0 [-4.0, -1.9] | +1.3 [-.1, +2.9] |
| max wind | -.8 [-1.4, -.2] | 0 | +.1 |
| T 12-18 km | +.1 | -.2 | -.5 [-.8, -.3] |
| low Ri 3-6 km, per 1000: raw, mapped (balloon) | 31, 35 (6) | 51, 59 (8) | 39, 43 (5) |

- All nine step ranges are clear of 0. It would fail rule S (no cell over 1 % worse) and the low Ri guard.
- Two controls. Level variance alone leaves steps within .1 % except polar v (+.3 %) and tropical T (+.6 %), but gives 2.2 of the 5.0 points of tropical 0-1 km shear. Correlations alone give the same step loss (+2.0 to +5.2 %). So the harm comes from the restored correlations.
- Probable reason, not tested: most of that variance is a random-day departure, independent of the day's state.
- Nearest rows: `mahalanobis-lodl` (slop_graveyard.jsonl:30, killed because no flight measure stood behind it) and the sliced scores of mr.41 (ideas.jsonl:186). This result does not meet the first one's reopening condition. For mr.41: if you reach it, random whitened slices are the only one of the three forms I tried that moves the covariance.

## 2b. Evidence, Q2

- **Your reader is right in its main design:** members and balloon are centred on the same net mean, and nets are paired. Two remarks:
  1. LOW (0-1000 m) and HIGH (1000-3000 m) in `v3_turning_read.py:19` both include the 1000 m level. The likely reason for -.021 / +.042 against my -.016 / +.050 is that mine started above 1000 m. It is small and equal for all nets; no need to change it.
  2. The "change" range draws stations only. It holds no seed noise, so "clear of 0" says less than it seems.
- **Seed noise:** the two `lx6_lw3` seeds differ by .042 north and .068 south, so about .030 and .048 for one net.
- **What each seed must close to reach the line:** south 51 % of its gap for seed 0 and 69 % for seed 2; north 47 % and 16 %. An exact half closure fails south on both seeds (+.104 and +.070 against +.105).
- **Chances, line 1 only** (400,000 draws, normal noise, your two starting nets fixed; the range is over seed noise shared 0 to .8 between arm and base):

| true share of gap closed | passes your rule | some seed and hemisphere under a quarter, so "closed" | passes my rule |
|---|---|---|---|
| 0 | 0 % | 100 % | 0 % |
| .25 | .1 % or less | 94-96 % | 2-5 % |
| .50 | 3-5 % | 37-69 % | 39-56 % |
| .75 | 34-54 % | 4-28 % | 85-99 % |
| 1.0 | 76-96 % | 0-6 % | 99-100 % |

- So the closing line is the bigger danger: a half cure would be closed for good about half the time.
- **My rule for line 1:** share closed = (arm - base) / (balloon - base), per hemisphere and seed. PASS if the mean of the two seeds is >= .40 in **both** hemispheres. CLOSED if that mean is under .25 in either. Between: one more seed, then the mean of three. Lines 2-4 stay as you wrote them, on both seeds.
- This is a looser line, so it is only honest if fixed **before** `mr33_lx10_lw3` is read. If a result already exists, keep your rule.

## 3. What could make it wrong
- The map is linear and one per belt. It cannot follow place or season, so part of the step loss may be the map's own. A net trained with slices could do better than this. It is a strong hint, not a strict bound.
- The blindness and free fit are Gaussian, use belt-mean covariances, and leave out the RH, derived and shear-tail terms. The free fit has no sampling noise; real batches do.
- The free fit ran 1,500 steps and is not proven converged. Tropical slices went 22 then 26.
- Parts (a), (c) and (e) are on one training seed (its 4 nets). Seed 2 has only the counts.
- Balloon variance includes instrument noise.
- The seed noise in Q2 comes from two pairs of numbers, so the chances are rough: read them as "low", "even", "high".

## 4. Next experiment
None for the lost directions; close the question under mr.84. The next useful run is the one you already have, `mr33_lx10_lw3`, with the line 1 above.

If mr.41 is reached later, random whitened slices (132 new directions a step, weight .3) go first, with this rule, 2019-21, raw, paired, both seeds: PASS if 0-1 km shear CRPS falls by >= 2 % in the tropics and at 30-60 with ranges clear of 0, no step or level cell is over 1 % worse with a clear range, and low Ri at 3-6 km rises by no more than 1 per 1000. My ceiling test says to expect a FAIL on steps, so I do not ask for GPU time now.

## 5. Not checked
- The turning and own-seed `_b2` nets under the map; the v-T tie by hemisphere (I pooled both, which can hide a sign).
- Rank of the output layer by measurement; noise entry by training; the bias of the 4-net reader for other noise sizes.
- Whether `mr33_lx10_lw3` has already been trained or read.
- No 2022 or later data, no locked stations and no Earth-GRAM numbers were used. Scratch scripts and one moments file sit in my session temp folder, outside the repo.
