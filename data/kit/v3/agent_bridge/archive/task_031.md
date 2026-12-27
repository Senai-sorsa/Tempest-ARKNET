# task_031: Links the members lack: southern turning (iss.17), wind-T tie (iss.20), upper part on lower part (iss.19, iss.22)

created 2026-12-25 14:20

## Question
Known: vector turning, 0-1 / 1-3 km, north / south: balloons -.137 / +.165, `mr33_lx6_lw3` -.021 / +.042 and -.063 / -.026. The base target has the turning, the base nets lose it. v-T tie: balloons +.29, targets +.32, base members +.10, better with the layer cross loss. Lower-upper link -.44 in balloons, -.07 in members. A stronger cross loss (`mr33_lx10_lw3`) is trained, its scores are queued.

A. Is there one common reason why the net drops weak links between variables or heights that its target holds? Weigh: the energy score's low power for correlation, 4 members, noise size, the size of each batch group.
B. The present losses fix one link at a time (T layers, wind-T, turning). Is there one score that covers all of them at the same cost? Compare with what stands in the graveyard and in `split-energy-score`, `joint-profile-loss` and `ashl-chart` before proposing anything.
C. Attack the turning rule in row mr.33: can `lx10` pass it by accident, or fail it though the idea works?
D. For the 18 km join: what must the upper part be told about the lower part so that a member is one draw? Numbers for how much of the -.44 each candidate carries.

Limits: fit through 2018, look at 2019-21 only, no holdout stations, towers judge only (D-20), CPU, 4 threads, under 2 GB. No blend, inflation or after-the-fact patch as a cure (HIDES). If a cure exists: one blueprint, eight fields, `check-blueprint` COMPLETE, 2-minute toy numbers included. If none exists, say so and give the ceiling: the best this could ever give.

## Files to read
- `scripts/global/v3_turning_read.py`
- `scripts/global/v3_windtie_read.py`
- `data/kit/v3/q7/mr33_lx6_lw3_tie.json`
- `data/kit/v3/q7/mr33_lx6_lw3_tlinks.json`
- `configs/rebuild/mr33_lx10_lw3.toml`
- `docs/ideas/slop_graveyard.jsonl`
- `docs/plans/V3_SPRINT_PLAN.md`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
