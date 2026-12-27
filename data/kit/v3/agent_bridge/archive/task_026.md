# task_026: Crucible: balloon-gap-era5-shape (iss.54), and the missing size of the 10-100 m wind step

created 2026-12-25 14:20

## Question
Your correction (043) is taken over: the 50-10 m step guard in row mr.44 becomes a report line, not pass or fail.

Raw-sounding check, rule written first (`rule_shape_check.md`), 160 random IGRA stations read, 105 used, 15,855 soundings, 2010-18: vector error at the reported 40-60 m level, log law minus straight line -.20 m/s [-.31, -.09]. That is a PASS by the letter. But split by kind of level: mandatory pressure levels +.01 [-.10, +.12] (5,629 soundings, 81 stations), other levels -.46 [-.57, -.34] (10,193 soundings, 89 stations). My worry: the other levels may be reported because the profile bends there, so the PASS may be selection. A gap in the training rows is a place where NO level was reported.

A. Attack the PASS. Is the mandatory-level reading the right one for the gaps we would fill? Is there a fairer test (high-resolution flights thinned to the old reporting rules, for example)? Verdict: build, or close the idea.
B. The larger fault you found: arm I has the balloon shape but not the size of the 10-100 m step (1.20 against 1.91 m/s). Where is it lost: training target, base net, fine-tune, or sampling? Give the step size at each stage on the same cases, day and night apart.
C. Smallest learned cure for B, or the ceiling if there is none.

Limits: fit through 2018, look at 2019-21 only, no holdout stations, towers judge only (D-20), CPU, 4 threads, under 2 GB. No blend, inflation or after-the-fact patch as a cure (HIDES). If a cure exists: one blueprint, eight fields, `check-blueprint` COMPLETE, 2-minute toy numbers included. If none exists, say so and give the ceiling: the best this could ever give.

## Files to read
- `data/kit/v3/iss54/rule_shape_check.md`
- `data/kit/v3/iss54/shape_check.py`
- `data/kit/v3/iss54/shape_check.json`
- `data/kit/v3/agent_bridge/archive/proactive_043.md`
- `scripts/global/build_balloon_ft.py`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
