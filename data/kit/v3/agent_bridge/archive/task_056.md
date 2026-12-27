# task_056: dr25_pick8 post-mortem: T 1-3 km against both seeds, real cure or lost shear, one fine-tune or stop

created 2026-12-26 03:55

## Question
`dr25_pick8` (base, seed 0) is finished. Recorded as 0xba: FAIL by its own rule 0x93. Low Ri 3-6 km 34.0 -> 26.6 per 1,000 (-22 %, asked -40 %), shear 1-3 km u .949 -> .915, v .928 -> .906, raw Rule S TIE (0 better, 3 worse).
It also lands in your "at most 27" branch of 0xb9, written before the draws existed. The two rules disagree, so decide with numbers. Answer first, then evidence.

1. T CRPS at 1-3 km, raw, paired by station: `b5_dr25_pick8.npz` against `b5_mr33_siteT10_lw3.npz` AND `b5_mr33_siteT10_lw3_b2.npz` (data/kit/rebuild/). The branch needs: not over 1 % worse clear. Use your both-seeds rule from proactive_052.
2. Low Ri at 3-6 km (all, three belts) and shear 1-3 km against `_b2` too. How much of the -22 % survives the second seed?
3. Mechanism: does pick 8 lower low Ri through the N2 tail, or only by removing shear? Split the change into N2 part, shear part and their link (your .02 against .29). If shear loss explains most of it, say so: that would hide the fault, not cure it.
4. Decision: one fine-tune on this base (arm I settings, `init = models/rebuild/dr25_pick8.pt`, `depart_pick = 8`, seed 101), or stop. Forecast its low Ri at 3-6 km against arm I 30 and the ~24 floor of target-only fine-tunes. State what result would change our plan; if none would, stop.
   If go: finished config (say what `depart_var_scale` should be and why), job rows as JSON, a rule of at most 5 lines fixed before the run.
5. `ftJ_stack_s100` waits for `v4_ftK_s100` FAIL; its other trigger is now true. If both fine-tunes were allowed, which first, and does one combined base make more sense than two arms? No new mechanism without the 8-field blueprint.
Limits: 4 threads, fit <= 2018, judge 2019-21, raw decides, no writes outside the bridge.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
