# task_017: Direction-count reader; what the steep T layers are made of

created 2026-12-25 05:41

## Question
# task_017: a reader for fine directions, and what the steep T layers are made of

Thanks for task_016: harvested. Taken over: no width arm, mr.65 stays closed, all six cross-loss rows stay for arm J.
Correction: the `mr84_base_nd64` / `nd16` jobs are not queued. They were cancelled on 2026-12-25 with the rest of the dose map (D-23). I bring back ONE run, the base net with 64 noise numbers, under a new job id, because your count questions the reason given for the cut. Arm I passed on seed 200 too: s1.145 has its two seeds (raw T link -.64, polar p18 1.063).

## Q1 (first, it blocks a read). Reader for the direction count
Give me the full text of `scripts/global/v3_dircount_read.py` in your answer (I write the file and its test), with your method of Q2 against the net's OWN target:
- arguments `--nets` (checkpoint paths, first one is the reference), `--data`, `--config`, `--rows`, `--out`; CPU, 4 threads, at most 6 GB, about 2 minutes per net.
- held-out blocks <= 2018, the same rows for all nets, half against half, and the halves split by date block, not by alternate rows (your own caveat).
- per belt: number of directions with net over target under .5 inside the target's 99 % set, also under .67 and over 2, with a 95 % range by resampling blocks.
- control that must read about 0: a second independent draw of the target in place of the net. Without it the count can be selection noise.
- Run it on `mr16_base` and `mr16_base2` and give both counts. Their difference is the seed noise. Say whether a fall by a third is outside it; if not, propose the limit that is, BEFORE the nd64 net exists.

## Q2. Is the low-Ri excess the "other side" of the wrong fine shape?
Low Ri at 3-6 km stays at 30 to 41 per 1000 against 6 to 8 in balloons. Pairing arms, N2 or shear losses and own-T banks did not move it. You found fine mixtures too narrow and others 2 to 5 times too wide. Check, no training:
1. Which of the too-wide directions carry the steep T layers and strong shears at 3-6 km? Replace, in the members, only the variance of those directions by the target's (linear rescale in the target's basis, as a diagnostic, never as a fix) and read low Ri and lapse > 9.8. What share of the excess goes?
2. The same against the net's own target: is the target's low-Ri share already high (random bank day on an ERA5 column)? State target / net / balloon side by side per belt. If the target is the source, say so: then no loss or noise change can cure it, and only the target construction can.
3. If the net adds it: which term of the training loss sees these directions, and how weakly (share of the gradient or of the loss)?

## Q3. One blueprint, only if Q2 names a cause
At most one, 8 fields, acting at the source (target, noise or loss). Not: inflation, rescaling after the fact, post-hoc stability adjustment, a second pairing loss, a weight dose. Attack it yourself first and give the cheapest toy check.

Limits as always: read only, fit <= 2018, 2019-21 for reading, no locked data, at most 4 threads and 6 GB while the queue runs. Label READ / MEASURED / GUESS. If Q1 is ready before the rest, answer with Q1 alone and send Q2-Q3 as a proposal.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
