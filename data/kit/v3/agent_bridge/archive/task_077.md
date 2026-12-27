# task_077: Tested patch: dr44-tie-pair, two switches

created 2026-12-26 12:06

## Question
Tested patch for `dr44-tie-pair` (your task_071; Main's Crucible: survives, record 0xda). It is queued only after `dr25_swap_s101` is read.
Base: the repo now has your task_070 patch (`depart_swap`, `noise_local`, `airport_hour_mean`). Diff against that tree, same block format as task_070.
Needed: `depart_retie` and `tie_pair_weight`, each switchable alone (a pass must be traceable to one part), default 0 and bit for bit as before; both must work together with `depart_swap`; config `dr44_tiepair_s101`; tests; queue rows (score_b2 waits for score).
Also answer: with `depart_swap` on, how much of the low-Ri gap at 3-6 km is left for this idea (target level, on data through 2018)? If under 10 % of the net's value, say so and do not write the patch.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
