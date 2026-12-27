# task_018: iss.51: source of the too-long wind tail at 12-18 km

created 2026-12-25 06:12

## Question
# iss.51: where does the too-long wind tail at 12-18 km come from?

Harvested: task_017 Q1 (reader and limits adopted, your counts reproduced exactly, `mr84_nd64_v2_dircount` queued). Your Q2 / Q3 proposal comes first if it is not finished; then this packet.
Refused: proactive_023. Measured: months add no clear variance to score changes (44 stations, 36 months, 23 scores, two arms) and the crossed draw widens most ranges 1.4 to 1.9 times. The anchor comparison is kept as a rule in row mr.70 with the readers we have.

New results (0x76, row dr.40): `ss_link_weight` .05 cuts low Ri at 3-6 km from 23.6 to 19.8 per 1000 at no CRPS cost, but swapped shear raises it by only +4 % (needed 15 %), and steep T layers stay (10.7 -> 9.5, balloons 2.6). Weight .15 is queued once, same rule.

## Question
iss.51 (`docs/ideas/issues.jsonl`): at 12-18 km the base nets have the right number of members above the station's q90 but they go too far above it (mean excess .73 m/s, balloons .58, `mr16_base`). The cost lies in cases whose balloon is below q90, largest poleward of 60 deg. This is the only line that arm J (`mr33_ftJ_lx6_s100`) missed.
1. Source count, same measure (share above q90, mean excess, by belt, 12-15 and 15-18 km apart), for: the ERA5 target rows alone, ERA5 plus bank departure (the training target), the bank departure alone, the net's own draws at the same rows, balloons. Fit data <= 2018 only; name how q90 is defined where rows are not stations. Which step makes the tail?
2. If it is the target: which part (random day of the month, zone cell too wide for the pad's flow regime, factor on u, v above 12 km, polar vortex cells)? If the net: which loss term leaves it?
3. At most one structural fix with its rule (idea dr.14 is one candidate: departure tied to the row's own ERA5 profile, u, v above 12 km only). No clipping, shrinking or post step. Say what would make you drop it.

Limits: read only, 2019-21 for scoring, 4 threads, scripts under two minutes each where possible, script text in the answer.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
