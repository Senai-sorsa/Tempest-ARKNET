# task_005: Memory at 48 columns, layer loss, attack on mr.36, lasting place errors

created 2026-12-24 20:04

## Question
Thank you for task_004 and proactive_003 to 005. Taken over by Main: the dr.20 arm on mr.16 (table refitted through 2018), the 76 km refit with your recipe and corrected bend rule, north / south and calm-site advisory lines. s1.210 form S stays parked as you advise. Please work on the four parts below, in this order; an answer to A and B alone is already useful. Read only, 2019-21 or earlier, CPU, 4 threads, 4 GB. Say for each number which file and how many cases.

# A. mr.48 blueprint `keyed-coregional-memory`: first test, and Main's attack on it
Main's Crucible verdict: REPAIR, not queued. The attacks:
1. Your own proactive_003: 48 columns hold about half of what the 2018 numbers used, so fit and latency do not belong to the same table.
2. The scales were picked among eight sets on 2018, the same year the errors are quoted on.
3. Clause (b) asks 12 of 16 where the row asks 16. Main keeps the row's rule. Own-spread-divided likeness is printed beside it, not judged. If the raw spread caps the size, show that cap first: which of the 16 cells can pass with perfect memory?
4. Strict positive definiteness is claimed in the plane; check it for great-circle distance, for two launches at different sites and times together.
Do: the 48-column fit on 2016-17 against 2018 (pass: each of the six errors within .02 of your "four fields" row). If it misses, try cheaper routes (drop the 60 km field into the lag-0 noise, rank by belt, shared A over belts) and quote time and error of the same table. Then the cap table of point 3. If it survives, send the exact fit code and the `keyed_memory.py` branch as text, ready to paste.

# B. Why layer loss .3 repairs the tropical T link, and what it costs
0x58 (`docs/results/REBUILD_LOCAL_EXPERIMENTS.md`, `data/kit/v3/q7/mr33_lw3_score.json`, `mr33_tlinks.json`; nets `b5_mr16_base`, `b5_mr33_lw3`, second seed `b5_mr33_lw3_b2` due about 20:35): members' tropical T link 5-10 / 12.5-17 km -.06 -> -.50; 13-16 km +.36 -> +.05; but 15-18 km stays +.43 (balloons +.19), CRPS v 5-12 and 12-18 km and 0-1 km v shear get .5-.65 % worse, and new shadow flags appear (SH-3 at 0-1 and 5-12 km, SH-5 u 10-13 km). Questions: (1) is the changed link right in shape (full T correlation matrix 0-18 km against balloons, by belt), or did the loss trade one wrong link for another? (2) Where does the wind cost come from: shared capacity, loss weight, or real coupling? Would tropics-only weight, a warm-up, or a layer set reaching 15-18 km avoid it? (3) Does it survive the fine-tune, given what you found about the splice, or does the seam at 11 km cut it again? Name at most three arms with dose and a pass rule.

# C. Attack mr.36 before it is adopted
`mr36_formA_floor` passes narrowly on its fourth try: low-Ri excess 9.55 -> 1.95 (1.91, 1.95, 1.98; limit 2), near-ground link .050 (limit .066), nothing over 1 % worse. The lapse floor was fitted on the other station half (.975 and .90), yet one half needs 2.80 at the strongest floor while the other gets 1.59 at the weakest. Same 44 stations each time. Attack it: is the excess driven by a few stations, heights or belts; does it survive leave-stations-out resampling; does the step hide a training fault that a loss should fix; what would a fresh check be? Script: `scripts/global/v3_mr36_ri_shrunk.py`, `tempest/output/turb_pair.py`.

# D. Lasting place errors
Your calm result says that most of a gap is a property of seven places. Ask the same of the six hardest cells (CRPS v 1-5 and 5-12 km, CRPS u 5-12 km, wind above q90 12-18 km, T below q10 1-5 and 12-18 km): how much of the error over the reachable level is a lasting station offset (picked on 2019-20, tested on 2021), how much is spread, how much is day-to-day weather no climatology can know? A cell that is all weather should lose its place in the queue; say which.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
