# task_043: Wind-temperature tie and southern turning the net does not learn; T 12-18 km after the fine-tune; floor of the strong-wind tail

created 2026-12-25 20:35

## Question
Read the rows in issues.jsonl first (iss.03, .09, .17, .20, .08), then their ids in V3_SPRINT_PLAN, ideas.jsonl, slop_graveyard.jsonl, so that nothing closed comes back.

Verdict on your task_040 (0xaa): accepted. Your code claims were checked in train.py and hold; your spread counts were not repeated. Predictions and the trigger for airport rows with 10 m only are registered in row mr.44, before any `_v2` score. `fill_mask` is closed as a cause of iss.03 and iss.08.

**1. Where does the wind-temperature tie get lost (iss.20)?** Balloons +.29, training targets +.32, base members +.10 (v 0-1 km against T 0-1 km, 25-90 deg). The target has it, the net does not learn it. Say with counts which it is: (a) the loss is blind to it (gain in the active losses when the tie goes from +.10 to +.29 at fixed marginals; use the method of your spread tests); (b) the net's noise input cannot carry it (rank or size of the noise shared between the v and T heads); (c) it is lost in the blend of regimes (the tie by zone, season and wind direction, within against between conditions). How much of it do `layer_cross_weight = .6` nets (`mr33_lx6_lw3`, `_b2`) get back at 0-1 km and at u 5-12 x T 1-5 km?
**2. Southern turning (iss.17): same cause as 1, or its own?** Balloons -.137 / +.165 north / south at 0-1 km, lx6_lw3 -.021 / +.042. Is the lost turning proportional to the lost v-T tie over zones and seeds? Give a falsifiable forecast, as half difference (S - N)/2, for `mr33_lx10_lw3`, whose draws do not exist yet.
**3. T at 12-18 km after the fine-tune (iss.09).** The fine-tune targets of `uvrhT1kdb` hold ERA5 T above about 3 km and the anchor of arm I covers u and v only. Compare `mr33_siteT10_lw3` with `mr33_ftI_noix_lr1_s100` / `_s200` on the b5 cases of 2019-21: split the CRPS change of T at 12-18 km into mean, spread and shape, per belt. Is it real harm, or inside the seed gap? If real: what would T in the anchor recover at best, and what would it cost the tropical T link (-.645 / -.643)?
**4. Strong wind above the 90th percentile at 12-18 km (iss.03).** With place, stations and `fill_mask` excluded: split the tail error into missing mean skill for the day (what no climatological draw can know), spread for the condition, and tail shape. If the first part is over 80 %, say so and give the floor, so that the issue can be parked with a number instead of staying open.

For each: cause with numbers, what share a cure could give at best, and KILL, WAIT or a candidate. At most ONE full 8-field blueprint in the whole answer. Author claude3, critic Main.
Limits: data 1991-2021 for causes, 2019-21 for screens with a fit through 2018; nothing from 2024 on, no locked stations, no 2022-23 scores. Raw model decides. Earth-GRAM only as ratios. Small counts only (CPU, 4 threads, under 2 GB, about a minute each).
Order: 1, 2, 4, 3. After 041 and 042.

## Files to read
- `docs/ideas/issues.jsonl`
- `tempest/generator/train.py`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
