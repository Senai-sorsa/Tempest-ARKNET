# task_057: Crucible: stable law only above 1 km

created 2026-12-26 05:10

## Question
I put your closed stable law into the net (tempest/generator/ashl.py stable_law, ThermoChart.forward) with one change: it acts only on T steps above 1 km. Reason: on 200 random columns it made MORE unstable layers in the 10-200 m block (294 -> 375), 110 -> 55 at 200 m-1 km, 29 -> 0 above 1 km. Attack this: (1) is there a kink or a false layer at the 1 km seam; (2) does the net push raw steps far below 0 in training so the law only hides them; (3) should 300 m-1 km use the law too (iss.16), with real afternoon layers kept. The run dr25_stlaw_s101 is queued, rule in plan row dr.25 (0xc0). Say if the run should be cancelled or changed before it starts, and why. Read only.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
