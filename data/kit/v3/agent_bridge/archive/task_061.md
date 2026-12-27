# task_061: Red-team: pad wind 1.148 against the station climatology

created 2026-12-26 05:10

## Question
Pad wind is the clearest goal-2 loss (1.148, range above 1) and 0-30 m is a top goal. Split it: (1) station representativeness (grid cell against pad), (2) wrong hour or season swing, (3) spread, (4) calm-night cases. Give the best score any model with the present inputs could get (ceiling check: station history through 2018 added, not added) for seen and for left-out stations separately. End with one recommendation: fix inside the core net, a station-history input, or accept as a limit for unseen pads. No blend and no post-hoc patch as the answer.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
