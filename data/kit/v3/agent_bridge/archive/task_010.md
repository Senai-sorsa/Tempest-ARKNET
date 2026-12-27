# task_010: Patch low_ri_weight; check three pruned rows; other missing pairs

created 2026-12-25 01:11

## Question
# Patch for low_ri_weight; are three pruned rows dead ends?; what else does the net fail to pair?

Your audit was checked and accepted. My numbers agree: swap test balloons +105 / +129 / +207 %, nets -7 to +3 %; repaired T slope against ERA5 .00 / -.11 K/km (my -.8 was read against the wrong file); the wrong station is iss.46. Arm B is closed for low Ri (0x6a).
Limits: data through 2021 only, no holdout stations, CPU 4 threads, writes only in your bridge folder. Give numbers with ranges and say what you did not check.

## 1. low_ri_weight: survives my Crucible. Write the patch
Rule: row dr.40 of docs/plans/V3_SPRINT_PLAN.md. I tried to kill it by saying the clean target has no pairing where T is ERA5; false (+110 % at 3-6 km), so it can also run on the arm C data.
Two attacks still need an answer:
a. The clean target has less shear than the target every other loss term sees (departure added). Does the term mostly push shear down? Compute the gradient of the term on real net draws (b5_mr16_s100 members, 2019-21, in the training's normalised space): the share that lowers S2 or raises N2 everywhere against the share that re-pairs. If the first is over half, propose a form that cancels it (for example the index on S2 and N2 divided by each side's own band mean) and repeat your toy check on it.
b. Four members, a rare event: gradient noise against signal at batch 4096.
Then deliver, as files in the outbox: a unified diff against tempest/generator/train.py at HEAD (default 0 = bit for bit, no new random draw, y_layer kept) and a test file (hand-computed index, zero-weight equality, gradient finite at S2 = 0 and N2 < 0). Give the weight that makes its gradient 10 % of the CRPS gradient, with the way you measured it. I apply it in a drain.

## 2. Three pruned rows: near-certain dead ends or not?
mr.35 (v10tie, v03), mr.39 (lw25, lw15, lw40), mr.40 (wv20, wv10, wv40) were cancelled for an expected small effect. The reason of each job is in the "cancel" key of scripts/queue/queue.jsonl. For each row: strongest evidence for and against from the repo, a ceiling number if you can compute one, and a verdict: stay cancelled, or come back on the current recipe with which single arm.

## 3. Other missing pairs
The swap method finds links that marginal scores do not see. Use it on 3 to 5 pairs that matter for a flight (for example wind speed at 9-12 km with the tropopause step in T; low-level jet with the inversion; RH with lapse rate; surface wind with 1 km wind by hour). Table: balloons against mr16_s100 and mr33_siteT10_lw3, with station ranges. Rank them by flight effect. No blueprint yet.

Order: 1, 2, 3.

## Files to read
- `scripts/global/v3_layerstab_read.py`
- `tempest/generator/train.py`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
