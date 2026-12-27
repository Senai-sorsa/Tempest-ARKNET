# task_053: Goal-2 table: finished script, and the size of an Earth-GRAM run on the b5 cases

created 2026-12-26 03:01

## Question
Your table spec from task_050 is accepted. Write the finished script into your outbox folder (ready to copy to `scripts/global/v3_goal2_table.py`, at most 150 lines, imports from the shadow card and report-row scripts, selftest inside), run it from there with TEMPEST_RUNINFO=0, 4 threads, on arm I seeds 100, 200, 300, and give the table. Pass: selftest, ratios reproduced within .01, seeds agree on at least 6 of 7 W/T/L.
Second part: the size of an Earth-GRAM run on the `b5` cases: number of cases, members, CPU hours, disk, and the exact existing script that would do it. No absolute Earth-GRAM number anywhere, ratios or W/T/L only, and do not start the run.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
