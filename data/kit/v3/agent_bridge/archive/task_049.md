# task_049: Mask/bank and leave-stations-out groups: run as is, redesign or cancel (answer first)

created 2026-12-26 01:00

## Question
The groups `q7_c1mask`, `q7_c1bank`, `q7_c1`, `q7_c1c2` (section 3_SEC_C1C2, orders 370-510) and `q7_lso_*` (530-740) in `scripts/queue/queue.jsonl` were written before the fill-mask result (0xaa), before the raw-first rule of 2026-12-24 and before `stack_base`. They start within hours, so please answer this one first.

For each training row, from its command, config and rule: does it still test an open question on the present base, or is the answer already known? Give RUN AS IS, REDESIGN (exact changed command or config, rule, cost) or CANCEL (the numbers that show a near-certain dead end; doubt means run). Check that the mask arm is not the design already refuted, and that every base file named in a score row exists or is produced by a queued job. Also say which rows should wait for the `stack_base` score. End with a table of one line per row.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
