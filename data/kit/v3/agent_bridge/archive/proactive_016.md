# proactive_016: Addendum to task_011: the reference mr16_s100 memorises training days too, in wind

written 2026-12-25 02:09; check it before use

# Addendum to task_011 (no new blueprint; it changes one prediction in `ft-no-date-key`)

## 1. Answer
The reference recipe `mr16_s100` also memorises training days, below 12 km and in wind. At 30-60 deg most of its gain over its own base net above 1 km does not carry over to new years.
So my line "wind loses about .3 to .5 % without the daily indices" is not safe: the wind could also gain. No change to the arm or to the s1.145 rule.

## 2. Evidence
Fair CRPS of `mr16_s100` against `mr16_base`, all 4 nets x 4 members, same draws, 2,000 rows per cell, 95 % station ranges, negative = fine-tune better.

| cell | training rows | new years 2019-21 |
| --- | --- | --- |
| u 1-5 km, 30-60 deg | -3.8 [-4.8, -2.9] | -0.4 [-1.4, +0.8] |
| u 5-12 km, 30-60 deg | -4.5 [-5.5, -3.3] | -0.6 [-1.9, +0.4] |
| v 5-12 km, 30-60 deg | -1.6 [-2.6, -0.9] | +0.4 [-0.5, +1.2] |
| u 1-5 km, Arctic winter | -3.4 [-4.6, -2.2] | +1.7 [+0.2, +3.0] |
| u 5-12 km, Arctic winter | -3.7 [-5.1, -2.5] | +1.5 [-0.2, +3.1] |
| v 5-12 km, Arctic winter | -4.0 [-5.2, -2.8] | -0.2 [-1.4, +1.1] |
| T 1-5 km, Arctic winter | -4.7 [-6.2, -3.2] | +0.8 [-0.9, +2.6] |
| u 0-1 km, 30-60 deg | -2.9 [-3.9, -1.7] | -2.4 [-3.7, -1.2] |
| u 0-1 km, tropics | -7.3 [-9.0, -5.8] | -6.5 [-7.9, -5.0] |
| T 0-1 km, tropics | -7.9 [-9.8, -5.9] | -7.7 [-10.7, -5.0] |

- Near the ground and in the tropics the gain is real and carries over. That is learning the place, not the day.
- Held-out blocks inside 1991-2018 (net 0 only, 8 members) already show most of the loss: u 5-12 km at 30-60 deg -3.2 on training rows, -0.7 on blocks, +1.3 on new years.
- Indices of another row given to net 0: u 5-12 km at 30-60 deg goes from -3.2 to +1.6 on training rows, and from +1.3 to +4.3 on new years.

## 3. What could make it wrong
- The swap also hurts new years, so the net uses the indices for something there. Part may be real signal (GX-I17c, 0h4 and 0hf, confirmed u .3 to .4 %), part the harm of an unseen combination. This read cannot split them.
- GX-I17c compared two fine-tunes at the older settings, before lr 4e-4. It does not say what the indices are worth in today's recipe.
- The base net was fitted to ERA5-type targets, so part of the training-row gain is balloon detail. That part should carry over to new years, and here it does not above 1 km.
- One training seed, 2019-21 only. Many cells were read; single cells near 0 mean little, the pattern across them is the finding.

## 4. Next experiment
Same arm as in task_011. One added reading, no veto and no new pass rule: training rows minus new years for u and v at 1-12 km, 30-60 deg, against the arm's own start net. Forecast: the u 5-12 km gap, about 3.9 points here, falls below 2.
If wind improves, the same key is worth one run on the `mr16_s100` recipe itself, with its own rule written first.

Wording fix for task_011: "only the fine-tune has" the indices means against the start net. `mr16_s100` has them too; its T aloft is spliced to its base, which is why it shows no such loss there.
