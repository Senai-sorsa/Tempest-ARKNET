# task_029: Strong winds poleward of 60 deg at 12-18 km (iss.51): find the cause

created 2026-12-25 14:20

## Question
The only open issue with no known cause. Your 018 and 019: target excess above q90 +.04 to +.05 m/s, net +.28 to +.32; steps, width, noise shape, layer loss, seed and daily inputs are ruled out. Part is the reference (58 % of polar launches reach 18 km, the calmer ones); weighted back +.17 / +.10. Three winters do not separate a net fault from weather. New since then: `rtf12_base` passed its rule and cuts the tropical part; read `rtf12_base_windtail.json` for what it does poleward of 60 deg.

A. Test what is not ruled out: polar vortex state unseen by the inputs (compare vortex-strong and vortex-weak winters 1991-2018, inside the fit years, where there are 28 winters and not 3), few rows per polar area under `balance_groups`, latitude hidden by `ignore_inputs`, the u/v frame near the pole, a too smooth link between the season and wind strength.
B. Does the fault exist on the net's own training rows at the pole? If not, it is generalisation or weather, and the answer is to stop.
C. Verdict: cause and cure, or a proof that this is mostly weather and reference, with the wording for closing iss.51.

Limits: fit through 2018, look at 2019-21 only, no holdout stations, towers judge only (D-20), CPU, 4 threads, under 2 GB. No blend, inflation or after-the-fact patch as a cure (HIDES). If a cure exists: one blueprint, eight fields, `check-blueprint` COMPLETE, 2-minute toy numbers included. If none exists, say so and give the ceiling: the best this could ever give.

## Files to read
- `data/kit/v3/agent_bridge/archive/task_018_answer.md`
- `data/kit/v3/agent_bridge/archive/task_019_answer.md`
- `data/kit/v3/q7/rtf12_base_windtail.json`
- `scripts/global/v3_windtail_read.py`
- `configs/rebuild/i5e_base.toml`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
