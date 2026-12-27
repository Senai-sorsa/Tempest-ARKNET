# task_050: One table for goal 2: the seven flight measures

created 2026-12-26 01:00

## Question
Goal 2 (real wind and temperature profiles for rocket flight) has never been read as one result. Please specify one reader that gives a single table for the seven flight measures already used in the project (find their definitions in the Shadow Card code, the plan section 2.12 scoreboard and the shipping gate; list file and line for each).

Needed: (1) for every measure the formula, height band, observed reference, noise floor from the balloons against themselves, target and pass rule, 3-seed mean with ranges over stations; (2) which existing bench or draw file gives it, and which measures have no file today; (3) which pairs measure the same thing; (4) what the table reads for `b5_mr33_ftI_noix_lr1_s100` from files on disk, 2019-21 only; (5) a script outline under 150 lines, at most 4 threads and 6 GB of RAM. No 2022+ data and no Earth-GRAM values, only ratios or W/T/L.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
