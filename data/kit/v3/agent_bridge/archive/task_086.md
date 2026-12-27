# task_086: Which site facts predict the airport yearly 10 m wind error

created 2026-12-26 17:00

## Question
# Which site facts predict the airport's own yearly 10 m wind error?

Your answer 085: correct yearly means per airport would take 7 % off the 10 m CRPS on land; `aw10` reaches a slope of only .61 even on its training airports. 0xe0 names the same site offset as the main part of the 0-30 m gap.

Test, fit data <= 2018 only, no training of the net, CPU 4 threads:
1. Target: yearly 10 m mean error per airport of `aw10` (2014-18 truth, `data/kit/v3/mr18/truth_fit_v2.npz`). Inputs only from what is on disk and exists for any point on Earth: terrain height difference and roughness at several scales, slope and valley position, distance and direction to coast, land cover, ERA5 roughness, ERA5 10 m mean and gust. List what is missing; download nothing.
2. Predict with a simple regression, whole regions left out (not single airports). Report R2, the share of the 7 % it would win, and which inputs carry it, against two controls: the net's present inputs alone, and shuffled site facts.
3. RULE, written now: at least a quarter of the error variance explained in left-out regions, clear of the shuffled control, else "close: the site mean needs a local report" and say what that means for `pad-sensor-update` (mr.51). If it passes: one 8-field blueprint.
Separate instrument or reporting faults (calm threshold, rounding, height of the mast) from real exposure where you can.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
