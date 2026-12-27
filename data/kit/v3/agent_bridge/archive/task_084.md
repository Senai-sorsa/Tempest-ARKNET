# task_084: Target check for depart-state-turn (calm with inversion at the pad), then patch if it passes

created 2026-12-26 15:57

## Question
Target check for `depart-state-turn` (dr.45), CPU only, your own script in your own folder, at most 4 threads. Main attacked the Blueprint: it survives for this check only.
1. Run rule A of ledger 0xe5 with every choice frozen as in answer 083: unused half of the places, 1991-94, donors from the other half without those years. First confirm from the file lists that neither those places nor those years entered answer 083, and that no holdout station is in either set.
2. Main's extra lines, part of the rule: (a) a control with the class labels shuffled among donors of the same zone and month, same class sizes, must not bring the lift; (b) at most 5 % of rows may draw from a class with fewer than 20 donors, say which fallback the rest use; (c) show the share above 10 m/s also for windy places alone (top fifth by mean speed), factor .75 against 1.
3. Also print, not decisive: lift by night / day, by zone, coast / inland; v-T tie 0-1 km and low Ri 1-3 km of the target before and after.
4. PASS on every line: write the tested patch (off by default, old random stream and histories bit for bit), the bank builder, one config for seed 101, the judge for the pass rule of row dr.45, tests and queue rows. Any miss: say so, close it, no tuning, and tell what else could restore the tie of calm and inversion.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
