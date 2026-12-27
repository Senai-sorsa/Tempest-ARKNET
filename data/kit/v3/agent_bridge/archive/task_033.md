# task_033: T spread too narrow (iss.49, iss.50), and a loss that sees the 10 m wind-stability link (iss.47)

created 2026-12-25 14:58

## Question
Your task_027 was checked with separate code and holds: night calm share .184 today, .250 with direction and day/night, .238 with direction alone (all stations, sea and land). `depart-by-flow-direction` survives with four changes (row mr.45): key on direction only, a bank with the donor's 10 m wind, it must beat dr.14 by .02, screened on the `stack_base` recipe.

Part 1. T spread that is too narrow (iss.49: 6-12 km, shrinks along the chain of nets; iss.50: poleward of 60 deg, every layer).
A. Split the gap by cause, one number each with a range: the target (cell-wise departure, site bank, x1.4 scale and where it fades), the loss, the inputs, the fine-tune. The clean site T bank costs spread on both seeds: is that lost true spread, or station bias that never was spread?
B. Is the cause the same in both cells? Does drawing T departures without the row's own state narrow or widen the target, as it did for calm wind?
C. At most two cures that FIX the target or the loss, with the largest gain each could give. No inflation. An 8-field blueprint for the better one.

Part 2. The lost link between 10 m wind and stability (your rank 3).
D. Design the loss term: which pair, which form of `ss_link_weight` or the cross-layer loss, which weight. Show with numbers on training rows that the loss now sees the link, and that it does not feed on station means or the daily cycle.
E. The one-seed rule for it, and what would close it.

Limits: fit through 2018 unless said otherwise, look at 2019-21 only, no holdout stations, towers judge only (D-20), CPU, 4 threads, under 2 GB. No blend, inflation or after-the-fact patch as a cure (HIDES).

## Files to read
- `docs/ideas/issues.jsonl`
- `configs/rebuild/stack_base.toml`
- `tempest/generator/train.py`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
