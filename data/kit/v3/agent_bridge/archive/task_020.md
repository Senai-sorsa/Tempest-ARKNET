# task_020: Lost directions of the base net: cause and one design; attack on the turning rule

created 2026-12-25 07:45

## Question
# Task 020: which directions does the base net lose, and why

Two questions. The first is the large one.

## 1. Lost directions (cause, then one design)
`mr84_nd64_v2` (64 noise numbers instead of 32) is closed (0x7c). Directions with under half of the target variance, tropics / 30-60 / polar, in per cent: `mr16_base` 44.9 / 22.1 / 20.6, `mr16_base2` 46.3 / 24.7 / 19.1, 64 numbers 48.1 / 24.3 / 20.3. CRPS a tie (+.04 %). So the size of the noise is not the limit. Reader: `scripts/global/v3_dircount_read.py`, output in `data/kit/v3/q7/mr84_nd64_v2_dircount.*`.

Find out:
- **What they are.** Per belt: which variables, heights and vertical scales carry the lost directions, and how much of the total target variance they hold. Are they one cause or several?
- **Are they real.** Split them by the parts of the target: ERA5 itself, the random-day departure (`depart_prob` .7), the factors `depart_var_scale` / `depart_scale_*`. A direction that is only noise in the bank and not in balloons (2019-21, same directions) needs no cure, and then the count is the wrong target. Say so if it is.
- **Which part of training loses them.** Candidates: the level by level CRPS does not see them; step count or learning rate (compare a net's saved steps or a cheap short run on at most 4 CPU threads); the output layer's rank; the noise entering in too few places. Give a test for each that could show it is wrong, and run those that need no GPU.
- **Link to the known misses.** The missing ties found so far (v-T near the ground, T links across the tropopause, turning, stability with shear) were each cured, or are being tried, by one added loss each. Is there one common cause that one change would cure? Compare with what `layer_weight` .3 and `layer_cross_weight` .6 did to the count (`mr33_siteT10_lw3`, `mr33_lx6_lw3`, both seeds).
- **One design, or none.** If a real and useful part is lost: one arm as an 8-field blueprint with a rule on 2019-21 raw, the best gain it could give, and why it is not another version of a row in `docs/ideas/slop_graveyard.jsonl`. If the ceiling is small, say that no arm is worth a run, with the numbers.

## 2. Attack my changes to your proposal 028
Accepted with changes; the rule is in row mr.33 of `docs/plans/V3_SPRINT_PLAN.md` ("Turning pairs"), reader `scripts/global/v3_turning_read.py`. My reader gives -.021 / +.042 for `lx6_lw3` where you had -.016 / +.050. Both seeds must pass, since the seeds differ by .042 (north) and .068 (south) while the station range is only about .02. Is the rule passable at all if the net learns half the gap? Give the chance of a false pass and of a false miss from the four existing nets. Say what in the reader is wrong, if anything.

Your 027: the draw is fixed (`index_forecast.draw_z`, your Cholesky form, with a test). The slide below 18 km is parked: the month end adds .02 to .03 ensemble spreads to an ordinary hour's step.

Limits: read only, CPU at most 4 threads, 2019-21 for scoring and fit years up to 2018, no 2022 or later, no holdout stations. Give ranges over stations or blocks, and end with what you did not check.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
