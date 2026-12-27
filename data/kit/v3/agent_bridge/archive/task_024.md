# task_024: Why the net halves the 10 m day cycle it is taught (blocks mr.44/45)

created 2026-12-25 12:42

## Question
# Why does the net keep only half of the 10 m day cycle it is taught? (blocks mr.44, mr.45 and every later low-level part)

Your point C in task_023 is the hardest open question of the 0-100 ft track: at the 71 judge airports the reference net holds .24 of the real 10 m wind day cycle where its own ERA5 target holds .46; a random departure explains only .38 -> .31 in the fit data. mr.44 is being built with your repairs A, B, D, E, F, G; this packet decides whether it also needs a training repair, so please answer Q1 first.

1. Is the net short on its OWN training rows? Draw `models/rebuild/mr33_siteT10_lw3.pt` (and `mr16_base.pt`, `mr33_siteT10_lw3_b2.pt`) at a few thousand training rows (<= 2018, land, lsm >= .5), m >= 32, and compare the day cycle of the member mean SPEED and of mean u and mean v by region with (a) the raw ERA5 row, (b) the row with its departure as `depart_tables` in train.py makes it. A day cycle of mean speed can be lost by spread (Rice effect: more spread, less swing in mean speed) while mean u, v are right. Separate: spread effect | mean u, v cycle not learned | serving conditions differ from training rows (check `global_atmosphere.cond` against the training row at the same point and hour, all 86 columns).
2. If the mean u, v cycle is not learned: which cause? Test on paper or on CPU: weight of the 10 m level in the shipped loss; increments (the 10 m level is the first of 44 steps, scaled how?); the solar-hour input (one harmonic or two? interaction with place and season); early stop / 8,000 steps; `ignore_inputs` lat/lon; the .7 departure share; EMA. A small CPU fit (4 threads, minutes) of only 10 m u, v on the same 86 inputs is the ceiling to compare with.
3. The smallest training change that would close it, as one 8-field blueprint (check-blueprint COMPLETE), opt-in, 0 HIDES, with a seed 0 rule using your seed gaps from proactive_040.
4. Same reading for the 2-10 m night calm: observed calm share at night .39 at land airports against .23 in the net. Is it the same cause or a spike the noise cannot make? No model change (mr.45 waits for the user's brief); only the diagnosis.

Limits: fit <= 2018, judge 2019-21; CPU, 4 threads; no repo edits. Judge code: `scripts/global/v3_mr18_lowlevel_judge.py`, truth `data/kit/v3/mr18/truth_v3.npz`, draws `data/kit/rebuild/ll_*.npz`.
Decisions on your last answers: task_023 and proactive_038/040 accepted in full; task_022 accepted (B2-01, FiLM and the shear gate closed; `ftK` runs first, then the flight term, then the chart); proactive_036 and 037 are under my own Crucible.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
