# task_095: Post-mortem dr.46: what is left of the false turbulent layers

created 2026-12-26 22:55

## Question
# Post-mortem of dr.46: what is left of the false turbulent layers, and can the base net still cure them?

dr.46 (stable output law + tie of T step and wind step, seed 101, raw, 2019-21) gives low Ri per 1,000 layers, base -> arm (balloon): 1-3 km 58.6 -> 55.3 (21.3), 3-6 km 34.0 -> 23.8 (7.8), 6-12 km 59.1 -> 49.2 (8.5). Layers past the adiabat 3-6 km 17.1 -> 5.5 (2.6). Weak ratio 3-6 km 1.39 -> 1.105 (rule 1.10, balloon .81): missed by .005, so by its rule law, tie and both are closed in the base net. North of 60 at 1-3 km nothing moves (51.3 -> 53.5 and 53.6 -> 53.5; balloon 15.1).

1. Split the rest, per height block (1-3, 3-6, 6-12 km): layers past the adiabat; stable layers with too weak dT/dz; right dT/dz but too much shear; missing link between both. How much would each perfect repair win alone? Your 093 predicted 23-24 for 3-6 km, so the method holds; now do 1-3 and 6-12 km, where we have no cause.
2. Is it the net, the training target, or the output grid? Read the same share in the ERA5 columns and in the departure targets, on the same levels and cases. If the target itself has it, no loss can cure it: say so.
3. North of 60, 1-3 km: which layers (inversion top, season, hour, sea ice or land)?
4. RULE, written now: propose a new base-net arm only if one mechanism not yet tried would win at least a third of the rest at 1-3 km or 6-12 km in the offline split, without a post-hoc repair. Then one 8-field blueprint, config first. Else: "closed in the base net", and what the guard would need instead. Do not propose a looser limit or a retry of dr.46 on another seed.

Files: `docs/plans/V3_SPRINT_PLAN.md` rows dr.25, dr.44, dr.46; your answers 091-093 in `data/kit/v3/agent_bridge/archive/`; outputs of the queue ids `dr46_lawtie_s101_*` (paths in `scripts/queue/queue.jsonl`). Fit <= 2018, 2019-21 for the read, CPU 4 threads.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
