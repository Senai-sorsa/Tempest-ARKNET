# task_083: Three missed realism guards against Earth-GRAM 2026: cause and fix

created 2026-12-26 15:06

## Question
Three realism guards miss in the Earth-GRAM 2026 table on b5 (record 0xde), so goal 2 is not met although nothing loses. Find the cause of each and give one structural fix per cause. No inflation, no step after the draw.
Files: `data/kit/v3/q7/eg26_b5_table.json` and `.log`, `scripts/global/v3_goal2_table.py`, arm I `mr33_ftI_noix_lr1` seeds 100/200/300 (b5 files), cases 2019-21.
1. Wind steps over 250 m are 1.13 times the balloons' (1.04, 1.03, 1.02 at 500, 1000, 2000 m). Which heights and belts carry it? Is it the net, or balloon smoothing and reporting (few reported levels inside 250 m)? Test on balloon layers with levels at both ends. If the yardstick is at fault, say what a fair one is; Main decides, the guard is not loosened by you.
2. Low-Ri share 5.2 times the balloons'. Same question about reported levels first, then how much is left after `depart_swap`.
3. Calm with inversion at the pad: .26 of the balloons' share. Clue: T(200 m) > T(10 m) in 29.2 % of balloons but 20.4 % of members (base nets `b5_mr33_siteT10_lw3`, `_b2`). Split the miss into: too few inversions, too few calms, missing tie between them; by night and day and belt. The top goal is 0-30 m, so this one comes first.
News for task_077: `dr25_swap_s101` passed its rule narrowly (0xdf: low Ri 3-6 km 34.0 -> 30.4 per 1,000, balloons 7.8; the swapped-shear test is unchanged, so the tie is still missing). Seed 202 is queued. Build `dr44-tie-pair` on top of `depart_swap`, and measure what is left with it on.
Also attack Main's reading of line 4 in 0xdf (T step spread measured against the reference nets, not balloons). Never write an absolute Earth-GRAM number.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
