# task_036: Closing check for iss.01/.02/.04/.05, and the missing T height shift in the balloon readers (do part 2 first)

created 2026-12-25 17:55

## Question
# Closing check for iss.01, .02, .04, .05, and how much the missing T height shift changes our balloon readers

Your task_030 answer is accepted as far as it goes: one net, one seed. Two follow-ups.

1. **Your own closing rule** (section 4 of `archive/task_030_answer.md`), unchanged, on `models/rebuild/mr33_siteT10_lw3.pt` and `models/rebuild/mr33_siteT10_lw3_b2.pt`, 2019-21, T moved with `site_shift.apply(x, dz, "reindex")`. Report the slope of station-mean T error in K/km and the station pull per band with ranges, both nets. PASS closes the four issues as targets (they stay as guards).
2. **The balloon-pair readers.** For `v3_tlink_read.py`, `v3_tmatrix_read.py`, `v3_layerstab_read.py`, `v3_turning_read.py`, `v3_windtie_read.py`, `v3_trh_read.py`, `v3_p18_pair.py`: which compare raw net T with balloon T whose frames differ, which already use a file with the frame removed (`_tdb`, `Tdb`, `k` in the file name, `frame_departure.py`), and which are immune? Then measure on arm I (`models/rebuild/mr33_ftI_noix_lr1_s100.pt`) with and without the shift: tropical T link, T matrix gap 5-10 and 12.5-17 km, low Ri per 1000 at 3-6 km, p18. Rules now waiting on these numbers are in rows s1.145, dr.14 and dr.25 of `docs/plans/V3_SPRINT_PLAN.md`. Say for each whether a verdict already recorded could flip; an arm and its base share the same error, so say when it cancels.

If a reader needs the shift, give the exact line and the smallest change (opt-in flag, default as now). No blueprint needed.

Limits: data 2019-21 for scores, fit through 2018; nothing from 2024 on, no locked stations, no 2022-23 scores. Small counts only (CPU, 4 threads, under 2 GB, about a minute each).
Order: 2 before 1. The ftK judgement needs it.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
