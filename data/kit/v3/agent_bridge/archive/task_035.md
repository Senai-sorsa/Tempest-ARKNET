# task_035: Upper levels without a candidate: QBO and warmings, 18 km error carried up, jagged members, no spread above 85 km

created 2026-12-25 15:18

## Question
# Upper levels, four open issues without a candidate: iss.43, iss.15, iss.18, iss.38

Read the four rows in `docs/ideas/issues.jsonl` first, then their ids in `docs/plans/V3_SPRINT_PLAN.md`, `docs/ideas/ideas.jsonl` and `docs/ideas/slop_graveyard.jsonl`, so that nothing closed comes back under a new name.

1. **iss.43**: QBO and sudden warmings at 18-34 km. How much of the error there is the state of the QBO / vortex on the day (not knowable from our inputs), and how much is a wrong answer to inputs the net does have (QBO30, QBO50, date)? Give the split in m/s and K by belt.
2. **iss.15**: the error at the 18 km top is carried into 19-34 km. How much of the 19-34 km CRPS would go if 18 km were right? If under 5 %, say so and close it.
3. **iss.18**: members too jagged at 24-34 km. Name the step that makes it (training data, noise size, knots of `EXT_M`, the join at 18 km), with one count per step.
4. **iss.38**: no source of spread above 85 km. Which public data through 2021 could give one, with licence and size, and does any flight measure we report depend on it? "Leave it" is a good answer if none does.

For each: cause with numbers, what share a cure could give at best, and KILL, WAIT or a candidate. At most ONE full 8-field blueprint in all, for the one with the largest reachable gain; check it with `bridge.py check-blueprint`. Author claude3, critic Main.

Limits: data 1991-2021 for causes, 2019-21 for screens with a fit through 2018; nothing from 2024 on, no locked stations, no 2022-23 scores. Raw model decides. Earth-GRAM only as ratios. Small counts only (CPU, 4 threads, under 2 GB, about a minute each).
Order: 1 and 3 first; if usage runs short, send those two and say what is missing.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
