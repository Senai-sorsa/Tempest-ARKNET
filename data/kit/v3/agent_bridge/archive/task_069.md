# task_069: Gap fill: cause of the strong-wind cost at 0-1 km that vetoes it

created 2026-12-26 08:53

## Question
Gap fill 100-300 m (`gapf_ftI_s100/200/300` against `mr33_ftI_noix_lr1_s100/200/300`, record 0xce) restores part of the 10-100 m wind step on 3 of 3 seeds, but the rulebook veto D-01 blocks it: `tw spd>q90 0-1 km` is worse and clear on every seed (+.77, +.96, +1.00 %). Forest masts at 30 m also cost about +2 %. The veto is not to be loosened.

Files: `data/kit/v3/q7/gapf_ftI_s*_score.log/.json`, `_read.json`, `_low_score.json`; the bench outputs of the six runs; the gap-fill code in `build_balloon_ft.py` (`--wind-gap-fill`).

Questions, 2019-21 only, raw:
1. Where does the strong-wind cost sit: heights inside 0-1 km, station type, latitude belt, hour, a few sites or everywhere? Is it centre (members too strong or too weak), spread, or a truth problem (is the scored truth at 100-300 m a reported value, or a line between levels that a gap leaves too weak)? If the scored truth is an interpolated line, show the cell again on reported levels only. That is a diagnosis; it does not change the verdict by itself.
2. Does the cost come from the filled rows with strong wind (fill share q too large when wind is strong)? Compare the fill with full-resolution flights of 2017-18 above their q90.
3. Give ONE variant that keeps at least 80 % of the step gain and removes the cost by its cause, as an 8-field Blueprint with diff, config, job rows and a rule with numbers written before the run. If no variant is likely to do so, say so, and say whether the old mask (0xb8) is worth bringing back.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
