# task_059: Night wind step on masts: half of the real size

created 2026-12-26 05:10

## Question
Top goal 0-30 m. Night wind step 10-100 m: masts 3.29, arm I 1.60, gap fill 1.95 m/s; daily swing of 10 m wind only .26-.64 of the real one; calm night share at coast masts .09 real, .14 net. Gap fill costs the forest mast 30 m +2 % on both seeds (0xbd). Find: (1) which nights carry the miss (stability, cloud, season, station type), (2) whether the target, the 30-100 m interpolation or the recall loses it, (3) why the forest mast at 30 m gets worse and whether a surface-type rule avoids it, (4) at most two variants with Blueprint, pass rule and job rows. Only masts and stations in data/kit/v3/mr18/truth_v3.npz, years through 2021, no holdout.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
