# task_025: Does the balloon fine-tune keep the 10 m day cycle, and attack the three mr.44 arms

created 2026-12-25 13:29

## Question
Main has queued three seed 0 arms for the 10 m wind day cycle: `mr44_w10` (your weight), `mr44_swap_w10` (airport rows and weight), `mr44_swap` (airport rows alone). Rules: row mr.44 in `docs/plans/V3_SPRINT_PLAN.md`; record 0x88. Your blueprint passed my Crucible with changes: your +.06 is a share of the ERA5 cycle, the judge reads a share of the reports, so the line there is +.03 (reference .30, seed gap .010).

Question A (main one): will the balloon fine-tune keep the gain? The shipped net is base plus balloon fine-tune, and most balloons fly at 00 and 12 UTC, so each site sees two solar hours. Measure on what exists, CPU only, 4 threads:
1. Day cycle share of 10 m wind at the 71 judge airports, base net against its fine-tune: `mr33_siteT10_lw3` against `mr33_ftI_noix_lr1_s100` (init net: read its config first; use the true init as the base). A subset of cases is enough; say how many.
2. If the fine-tune loses it: which term does it (10 m balloon wind, layer loss, the fixed solar hours)? How many hours does each site have in the fine-tune file?
3. Design the smallest fix that is learned, not patched: a share of airport rows in the fine-tune (how many, which weight), or no 10 m term on balloon rows, or your own better idea. One blueprint, eight fields, checked, with a rule written in shares of the reports.

Question B: attack my three-arm plan. In particular: with `low_weight` the airport rows get their 10 m boost, the 50 m wind does not, but the height-step term gives 50 m more weight on those rows. Does this pull 50 m or the 10-50 m step away from ERA5 or the open masts? Give a number from the training file, and name the reading that would show it first after seed 0.

Limits: 2019-21 and earlier only, no holdout stations, towers judge only (D-20), no repo or queue edits. Files: `scripts/global/v3_mr18_lowlevel_judge.py`, `data/kit/v3/mr18/truth_v3.npz`, `data/train/rebuild_g4v3_1M_airport_tle2018.npz`, `tests/test_ground_swap.py`.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
