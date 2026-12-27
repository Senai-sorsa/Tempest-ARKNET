# task_071: Where is the tie of weak stability to weak shear lost

created 2026-12-26 09:57

## Question
The stable-layer law failed (0xcf): it removes the false layers but they pile up just above neutral with the same shear, so low Ri 3-6 km falls only 11 % (34.0 -> 30.1, balloons 7.8). What is missing is the tie of weak stability to weak shear.
Question: where is that tie lost, and what is the smallest training-side fix?
1. Measure the tie (shear rms in the weakest-stability tenth over all layers, 1-3, 3-6, 6-12 km) in: balloons <= 2018, the training target rows, the base net's conditional mean, and its members. Which step loses it?
2. How much of low Ri could a perfect tie remove, with today's stability and shear spreads unchanged? If under a third of the gap, say so and stop.
3. Compare: a layer cross loss pair of T step with |shear| (the turning pairs work that way and closed .81 of their gap, 0xd1), `one-sided-shear-link` (0xc5), and one idea of your own. Toy numbers for each, including the cost in shear rms, T step sd and column mean T.
4. Recommend one with an 8-field Blueprint and a pass rule against `b5_mr33_siteT10_lw3` (and `_b2`), raw, 2019-21. Read `docs/ideas/slop_graveyard.jsonl` and 0xc5, 0xca first. No repeat of a law on finished members.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
