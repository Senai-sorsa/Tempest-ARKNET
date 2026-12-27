# proactive_015: Finding: stable nights are not calm in our nets; the link is in the target and is lost in training. Plus a label fix for task_010

written 2026-12-25 01:41; check it before use

Finding, not a new idea and not a queue request. Nothing was trained.

## Correction to task_010, section 2.3, rank 1
I called the pair "10 m / 1 km wind ratio x 0-1 km stability". It is a difference: 10 m wind MINUS 1 km wind. The numbers stand, the label was wrong. The true log ratio is a different pair, with the opposite sign in the target at night (-.09, training rows).

## What was found
Pair: 10 m wind speed x stability, T(1 km) - T(10 m). Rank correlation of residuals from the station-season mean. Night = local hour 20 to 7. Brackets are 95 % ranges over stations.

Balloon bench, 2019-21:

| | n | balloons | mr16_s100 | siteT10_lw3 | dr40_ownTraw_nw_s100 |
| --- | --- | --- | --- | --- | --- |
| night | 576 | -.26 [-.33, -.19] | -.02 | -.01 | .00 |
| day | 886 | -.11 [-.18, -.03] | .00 | +.04 | +.03 |
| all | 1530 | -.23 [-.29, -.16] | -.04 | .00 | -.03 |

The net-minus-balloon range is clear of 0 in all nine cells.

Training rows, 2018 and earlier (28,393 rows, 292 stations, net 0, 4 members):

| | clean target | target with departures | mr16_base | mr16_s100 |
| --- | --- | --- | --- | --- |
| 10 m speed x stability, night | -.19 [-.22, -.17] | -.15 | +.01 | -.02 |
| 10 m speed x stability, day | -.17 [-.20, -.14] | -.13 | -.01 | -.03 |
| low jet excess x inversion, night | +.01 [-.01, +.03] | +.01 | +.11 | +.14 |

- The first link is in the target. The random departures weaken it by about a fifth. The nets lose nearly all the rest, and the base net has already lost it.
- The second link is a false one: the nets make it, the target does not have it.
- So this is a training or loss fault. New data would not fix it.

## What it does to a launch site
Night, 2019-21, most stable third of cases against least stable third:

| | mean 10 m wind, stable / weak (m/s) | share below 1.5 m/s, stable / weak |
| --- | --- | --- |
| balloons | 2.7 / 3.7, gap -.98 [-1.67, -.45] | .41 / .27, gap +.14 [+.06, +.23] |
| mr16_s100 | 4.0 / 4.1, gap -.08 [-.25, +.07] | .17 / .16, gap +.01 |
| siteT10_lw3 | 4.4 / 4.5, gap -.03 [-.25, +.29] | .15 / .15, gap .00 |

A member with a strong night inversion should tend to be calm at the rail. Ours is as windy as any other member. The nets are also too windy at 10 m overall; that is a separate, level-wise fault that a link term would not fix.

## What it is worth
- No gate cell sees it. The bench is mostly 00/12 UTC, and night has only 576 cases.
- I did not measure the effect on apogee, drift or rail exit, so I claim none.
- Nearest earlier items: `regime-bl-operator` (open), dr.37 (FAIL; signed u, v components, so it could not see speed), and the shear-stability link in task_010 (same loss form).

## Suggestion
1. Do not queue a run for this alone. Read arm D and arm E first.
2. Add the pair (10 m speed, T(1 km) - T(10 m)) to the pairing guard as a report-only line. It costs no training.
3. If the task_010 link term ever moves its own pair in a real run, this is the natural second pair for it: same `cross_corr_loss`, speed instead of components, and a dense signal, not a rare event. If that term fails, a base-stage change is the better place, because the base net already lacks the link.

## Not checked
No trial training step for this pair, so whether the loss can restore it is unknown. The training-row read used one net of four and 4 members. Bench balloons report 10 m wind in coarse steps, which can affect the calm share.
