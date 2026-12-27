# task_076: Low Ri at 6-12 km: 7 times too many, find the cause

created 2026-12-26 12:06

## Question
Low Ri at 6-12 km: raw reference 59.1 per 1,000 against 8.5 in balloons, about 7 times too many, and dr.43 does not repair it (your tasks 067, 070).
1. Same chain as task_071, for 6-9 and 9-12 km: how much is already in ERA5 rows, how much comes from another day's departure, its size, the T factor, float16 steps, and how much does the net add? By latitude belt and season.
2. Is the cause the weak T gradient near the tropopause, too much wind-step spread, or the missing tie? Swap tests with finished draws.
3. How much does it matter downstream: does it change any Rule S cell, peak shear or the flight measures? If it does not, say so and rank it below the 0-30 m work.
4. One Blueprint for the largest cause, or close it with the ceiling.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
