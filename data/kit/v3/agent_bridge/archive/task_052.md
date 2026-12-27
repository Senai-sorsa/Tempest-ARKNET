# task_052: stack_base: second base seed, fine-tune, or stop (answer first)

created 2026-12-26 03:01

## Question
Answer this one first. `stack_base` against `mr33_lx6_lw3`, seed 0, raw (0xb6, row dr.14, logs `data/kit/v3/q7/stack_base_*.log`): score TIE (0 better, 3 worse, 33 level), all lines of its written structure rule met, landing 10 km 2370 -> 2380 m.
1. Which run decides more per GPU hour: a second base seed, or a fine-tune on `stack_base` with arm I settings (seed 100)? Or neither, if no goal measure can move by more than its range? Give the expected change per goal measure and the reason. Note that the -.050 on the tropical wind has no range on the paired change; compute one from the finished draws if you can.
2. If one is worth running: ready config, job rows (JSON lines) and the rule written before the run, with numbers.
3. Mast gains (coast T -2 %, open mast wind 10 m -1.7 % [-2.6, -.5]): real part of the stack or noise of one seed? Name the part of the stack that would do it.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
