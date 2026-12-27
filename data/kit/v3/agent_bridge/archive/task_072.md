# task_072: Pad wind with a reading: test and build plan (mr.51)

created 2026-12-26 09:57

## Question
Pad wind without a reading stays a loss against climatology (best 1.039, 0xd4). Next lever: a wind reading at the pad (idea `pad-sensor-update`, row mr.51).
1. Find what exists already for mr.51 in the repo (code, tests, plan text) and what is missing.
2. Test on 2019-21 judge sites, raw members of arm I (`ll_` draws already on disk): update from one 10 m reading at launch time with an error of .5, 1 and 2 m/s. Report CRPS over climatology at 10, 30, 60-100 m and 200 m, day and night, with and without the reading, with station ranges, plus coverage. A reading at the scored level must be a separate noisy value, never the truth itself; say what truth it is drawn from and how that flatters the result.
3. Also give the fair rival: climatology updated by the same reading. The net must beat that, not plain climatology.
4. State FIXES or HIDES: this is an opt-in input a user supplies; it must not be counted in the raw no-reading table.
5. Smallest build plan with interface, tests, pass rule, 8-field Blueprint.
Locks: no holdout stations, no 2024-26 data.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
