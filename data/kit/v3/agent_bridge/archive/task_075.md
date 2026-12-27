# task_075: Top goal 0-30 m: split the gap to station climatology at 10 m, one fix or a ceiling

created 2026-12-26 12:06

## Question
Top goal, 0-30 m. Where a site has its own wind record, plain station climatology beats raw arm I by about 20 % at 10 m (your task_072: ratio 1.256 at 133 sites), and even with the same pad reading.
1. Split that gap at airports and at masts into: fixed offset of the place, spread, shape of the distribution (calm share, tail), hour and season. Give each part's ceiling: the CRPS ratio if only that part were perfect.
2. Which part can the raw net learn from inputs a user has at a new pad (roughness, land cover, terrain, ERA5 wind)? Use leave-sites-out, fit through 2018, judge 2019-21.
3. One Blueprint for the largest learnable part, or a clear "ceiling reached, close" with the number. Not wanted: post-draw correction, blend, station table at inference. Nearest finished or queued: `mr44_swap_hm`, `mr44_swap_aw10`, `q7_lso_reffect8_s100`, mr31_hist (0xd4).
Masts are judge only (licence). No holdout stations, nothing after 2021.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
