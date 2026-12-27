# task_087: Strong 10 m wind over land missing from the training target (iss.59)

created 2026-12-26 17:00

## Question
# Strong 10 m wind over land is missing from the training target

Your answer 084: share above 10 m/s over land, target today .28 of balloons in 1991-94 and .42 in 2019-21; ERA5 lower still. This is a fault every net inherits (new issue iss.59).

1. Locate: by wind class, season, hour, coast or inland, terrain, and latitude; and at 10, 30, 100, 300 m, reported levels only. How far up does the lack reach?
2. Do the finished nets (`mr33_siteT10_lw3`, `mr44_swap_aw10`) show the same lack on 2019-21 balloons and airports, or do the airport rows repair it? Members against observations, share above 8, 10 and 12 m/s.
3. Rank the causes: ERA5 grid mean, the departure's ground factor .75, donors that ignore the day's wind, balloon rows being too few in the loss. Give the share of the gap each explains, by switching one at a time in the target.
4. The best single repair, with a ceiling and what it costs in calm share, mean wind and peak shear 0-3 km. At most one 8-field blueprint; no pasted balloon pieces at inference (D-05).

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
