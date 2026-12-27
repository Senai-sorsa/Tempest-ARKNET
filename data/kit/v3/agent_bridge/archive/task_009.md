# task_009: Audit: height-frame fault iss.45, splice, arms B C D; design wind-T pairing

created 2026-12-25 00:45

## Question
# Audit: height-frame fault (iss.45), splice finding, arms B, C and D; then a design for wind-T pairing

Read first: rows dr.40, s1.145, mr.33 of docs/plans/V3_SPRINT_PLAN.md (parts 0x67, 0x68, 0x69), iss.45 in docs/ideas/issues.jsonl.
Limits: data through 2021 only, no holdout stations, CPU 4 threads, no writes outside your bridge folder. Give numbers with ranges, and say what you did not check.

## 1. Height-frame fault: attack it
Claim: balloon heights count from the station, but the rows, the inputs (elev_site = elev_grid) and the net's output count from the grid orography, and GlobalAtmosphere.sample(elevation=) then moves the samples to the station. So a station-frame T target is shifted twice (5 K/km x (orography - station), Tenerife +4.5 K).
Fix: scripts/global/frame_departure.py, T only. New files: data/train/rebuild_balloon_ft_Tgrid*.npz.
a. Is the claim right in code (build_balloon_ft.py, tempest/output/site_shift.py, global_atmosphere.py sample, rebuild_bench.py cmd_model)? Any error in frame_departure.py: sign, levels under the station, fade above the balloon top, the .001 K test for "no departure"?
b. After the fix the slope is -.8 K/km [-1.2, -.4] at 1-12 km, not 0. Why? Stations left at -3 to -4 K: (15.00, -92.25), (31.50, 77.00), (29.75, 91.25). Is it a wrong station elevation, a wrong grid point, or a moved station?
c. u, v, RH: same fault? Regress station-mean u, v departures and the shear below 3 km on (orography - station), and split the present net's error (b5_mr16_s100, 2019-21) by that difference. AUD-E2 (u, v in the grid frame) failed on an older net and nobody knows why: site_shift "reindex" may treat wind differently from T. Which target frame is right for wind, given what the shift does?
d. RH: its dew-point target follows the balloon T of the station frame. Does it matter?
e. The random-T departure bank (depart_bank_le2018*.npz, siteT10) in arm C and in the reference: are its T departures in station heights, and if so how much false T spread do they add at steep and flat sites? This could change what mr33_siteT10_lw3 has learned.

## 2. Splice finding and arms C, D (audit owed)
Claim: anchoring T above 11 km to the init net's own draw gives the target a T link of +.17 to +.27 within 30 deg, whatever the init. C and D anchor u, v only. Attack rule, forecast and confounds: what could make C or D pass or fail for a reason other than the splice? D changes three things against mr33_ft_s100.

## 3. Arm B
B (dr40_ownTraw_nw_s100, training) still has the frame fault. My rule: low Ri 3-6 km down 25 % or more and no wind or shear guard missed -> run again on the grid-frame T; else close own T for low Ri. Is that fair? Does the frame fault itself change low Ri?

## 4. Design: how does the net get the N2-S2 pairing?
Balloons have a rank correlation of N2 and S2 of .21-.26, nets .02-.05, targets .09-.18. Data alone moved low Ri by 15 %. Give 1 or 2 mechanisms, each with the full 8-field blueprint (docs/plans/INNOVATION_PLAYBOOK.md), a 2-minute toy check with result, and the cheapest test that could prove it wrong. No post-hoc patch. Check docs/ideas/ideas.jsonl and slop_graveyard.jsonl first.

Order: 1a, 1e, 1c first; they decide arms that run tonight.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
