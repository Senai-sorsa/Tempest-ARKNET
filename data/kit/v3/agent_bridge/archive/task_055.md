# task_055: Clean station climatology for the judges; T' law rule text and three low sub-bands

created 2026-12-26 03:01

## Question
1. `b5_clim.npz` holds the judged balloon itself in 24 % of the 2019-20 cases (your task_050). List every reader that uses it for a verdict or a skill number, how far each published verdict moves if only 2021 or a through-2018 climatology is used, and which verdicts flip. Give the build command for a clean file `b5_clim_le2018.npz` with its RAM and run time, and the smallest patch that makes the readers take it.
2. T' law (mr.49): text for `data/kit/v3/mr49/rule_theta.md` with the pooled 8-seed spread line of task_044 (mean log spread ratio at most .10; CRPS of the flight's own roughness better than the sheet, range clear of 0), plus the refit of 0-2 km in three sub-bands, as a ready patch for `scripts/global/v3_mr49_theta.py`. The judge half stays closed: do not read it, use the fit half only.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
