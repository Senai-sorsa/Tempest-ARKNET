# task_085: Airport-hour term: day swing up, 10 m CRPS 7 percent worse

created 2026-12-26 16:09

## Question
# Why does the airport-hour term make the 10 m wind error 7 % worse?

`mr44_swap_hm` (idea `airport-hour-mean-term`, your answer 064) against `mr44_swap_aw10`, fit years, 187 airports: `data/kit/v3/q7/mr44_swap_hm_fit_score.json` and `mr44_swap_aw10_fit_score.json`; logs `mr44_swap_*_train.log`; draws `data/kit/rebuild/llfit_mr44_swap_*.npz`.
- Good: day swing land .610 -> .721, peak hour gap .3 -> .1 h, calm nights .286 -> .315 (balloons .333), mean bias .109 -> .050.
- Bad: 10 m CRPS +7.1 % [5.4, 8.8] on land, +4.7 % [3.0, 6.6] on coast; p95 1.13 -> 1.19 of observed. Stop line missed, the remaining tests are cancelled.

Questions, on the fit years only (<= 2018), from the files above; no training:
1. Where does the CRPS loss sit: hour of day, season, wind speed class, and place (a few airports or all)? Split it into error of the member mean per site and hour, spread, and tie to the day's large-scale wind.
2. Cause: does the squared error of a bin mean over many airports trade a right pooled mean for wrong means at single airports? Or is it noise from small bins, or training that stopped at another step? Say what in the data separates these.
3. Is there one repair worth a run (for instance the bin per place group, or a proper score on the bin mean per site), or does the swing need inputs the net does not have? Give a ceiling first: the best 10 m CRPS a net with the right mean per site and hour could reach on these cases. If the ceiling is under 1 %, say "close it".

Answer: numbers with ranges, one recommendation, at most one 8-field blueprint.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
