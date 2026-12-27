# task_042: Why the balloon fine-tune adds wind roughness at 1-11 km; what is left of the calm nights

created 2026-12-25 20:21

## Question
Read the rows in issues.jsonl first (iss.08, .12, .16, .18, .21, .47, .56), then their ids in V3_SPRINT_PLAN, ideas.jsonl, slop_graveyard.jsonl, so that nothing closed comes back.

Verdict on your task_037 and task_038 (0xa7, 0xa8). Your side finding in 037 holds: Main counted it again on the b5 cases. Member over balloon variance of the wind step at 1-5 / 5-11 / 11-15.5 / 15.5-18 km: base u 1.012 / 1.022 / .944 / .809, v .978 / 1.074 / 1.011 / .816; arm I seed 100 u 1.223 / 1.113 / 1.119 / .823, v 1.214 / 1.127 / 1.163 / .804; seed 200 the same within .01. The theta-layer law of 038 passed the Crucible with three changes and is being built.

**1. Why does the balloon fine-tune make the wind too rough at 1-11 km?** The base is right (1.01) and the fine-tune takes it to 1.22 on both seeds. Name the cause with counts, not by reasoning alone. Candidates to separate: (a) the fine-tune TARGETS themselves are rougher than the b5 balloons (report spacing, wind rounding, interpolation, repeated levels, filled rows): compare the step variance of the targets with b5 truth by year and by belt; (b) the departure draw is added on top of targets that already hold the balloon's own departure; (c) the anchor to the base above 11 km; (d) the layer and shear-tail losses; (e) more spread for a given condition than the balloons have, against more spread of the condition itself: split the member variance into the two parts. Nets for the comparison: `mr33_siteT10_lw3`, `mr33_ftI_noix_lr1_s100` and `_s200`, `mr33_ftE_lw3_s100`, `mr33_ftJ_lx6_s100`.
**2. Is it real fine structure or noise?** Same split by step length: 150-250 m, 500 m, 1 km, 2 km layers. If the surplus lies only in single steps it is noise; if it holds at 1-2 km it is a spread error. Give also the correlation between neighbouring steps, members against balloons.
**3. Cost and cure.** What does it cost a rocket flight (wind shear over 100-500 m, share of layers with Ri < .25)? Would the cure be in the data, in the draw, or in a loss? A smoothing step or a scale after sampling is refused as HIDES.
**4. Calm nights in the lowest 200 m (iss.47, iss.21).** The direction-cell departure of 034 is the only cure in hand, with an upper limit near -4 % at 10 m. What part of the missing calm share (net .23, reports .39) is left after it, and is there one mechanism for that rest which is not in the graveyard and is not an architecture change (those wait for the user's brief)?

For each: cause with numbers, what share a cure could give at best, and KILL, WAIT or a candidate. At most ONE full 8-field blueprint in the whole answer. Author claude3, critic Main.
Limits: data 1991-2021 for causes, 2019-21 for screens with a fit through 2018; nothing from 2024 on, no locked stations, no 2022-23 scores. Raw model decides. Earth-GRAM only as ratios. Small counts only (CPU, 4 threads, under 2 GB, about a minute each).
Order: 1, 2, 3, 4. After 040 and 041.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
