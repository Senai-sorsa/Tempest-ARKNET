# task_040: Crucible: repaired mr.44 height swap, and fill_mask

created 2026-12-25 19:21

## Question
# Crucible: the repaired height swap of mr.44, and whether `fill_mask` has the same fault

Read first: row mr.44 of `V3_SPRINT_PLAN.md` (entries 0x86, 0x9d, 0xa1), `iss.21`, `iss.47`, `iss.07`, `iss.03` in `issues.jsonl`, then the same ids in `ideas.jsonl` and `slop_graveyard.jsonl`, so that nothing closed comes back.

**What happened.** `ground_swap_apply` (`tempest/generator/train.py:533`) gives every member the row's true level at heights that may not teach the row (airport rows: u, v at 10 m of ERA5 rows are swapped; airport rows keep only the lowest heights). The shear-tail term mixes a swapped level with the member's own next level. Main's count: best spread factor 1.0 without the swap, .7 / .6 with it. The arm's members are 40 % too narrow at 50 m, and wind at 30-100 m is 35-38 % worse on open towers.

**The cure (author Main, critic you).** In a swapped row, a layer with one swapped and one own end takes no part in the shear-tail term; layers with two own ends or two swapped ends stay as they are; other nonlinear terms that mix heights refuse to run with a swap.

1. Attack the cure. Which terms of the arm's loss (`configs/rebuild/mr44_swap_w10.toml` on `i5e_base.toml`: level CRPS, energy score, step CRPS, shear tail, derived, spectral, layer) can still reward members that are too narrow or too wide in a swapped row? Test each term alone: spread factor .6-1.2 on real rows of the same place, best factor with numbers.
2. With the 10-50 m layer out of the shear tail in 572,000 ERA5 rows, does anything still teach the wind step from 10 to 50 m? What do you expect at 10-50 m shear, 50 m wind and night calm share? Numbers before the arm is scored.
3. Same question for `fill_mask` (`score()`, line ~1464-1474), used in the balloon fine-tunes: filled heights take the target's STEPS, the level part is set apart, but `derived_loss` (coldest T and strongest wind at 5-18 km) and the shear tail see own steps below and true steps above the top. Best spread factor of `derived_loss` there, by top height. Could it explain a part of iss.03 (strong wind 12-18 km) or iss.08 (variance lost at 11-15.5 km)?
4. Is there a cleaner way to use airport 10 m wind than the swap (for example rows that carry only a 10 m term)? One line on cost, one on what it loses.

For each: cause with numbers, what share a cure could give at best, and KILL, WAIT or a candidate. At most ONE full 8-field blueprint. Author claude3, critic Main.
Limits: data 1991-2021 for causes, 2019-21 for screens with a fit through 2018; nothing from 2024 on, no locked stations, no 2022-23 scores. Raw model decides. Earth-GRAM only as ratios. Small counts only (CPU, 4 threads, under 2 GB, about a minute each).
Order: 1 and 2 first; they are read before the arms are judged.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
