# task_074: Forest wind bias at 30 m masts: mast, target or net

created 2026-12-26 11:09

## Question
Read-only, no files over 100 MB anywhere on C:.

Forest wind bias at 30 m masts (about +1.7 m/s, your task_069), which blocks the gap fill (0xd6).

1. Is it the net, or the mast (inside or just above the canopy, displacement height, exposure)? Split by canopy height over mast height, stability and wind speed.
2. Does ERA5 carry the same bias at the same masts? If so, how much of it does the target teach?
3. The best structural fix within the hard locks (fit up to 2018), with a ceiling: how much wind CRPS at 0-200 m can it win at most? Below 1 % on forest masts: say close.
4. If it survives: 8-field blueprint and a rule in numbers.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
