# task_089: Post-mortem dr.43 and next step for peak shear (iss.58)

created 2026-12-26 17:56

## Question
Post-mortem of dr.43 and the next step for iss.58 (peak wind shear 3-12 km).

Result (0xf1): `dr43_locnoise_s101` against `mr33_siteT10_lw3`: paired peak shear .984 [.973, .994] (asked .90), mean peak 11.84 against 11.70 (balloons 14.74), link of layers 4 apart .500 against .501 (balloons .11). Your re-draw on the finished net gave .14, so training did not use the new noise.

Questions:
1. Read the trained sizes of `noise_local` in the checkpoint. Did they shrink, start too small, or stay but get cancelled by the shared numbers? Which loss term pays for that (energy score, layer terms, weights)? CPU, 4 threads.
2. dr.41 did move the peak (.924) but cost shear at 0-1 km and low Ri at 6-12 km. Is there one change that keeps its gain without that cost, for example shared numbers only above 1 km? Or does iss.58 need another loss rather than more noise?
3. Ceiling: how much of the 1.26 over climatology can any noise change still remove?
Deliver: cause with numbers, at most one candidate as 8-field blueprint with a rule, or "stop here" with the reason. No patch yet.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
