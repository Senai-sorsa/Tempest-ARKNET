# task_064: 10 m day swing at airports: why weight does not fix it

created 2026-12-26 05:57

## Question
mr44_swap_aw10 stopped early (0xc6): with ten times the weight on airport rows only, the inland day swing on the TRAINED airports is .610 [.580, .642], w10_v2 .588; 10 m CRPS only .5 % better. Your task_045 expected the .28 share from sea and leftover land rows to come back; it did not, so that part is not confirmed. Find what limits a net on its own training airports. Your probe reached .76-.80 with 80 or more stations: what does the probe have that the net lacks? Check in this order: (1) inputs: local hour, sun angle, and whether the ERA5 or climate features carry the site swing at all; (2) the loss: does a CRPS on single hours reward a flat mean when the spread is wide, give the swing of the CRPS-best mean; (3) the target rows: hour coverage per airport in the training file (3-hourly, daytime gaps), and the height swap; (4) training length: swing against step, from saved logs. Report data/kit/v3/q7/mr44_swap_aw10_fit_score.json, archive/task_045_answer.md. Then one variant at the cause with Blueprint, expected swing on trained and judge airports, pass rule, cheap stop line, job rows. If the ceiling is under .60 on judge airports, say so and what it would need. Read only, CPU.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
