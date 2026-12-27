# task_088: Tested patch: fc.04 rolling T shift in the tropics

created 2026-12-26 17:00

## Question
# Tested patch: fc.04, rolling T shift in the tropics, with its judge

Row fc.04 of `docs/plans/V3_SPRINT_PLAN.md`; evidence `verify_tropical_drift.log` (-7.5 and -7.3 % offline). Base: `tempest/output/global_forecast.py` as it is now (fc.01 and fc.02 options are in).

Write, all off by default and bit for bit when off:
1. The option: mean T error of the last 180 days, truth at least 5 days old at run start, plus a fixed balloon offset; tropics only, T only. State where live use takes the running error table from, and refuse to run when it is missing or too old.
2. A judge like `v3_fc02_rough_judge.py`: fit <= 2020 and judge 2021 first; 2022 only if 2021 meets the rule. Rule as in the row: T 1-5 and 5-12 km, days 4-10, at least 3 % better CRPS, range below 0; every other zone and variable identical to the last bit.
3. A leak test: changing any truth younger than 5 days before run start must not change the output.
4. Interaction: does it still work with fc.02 (A) and fc.10 on, or do they touch the same numbers?
Give the diffs, the tests, the queue rows, and the order in which to apply them.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
