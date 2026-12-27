# task_014: One T departure design: spread at 6-12 km (iss.49) against steep layers (iss.12)

created 2026-12-25 03:57

## Question
# One T departure design for two faults: too little T spread at 6-12 km (iss.49) and too many steep layers (iss.12, dr.25)

Main attacks your answer (Crucible) before anything is queued.

## State
- H recorded as a strict FAIL (0x70, 1.1034). Arm I (`mr33_ftI_noix_lr1_s100`) queued, rule unchanged. Your paired reading (I minus start net, polar p18) is written into row s1.145 before the run, no vote.
- Checked and recorded from task_013: net 14.4 per 1000 layers steeper than 9.8 K/km at 3-6 km, balloons 2.6; no second pairing loss after `ss05`; scaling fallback for `layer_cross_weight` noted in row mr.33.

## The conflict
1. **iss.49** (`docs/ideas/issues.jsonl`): the clean site T bank (`depart_bank_le2018_siteT10.npz`) costs T spread at 6-12 km on both base seeds: share outside the 5-95 % range .131 -> .148, error over spread 1.056 -> 1.086. Bank T departure sd at 6-12 km, old bank / siteT10: tropics 1.33 / .72 K, 30-60 deg 1.31 / 1.10, polar 1.28 / 1.18. The T factor 1.4 was tuned on the old bank (likely reason, untested).
2. **iss.12 / dr.25**: the same factor 1.4 made 41-53 % of the excess of steep layers in your task_006 split (old bank).
So a larger factor should repair 1 and harm 2.

## Questions
1. Targets only, no training (fit <= 2018, siteT10 bank): what do steep share (> 9.8 K/km, 1-3, 3-6, 6-12 km), low Ri, T sd at 6-12 km and the T layer links do by belt under (a) today's 1.4, (b) factor 1, (c) a zone factor that gives back the old spread, (d) `depart_scale_smooth` for T (exists in `tempest/generator/train.py`: only the height-smoothed part gets the extra factor), with a zone factor, (e) the log-stability form? Does (d) give spread back without steep layers?
2. Is the missing spread real? Compare the T error of the net at 6-12 km with what the clean bank should supply. If the old spread came from fixed station offsets, say whether a new pad has such an offset too (then it is honest spread and belongs in as one offset per row), or whether the net's mean should carry it.
3. Refute or keep: "plain inflation that HIDES". Say which form names the cause and which only widens.
4. Search `docs/ideas/ideas.jsonl`, `slop_graveyard.jsonl` and `REBUILD_LOCAL_EXPERIMENTS.md` for earlier runs of T27, T59n, s1.42, s1.44, s1.78 before you propose; report what they gave.
5. At most ONE blueprint (8 fields, `bridge.py check-blueprint` COMPLETE), config only if possible, with a pass rule holding both: spread at 6-12 km back and steep share not up, no T link weaker. If no form does both, say so; that is a valid answer.

## Limits
2019-21 only for reads, no 2022-23, no locked data. CPU, 4 threads, no member files below 10 GB free RAM; bank and target files may be read in row samples (your judgement below 6 GB: use `mmap` or stop). Mark RUN / READ / GUESS. Owed parts of task_013 (split by month and station, bootstrap, re-pairing) only if RAM allows, after question 1.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
