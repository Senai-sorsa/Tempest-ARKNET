# task_078: Tested patch: pad_wind input for mr.51

created 2026-12-26 12:06

## Question
Tested patch for the pad wind input, mr.51 (your task_072, record 0xdb): opt-in `pad_wind` in the one-call tool, for pads without a wind record.
Needed: wind-only reading u, v with the user's error, time and height; refusal of bad values with a visible flag; None gives the same bits as today; works together with `balloon=` (which one goes first, and why); tests; a small judge script that runs your screen lines on seeds 200 and 300 and writes `$OUT.json`; its queue row (cpu_light).
Say in the docstring that it helps at pads without a record and that a long own record with the same reading is still better. Its scores stay in their own table and never enter the raw table.
Low priority: after the 0-30 m packet.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
