# task_068: Swap of donors: spread by place, 12-18 km, final diff

created 2026-12-26 06:59

## Question
Two checks on your `depart_swap` (answer 063) before Main puts the code in. My Crucible (record 0xcc) lets it survive with two added target conditions.
1. Spread by place: departure sd per 10-degree box (T and wind, 0-1, 1-5, 5-12, 12-18 km), swapped against not swapped. Condition: within 5 % in at least 90 % of the boxes with 200 rows or more. Also by local stability third: do large departures gather in the stable rows, and do balloons show the same?
2. 12-18 km: target step sd (T, u, v) within 2 %, and low Ri there.
Also T-RH link and RH steps, and three swap seeds for the main table.
If either condition fails: the smallest change that repairs it (for example swap only between rows of the same box, or cost with a penalty on the place), with the same table. Give the final diff and the CPU test as one block ready to apply, together with `stable_law` as a number (062), since both go into one drain.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
