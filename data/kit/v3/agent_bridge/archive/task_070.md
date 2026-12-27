# task_070: Tested patch: noise_local and airport_hour_mean

created 2026-12-26 09:57

## Question
Goal: one tested patch that Main can apply in a single drain. Both ideas survived Main's Crucible (0xd2, 0xd3 in docs/plans/MASTER_PLAN.md).
Work on a copy of the modules in your scratch folder; do not edit the repo.
1. `noise_local` (dr.43, your answer 067): model, train and every sampler or loader that sizes eps (bench, judge draw, export). List each file that reads the eps width.
2. `airport_hour_mean` (your answer 064). Condition from Main: the term stays OUT of the validation loss, because it would change which epoch is kept. Print it separately instead.
Give: one unified diff against HEAD that `git apply --check` accepts; the test file; both configs (`dr43_locnoise_s101.toml`, `mr44_swap_hm.toml`); job rows for dr43 (orders 3.47-3.476).
Tests, run by you on CPU, 4 threads: both flags off = same weights, same draws, same loss bit for bit as HEAD; `noise_local` on with its 70 numbers at 0 = output of the off net; nothing below 1 km changes; members equal to the truth give a term of 0; a 20-step CPU train with each flag.
The dr43 rule has a fifth line now: low Ri 6-12 km at most 2 per 1,000 above the reference (dr.41 added 5.7). Say whether you expect it to hold, and why. If task_068 is ready, put the donor-exchange diff in the same patch, as a separate hunk set.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
