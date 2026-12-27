# task_067: Small form of many shared head noise numbers; size of the wind draw

created 2026-12-26 06:58

## Question
Small form of "many shared noise numbers", and the choice of the wind-draw size.

A. `dr41_head32_s101` is queued (record 0xc9). A pass is only a test: it adds about 41 MB to a 72.4 MB bundle (limit 75) and also makes all 32 noise inputs heavy-tailed. Prepare now, so that a pass costs no waiting:
1. A small form: for example a low-rank or layer-banded head (each noise number reaches only layers near its own height), with parameter count, bundle size, and the link of layers 4 apart it can reach on paper (balloons .11, net .50). Say why `t3_lowrank8_invts` tied and why this one would not.
2. One control that separates "more head numbers" from "all inputs heavy-tailed".
3. Fine-tune side: does the fine-tune of arm I keep the head as the base left it, or would it need the same change?
B. `ft_wd4z3` (wind draw .4 above 300 m) passes its lines on both seeds so far, but its peak-shear CRPS is 4.0 % worse than arm I (your 060). Is that cost caused by the smaller draw itself, or by the 4 head numbers that the larger draw covered up? Would a size between .4 and .7 keep the step variance near 1 and lose less than 1 %? Use the finished members of `ft_wd4_s100`, `ft_wd4z3_s100`, `ft_wd4z3_s200` and arm I. Recommend one: adopt .4, adopt another size, or wait for dr41.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
