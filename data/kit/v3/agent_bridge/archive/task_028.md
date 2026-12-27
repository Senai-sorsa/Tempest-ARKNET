# task_028: Too many unstable and low-Ri layers at 3-12 km (iss.12, iss.16): one cause list and one cure

created 2026-12-25 14:20

## Question
Several cures failed one by one: own balloon T (-15 to -25 % and through spread, not pairing), member lapse and re-ordering (cover it), the stability loss (.05 cuts low Ri 16 %, steep T layers only 10.7 to 9.5 per 1000, balloons 2.6), logstab ratio form. Known: low Ri 3-6 km 31.6 per 1000 served against 7.8 in balloons; the fine-tune target holds the pairing of shear and stability, the base target does not; about half the steep-layer excess is the departure factor on sharp vertical detail (`bsd1000`, since then out by its own rule). Layer-cross T-RH survived your review and waits for `stack_base`.

A. Make one budget of the excess: target, base training, fine-tune, sampler, height-to-level step. Shares must add up on the same cases, with ranges, for low Ri and for steep T layers apart.
B. Which failed cures aimed at a small share of the budget, and does any deserve another try because it was tested in the wrong place?
C. Design the one cure with the largest share. The base target lacks the pairing: can the departure be drawn so that shear and stability stay paired (same day, same balloon) without the random-day T step?

Limits: fit through 2018, look at 2019-21 only, no holdout stations, towers judge only (D-20), CPU, 4 threads, under 2 GB. No blend, inflation or after-the-fact patch as a cure (HIDES). If a cure exists: one blueprint, eight fields, `check-blueprint` COMPLETE, 2-minute toy numbers included. If none exists, say so and give the ceiling: the best this could ever give.

## Files to read
- `data/kit/v3/agent_bridge/archive/task_006_answer.md`
- `data/kit/v3/agent_bridge/archive/task_021_answer.md`
- `data/kit/v3/agent_bridge/archive/task_024_answer.md`
- `data/kit/v3/q7/bsd1000_base_stab.json`
- `data/kit/v3/q7/dr40_ownTraw_nw_ss05_s100_stab.json`
- `data/kit/v3/q7/mr33_ftI_noix_lr1_s100_stab.json`
- `tempest/generator/train.py`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
