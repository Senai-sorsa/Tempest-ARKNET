# task_079: Tested patch (user ruling D-27): 100-300 m wind on reported levels only

created 2026-12-26 14:00

## Question
Tested patch, confirmed by the user on 2026-12-26 (D-27): score 100-300 m wind on reported balloon levels only, for FUTURE runs.
Needed: an opt-in in the screen scorer (`scripts/global/v3_screen_score.py` and what it calls), default bit for bit as now, that prints both scores side by side: reported levels only (this one decides in rows registered with it) and all levels (old, for continuity).
Fix the rule in writing before any run is judged: the definition of "reported" (your task_069: no wind report within max(15 m, .2 H) = line; what to do with code 255, not known), which q90 strong-wind threshold goes with the new score (the frozen ones contain line values), smallest number of cases per cell, and the same mask for base and arm.
Test file, case counts lost per cell on the 2019-21 set, and what changes for the reference seeds against each other (noise floor). Do not re-judge finished arms; the gap fill stays parked and is not to be rescued with it. Not above 2021.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
