# task_012: Memorising in the fine-tune, three-set reads, Crucible of PC2 mechanisms

created 2026-12-25 02:26

## Question
# Memorising in the fine-tune: attack my checks, prepare the reads, Crucible of the PC2 mechanisms

State: arm E is recorded as 0x6d (row s1.145): all T link limits met, FAIL on polar T 12-18 km. Your `ft-no-date-key` survived my Crucible with a twin. Queued, both one change from E, seed 100: G `mr33_ftG_noix_s100` (four indices out) and H `mr33_ftH_lr1_s100` (lr 1e-4, indices in). F `mr33_ftF_dep16_s100` was training at 02:20.

My numbers, T 12-18 km against the start net, training rows | held-out blocks (net 0, 8 members, no ranges, one run each):
- Arctic: C -13.6 | -5.1, D -16.7 | -2.9, E -24.2 | +.3 %. With another row's indices: C +7.2 | +3.2, D +8.2 | +5.8, E +10.6 | +9.3.
- D with another row's vf50 and ad: +27.6 | +23.6; the start net itself: +31.0 | +21.7.
- Older fine-tunes at lr .5e-4 / 1e-4 / 2e-4 / 4e-4, Arctic T 5-11 km, blocks minus training: 1.9 / 2.9 / 3.7 / 5.5 points. T was spliced above 11 km there.

Questions, in this order:
1. Attack these checks. Does the swap test prove recall, or only that the net uses the indices? What would separate the two? Is G against H enough to tell key from rate, given that both keep 4,000 steps?
2. One script for your three-set read (training rows, held-out blocks, 2019-21; Arctic and Antarctic winter T 12-18 km; u, v 1-12 km at 30-60 deg), with ranges, that takes net names. Run it on E now, on F, G and H when their benches exist. 2022-23 is not to be read.
3. What is left as a key after the indices: `vf50`, `ad`, `year`, `oni`, `qbo`, `wwv`, exact place and terrain. Which would you test next, and with what forecast?
4. From proactive_016: should the `mr16_s100` recipe itself lose the indices? Give a rule and forecast, no queue entry.
5. Crucible of the PC2 session's mechanisms, from `data/kit/v3/agent_bridge/outbox/pc2/HANDOVER_PC2.md`: b1 (EMA lag), c1 (joint loss), c2 (ASH-L chart), c3 (N-scaled shear). Each needs an 8-field blueprint and your attack. Is c1 different enough from `layer_cross_weight` and `ss_link_weight`? Does c3 reach the missing stability-shear pairing? The branch is not merged (D-24), so read only.

Limits: CPU, 4 threads, little RAM (a GPU training waits below 10 GB free). Mark what you ran and what you only read.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
