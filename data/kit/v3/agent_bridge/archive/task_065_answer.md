# Answer to task_065

answered 2026-12-26 09:14; check it before use

# task_065: leak-safe pad record (`mr31_hist_s100`)

## 1. Answer
**Not worth four inputs: stop here, no code, no job rows (your point 4).** On the official b5 subset (559 cases, 28 stations) a stand-in for the record moves pad wind from 1.134 to 1.039 [1.014, 1.069] of the climatology. The range stays above 1, so the goal-2 table still says **loss**, not tie.
Your leak objection is right, and leaving out the row's own year and its two neighbours cures it.

## 2. Evidence
All on CPU, inline code, nothing saved. Records come from `data/train/rebuild_balloon_ft_uvrhT1kdb.npz`; net = arm I (`mr33_ftI_noix_lr1_s100`). Pad wind = speed of (5/6 of 10 m + 1/6 of 50 m).

**Point 1: how much weaker is the record?**

A. Record against the station's mean pad speed in the row's year (log; 12+ rows a year, 30+ record rows):

| record | correlation | rms difference |
|---|---|---|
| training, nothing left out | .874 | .253 |
| training, own year out | .863 | .263 |
| training, own year and 1 each side out | .848 | .274 |
| training, own year and 2 each side out | .834 | .285 |
| real use, through 2018: 2019 / 2020 / 2021 | .856 / .830 / .833 | .268 / .295 / .292 |

Leaving out 1 or 2 years each side is about what a 2019-21 row gets.

B. Correlation with the site offset (observed minus net, log), at most 12 rows per station in both periods, 10+ rows required:

| record | stations | correlation | rank correlation | rms error |
|---|---|---|---|---|
| training, nothing out | 809 | .742 | .692 | .231 |
| own year out | 796 | .716 | .675 | .235 |
| own year and 1 each side out | 771 | .689 | .652 | .240 |
| own year and 2 each side out | 760 | .670 | .633 | .246 |
| 2019-21, through 2018 | 779 | .525 | .512 | .352 |

So by site offset the match is **not** complete: 2019-21 is still weaker than any training version. Untested possible reasons: the net was trained on the training rows, and stations change after 2018.

C. Pad wind CRPS change from one factor per site, exp(b x (record - net)), b fitted on rows through 2018:

| record in training | b | training rows | 2019-21 rows |
|---|---|---|---|
| nothing out | 1.0 | -6.1 % | -5.0 % [-6.2, -3.7] |
| own year out | .9 | -5.4 % | -5.1 % |
| 1 each side out | .8 | -4.7 % | -5.1 % [-6.1, -4.0] |
| 2 each side out | .8 | -4.2 % | -5.1 % |

The leak flatters training by about 1 point and makes the net trust the record too much. It costs only about .1 point on 2019-21 rows. Control: records shuffled between stations give +23 % (worse), own records -5.2 % on the same rows (b .8), so the gain is site information.

**Point 2: locks.** The file ends in 2021, `locked_mask` hits 0 of its 854 stations, and the test records above stop at 2018. The file does hold 77,889 rows after 2018, so an arm would need `--max-year 2018` and its own year cut inside the record builder.

**Point 3: hide rate.** If it is ever built: hide the record in about half of the training rows. This is judgement, **not measured**. Few rows lack a record naturally (2.7 % with 1 year out each side), too few to hold the no-record case; half gives both cases equal weight. The 1 % line with flags 0 can only be checked by training.

**Point 4: is it worth it?** Official subset: 30+ members in `b5_clim_le2018`, both winds and T complete, as `scripts/global/v3_goal2_table.py:124` selects:

| pad wind, ratio to climatology | all | night | day | night share under 1 m/s |
|---|---|---|---|---|
| arm I | 1.134 [1.061, 1.242] | - | - | .075 |
| one factor, b .8 | 1.044 [1.018, 1.075] | 1.071 | 1.027 | .104 |
| day/night factor, b .8 | 1.039 [1.014, 1.069] | 1.042 | 1.038 | .118 |
| day/night factor, b 1.0 | 1.033 [1.005, 1.064] | 1.028 | 1.036 | .134 |
| balloons | | | | .172 |

- The gain over arm I is real: .916 [.840, .976]. But every version is still a loss under the table's rule (low end above 1), and only sites with a record gain (532 of the 559 cases).
- A launch-time reading is far stronger. Stand-in with synthetic error per wind component of .5 / 1 / 2 m/s: .276 / .484 / .899 [.712, 1.110] of the climatology. At 2 m/s it is no longer a clear win, so sensor quality matters.
- `s2.14` already passed as an evaluation script: 0-3 km u,v CRPS 22-25 % better with pad readings (`docs/plans/MASTER_PLAN.md:596`). It is not wired in.
- The two do different jobs. A sensor helps on launch day only and **does not change measure 7 when planning ahead**. For planning, pad wind stays a loss.

**Suggested status:** park `mr31_hist_s100`, not killed. Reopen if planning-mode pad wind at sites with a record becomes a goal in itself, or if a new arm I successor gets measure 7 to about 1.08 or better without a record.

## 3. What could make it wrong
- The stand-in is a factor on finished samples, a diagnostic only (as a product it would be HIDES). A trained arm could do better, since it can also change spread and direction, or worse.
- The factor uses the net's own mean over each b5 station's cases (no truth in it).
- b .8 comes from the balloon rows, not from b5. The b 1.0 row is there for sensitivity.
- My cases skip the table's `wind_qc.clean` step, but give the same 559 cases / 28 stations and 1.134.
- 28 stations is few, and b5 has been looked at often.
- The sensor row uses noise around the balloon's own value. A real mast differs in place, height and averaging time, so real results will be worse.

## 4. Next experiment
Wire the pad sensor (`mr.51`, `docs/plans/V3_SPRINT_PLAN.md:766`), starting from the `s2.14` code. Pass rule, already in the plan: one bad value is rejected; 0-1 km wind 5 % better with a good reading; under .5 ms. Two additions: test reading errors of .5, 1 and 2 m/s, with no result worse than no sensor at 2 m/s; and always print pad wind twice, with and without the reading, so that a launch-day gain is never reported as a planning gain.

Not done, because of the stop: dataset script, bench option, config, job rows, tests, Blueprint, amended 061 rule.
