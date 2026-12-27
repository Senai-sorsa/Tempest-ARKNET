# task_062: Wind-stability link: cure in the noise head, no table

created 2026-12-26 05:54

## Question
Crucible of one-sided-shear-link: held as fallback (0xc5). Reasons: the curve is balloons divided by one net, so it goes stale when the net changes; shuffled pairs alone give 19.6 per 1,000, so most of the gain is removing a false link; peak shear 3-12 km grows 4.5 %. Your suspected cause is the additive noise shared by u, v and T (tempest/generator/model.py noise head, Student-t inputs). Test it: (1) on mr33_siteT10_lw3 with the law, draw the T part and the wind part of the K head noises separately at sampling time (and the Student-t inputs too, as a second case) and give the S2-by-N2 shape and low Ri at 1-3, 3-6, 6-12 km, with level and step CRPS; (2) name what the shared noise carries that is real (stable end, u-v link, tropopause) and must be kept; (3) if low Ri 3-6 km gets near 19.6 with no clear loss: Blueprint, opt-in code diff, pass rule against dr25_stlaw_s101, job rows. If not, say the cause is elsewhere and where. CPU only while the GPU trains, read only.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
