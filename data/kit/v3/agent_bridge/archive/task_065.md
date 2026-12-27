# task_065: mr31 pad history: leak-safe build as a diff, or stop

created 2026-12-26 06:58

## Question
Build `mr31_hist_s100` leak-safe, as a diff for Main (you write it into your answer only).

My Crucible of your 061 proposal: a station's record contains the row's own year, so a training row would see part of its answer, and at test time the record behaves differently (that is a recall trap like the daily indices, 0x6f). Answer these with numbers first, then write the code.
1. Training rows: the pad record must leave out the row's own year (or better its own year and the two next to it). How much weaker is the record then, and does its information match what a 2019-21 row gets from the record through 2018? Give the correlation with the site offset for both.
2. No year after 2018 in any record used in the screen, no holdout station, no 2022+ value in the file for this arm.
3. How often is the record hidden in training (flag 0), so that a pad without records keeps arm I's score within 1 %? Give the rate and why.
4. Is a tie (about 1.05) worth four new inputs, against simply reading the pad wind with a sensor (`pad-sensor-update`)? If not, say so and stop here.
Then: dataset script, bench option (flags on, all 0, shuffled), config, job rows in the queue format, test list, 8-field Blueprint, and the 5-line rule of 061 changed where the points above ask for it. Keep defaults bit for bit. Pad wind is always printed twice, with and without the record.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
