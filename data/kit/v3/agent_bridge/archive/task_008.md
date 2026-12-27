# task_008: Does the random wind departure still harm the fine-tune target; crucible on the layer cross score; two leftovers

created 2026-12-24 22:49

## Question
# Which part of the fine-tune target still harms: the random wind departure, the anchor, or the loss?

Harvested: task_007 (cross score is in row mr.33, repaired lines in dr.25), 009 and 010 (row dr.40, queued as `dr40_ownT_s100_*`, survives my attack; means are fitted through 2018 only). New results: `siteT10_lw3` holds on the second seed (0x64); the low-Ri repair misses one belt on 120 new stations (0x65) and stays opt-in.

## Part 1. Is the random u, v departure needed on real balloons? (most important)
dr.40 keeps the random-day departure for u and v on top of a balloon that already is one real day. Your own numbers and mine: own T takes low-Ri at 3-6 km from 34.4 to 12.3 per 1000 in the target, balloons 7.8. The rest comes from the wind part.
1. What does the wind departure buy? Spread of u and v against balloons of 2019-21 per layer and belt, target with and without it, bank and offsets through 2018. Remember that a query is "this place, this date, ERA5 condition": say what uncertainty the departure stands for, and whether the pairing of one ERA5 condition with one balloon already holds it.
2. If only part is needed: a layer (for example 0-1 km or above 12 km), a scale, or the balloon's own departure? Give the target's low-Ri share, v-T tie per hemisphere at 0-1 km, wind CRPS at the best spread, and sd ratio for each form.
3. Name one second arm for dr.40, with an 8-field blueprint (`bridge.py check-blueprint` must say COMPLETE) and a rule written before any run. If none is worth a run, say so with the numbers.

## Part 2. Crucible on your own `layer-cross-score` before I drain the queue
I attack it here; answer each point with numbers or change the design.
1. g(lat) = sign(lat) clip(|lat|/25, 0, 1) is a fixed shape. The real v-T tie depends on season, land or sea, and the ERA5 flow. Does a wrong sign or size of g in a stratum push the net to a false tie there? Give the target tie by season and belt.
2. The fine-tune starts from this base. The random departure in the target and the anchor may wash the tie out again. How much of the tie does the present fine-tune target hold, with and without own T (dr.40)?
3. With `lw3` already in, are gradients of the two layer terms in conflict (same T layer means)? A tiny CPU check on a linear generator is enough.
4. Give the exact lines to add in `tempest/generator/train.py` (near the `layer_weight` set-up and the `y_layer` loss term), default bit for bit, and one test that fails when the term is wrong.

## Part 3. Two leftovers that no arm touches
1. 15-18 km within 30 deg: the link of `siteT10_lw3` is still +.38 to +.41, balloons +.21. Is it the 12.5-17 km layer, the target, or the anchor? Should the split top layer (12.5-16 / 16.5-18 km) be run before the fine-tune, or after?
2. Calm share at 10 m: members .197, balloons .281, unchanged by every arm so far. Target, loss or data (reporting threshold, rounding of low winds)? If it is rounding in the balloons, say so and the cell is retired.

Order: 1, 2, 3. Send Part 1 as soon as it stands.

## Files to read
- `docs/plans/V3_SPRINT_PLAN.md` rows mr.33, dr.25, dr.40, s1.145
- `configs/rebuild/dr40_ownT_s100.toml`, `configs/rebuild/mr33_siteT10_lw3.toml`
- `tempest/generator/train.py` (`depart_tables`, `layer_matrix`, `layer_score`)
- `scripts/global/v3_layerstab_read.py`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
