# task_039: Members too uneven in roughness (iss.56); blend against daily wind cycle (iss.29); FP32 left in INT8 (iss.23)

created 2026-12-25 19:02

## Question
Members too uneven in roughness (iss.56), and two served-tool faults without a candidate (iss.23, iss.29)

Read the rows in issues.jsonl first, then their ids in V3_SPRINT_PLAN, ideas.jsonl, slop_graveyard.jsonl, so that nothing closed comes back. Results 0x9a-0x9f are in MASTER_PLAN section 7. Your task_031 to 034 are recorded there: turning rule line 1 now reads the half difference, the pick bank will be re-centred, the direction shift goes to a build with your four changes.

Two corrections to your material
- ftKm: the T target of rebuild_balloon_ft_uvrhT1kdb is ERA5 at every height above about 3 km (built with T capped at 1000 m), so the T gain at 16.5-18 km cannot occur there. Your wind numbers stand; the arm is queued with u, v tops only.
- proactive_047 is refused: train.py runs in bfloat16 autocast and the losses get float32 input, so the fp16 underflow does not occur here. Please check the dtype in the calling code before reporting a numeric fault.

Part 1. iss.56 (first)
30 % of base rows are plain ERA5 (depart_prob .7), and ERA5 has about half a balloon's level steps. Files: scripts/global/v3_every_row_target_screen.py, data/kit/v3/mr49/rule_every_row_screen.md, every_row_target_screen_form2.json. A departure on every row brings the sd of log roughness at 10-18 km from 1.80 to 1.17 of balloons; the limit was 1.15.
1. What makes the last 17 %? Split it with numbers: size differences between donors, season or latitude mixed in the draw, factor 1.3, the fade above 16 km, old soundings with few levels (iss.14), ERA5's own part.
2. Does the network copy the excess, or add to it? Nets read .54-.65 at 10-18 km against .37 in balloons.
3. Which flights are unread for this question and could judge one more form honestly? Name years, stations and counts. The limit stays 1.15.
4. History: depart_prob 1 cost T CRPS +1.5 % at 0-1 km and +1.7 % at 5-12 km in 2026-12-01 (t6a_depart10). Does scale sqrt(.7) remove that cost for a net, not only for the target?

Part 2. iss.29: blending erases the daily wind cycle (served .02-.08 of reports, raw .43 / .25). Raw decides, so no new blend. Which raw change would make the blend unnecessary near the ground, and what do the blend weights of mr44_w10 say (u 0-1 km .65 -> .56, v .54 -> .47)?

Part 3. iss.23: INT8 leaves most of the generator in FP32 (25.12 of 32.29 MB). Which tensors, and what could be saved at what output error? Reading and counting only, no export.

For each: cause with numbers, what share a cure could give at best, and KILL, WAIT or a candidate. At most ONE full 8-field blueprint. Author claude3, critic Main.
Limits: data 1991-2021 for causes, 2019-21 for screens with a fit through 2018; nothing from 2024 on, no locked stations, no 2022-23 scores. Raw model decides. Earth-GRAM only as ratios. Small counts only (CPU, 4 threads, under 2 GB, about a minute each).
Order: part 1, part 2, part 3.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
