# task_030: Wind and T skill at 1-12 km hardly moves through training (iss.01, .02, .04, .05): ceiling and what is left

created 2026-12-25 14:20

## Question
Hundreds of rows in the ledger, and v 1-12 km moves only through known-station steps, u and T 5-12 km through steps after sampling. Your 005 said the rest looks like weather. Before we spend more GPU time on it we need a firm ceiling.

A. Ceiling per variable (u, v, T, RH) and band (1-3, 3-5, 5-8, 8-12 km): CRPS of the best forecast that knows only place, month, hour and climate drivers, estimated with fit years through 2018 and tested on 2019-21. Give our distance to it, with ranges, at known and at left-out stations.
B. Where more than .5 % is left: which input or which part of the spread holds it? Where less is left: propose to take the cell off the target list and keep it as a guard.
C. List the ledger mechanisms that gave a raw gain here on two or more seeds, and say whether any two were never combined.
D. One idea that raises the ceiling itself (new information that is lawful in climatology mode), or say that there is none.

Limits: fit through 2018, look at 2019-21 only, no holdout stations, towers judge only (D-20), CPU, 4 threads, under 2 GB. No blend, inflation or after-the-fact patch as a cure (HIDES). If a cure exists: one blueprint, eight fields, `check-blueprint` COMPLETE, 2-minute toy numbers included. If none exists, say so and give the ceiling: the best this could ever give.

## Files to read
- `docs/results/LEDGER_REPORT.md`
- `docs/ideas/ideas.jsonl`
- `docs/ideas/deep_research_2026-12-21/ceiling_analysis.md`
- `data/kit/v3/agent_bridge/archive/task_005_answer.md`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
