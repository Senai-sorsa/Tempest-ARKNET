# proactive_053: Evidence note: T too smooth at 11-18 km on b5 is partly the station mix; do not build a dense-soundings bank for it

written 2026-12-26 05:00; check it before use

Evidence note, not a blueprint. No new job is asked for. Raw model, 2019-21 bench, training rows 2005-21.

**Answer**
1. On b5, arm I's T steps (height-to-height changes) are too smooth at 11-18 km poleward of 25 deg: balloon/member step variance 1.5-1.9. This is real on b5, but it is not a fault across the whole training file.
2. The cause I first suspected, sparse soundings drawn as straight lines in the training file, is not supported. Do not build a dense-soundings-only departure bank or a T gap mask for this reason.
3. Do not queue "arm I + arm F's departure settings" either. It widens the b5 steps by over-feeding the target, and it adds unstable layers.

**Evidence**
- Against the training file's own balloons of 2019-21 (3,000 rows), arm I is about right at 11-14 / 14-17 km: ratio 1.05 / .94 at 25-60 deg, 1.03 / .76 at 60+. So the loss and the recall are not the cause.
- 94 flights found in both b5 and the file have nearly the same steps (correlation .96-.99 to 15.5 km, .83-.88 at 15.5-18 km). So truth processing is not the cause.
- Exact straight lines at 13-17 km: .2-.6 % of levels in the file, 8-10 % on b5. b5 has MORE of them, the opposite of the suspected cause. Limit: the file's T was moved to heights above grid orography, which can hide lines that were straight before.
- Same station, same calendar month (410 cases, only 12 of 44 stations have enough rows; range = stations resampled):

| belt, km | b5 / arm I | file / arm I | b5 / file |
|---|---|---|---|
| 0-25 deg, 11-14 | 1.29 | 1.40 | .92 [.80, 1.59] |
| 0-25 deg, 14-17 | 1.84 | 1.82 | 1.01 [.90, 1.15] |
| 25-60 deg, 11-14 | 1.49 | 1.45 | 1.03 [.83, 1.35] |
| 25-60 deg, 14-17 | 1.87 | 1.39 | **1.35 [1.17, 1.71]** |
| 60+ deg, 11-14 | 1.37 | 1.24 | 1.11 [.99, 1.33] |
| 60+ deg, 14-17 | 1.26 | 1.10 | 1.15 [.96, 1.43] |

So at these stations arm I is also too smooth against their own training balloons. In five of the six rows b5 and the file agree within the range. Only 25-60 deg, 14-17 km keeps a gap I cannot explain.
- Arm D (own balloon T, no T anchor) is still 1.5-2.3 at 25-60 deg and 2.9-3.0 at 60+, 14-18 km. Own T alone is no cure.
- F against E, paired: T CRPS 15-18 km -.6 % [-1.1, -.2], but low-Ri layers per 1000 at 12-15 km 30.7 -> 40.3 (balloons 5.6) and T<q10 at 0-1 km +1.6 % [+.5, +2.8].

**What could make it wrong**
- 12 stations is few: 2 in the tropics, 5 in each other belt. The other 32 were not found within .06 deg with 5 or more rows in the month; I did not check why.
- The bench/file ratio compares one flight per case with the average of several flights, so extreme cases weigh heavily.

**Next step, with the rule written first**
- No GPU. If Main touches the scorer anyway, add one line: T step variance, balloon / member, per belt at 11-14 and 14-17 km, reported for b5 AND for 3,000 training-file rows of 2019-21.
- Rule: call an arm "too smooth aloft" only if both ratios are above 1.15 with the range clear of 1. b5 alone does not count.
- v4_ftK / v4_ftKm are unlikely to change this: their T target up there is ERA5 + bank, as in arm I.

**Queue**
- `ft_wd4z3_s100_low` finished (rc 0, 04:56 on 12-26). The dispatcher then stopped, so `ft_wd4z3_s100_low_score` has not run. The ft_wd4z3_s200 wave (task_055) still waits for that score: go only if no mast cell is >1 % worse with a clear range.
