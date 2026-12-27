# task_027: Calm stable nights at 10 m (iss.47, iss.21): why training loses them, and what would keep them

created 2026-12-25 14:20

## Question
Lowest 30 m is a top goal of the user. Known: calm share at night on land at 10 m .393 in reports, .228 in the net (day .207 against .187). The link between 10 m wind and low-level stability at night: balloons -.26, training target -.19 (-.15 with departures), nets -.02 to .00. So the target has most of it and the net does not learn it. The day cycle has the same pattern: the net holds .72 of the ERA5 cycle on its own rows, .47 at nearest points. Three mr.44 arms (10 m weight, airport rows, both) are queued and aim at the day cycle, not at calm nights.

A. Why is the link lost? Separate: too little loss weight on 4 of 179 columns, noise shared wrongly between T and wind levels, the departure step breaking pairs, too few steps, inputs that cannot tell a clear night from a cloudy one. One number for each.
B. Will the three queued arms move the calm share at all? Predict each arm's calm-night share and link before it runs, so we can check you.
C. What is the best reachable calm share with the present inputs?
D. Rank at most three learned candidates by expected gain per GPU hour. Do NOT design mr.45 or the V4 boundary-layer module B5-01: the user sends a separate brief for those. Say which of your findings that brief must respect.

Limits: fit through 2018, look at 2019-21 only, no holdout stations, towers judge only (D-20), CPU, 4 threads, under 2 GB. No blend, inflation or after-the-fact patch as a cure (HIDES). If a cure exists: one blueprint, eight fields, `check-blueprint` COMPLETE, 2-minute toy numbers included. If none exists, say so and give the ceiling: the best this could ever give.

## Files to read
- `scripts/global/v3_mr18_lowlevel_judge.py`
- `data/kit/v3/mr18/truth_v3.npz`
- `scripts/global/v3_layerstab_read.py`
- `data/kit/v3/agent_bridge/archive/task_015_answer.md`
- `data/kit/v3/agent_bridge/archive/task_024_answer.md`
- `configs/rebuild/i5e_base.toml`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
