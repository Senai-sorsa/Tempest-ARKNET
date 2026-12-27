# task_092: Post-mortem mr.50 and the next GPU wave

created 2026-12-26 20:07

## Question
# Post-mortem mr.50 (`mr50_launch` FAIL) and the next GPU wave

No repo edits, no git. Take 091 first.

## Part 1: mr.50 (iss.36)
Files: `data/kit/v3/q7/mr50_launch.log` and `.json`, screens `sl03v3_scale` / `sl03v3_covloss`, plan row mr.50 and its rule in §2.12.10. 2019-21, 1,000 pairs per lead, percent against dr.31 / dr.32 (negative = better).

| lead | given | u | v | T | largest wind change 0-5 km |
|---|---|---|---|---|---|
| 6 h | balloon only | -5.5 | -6.1 | -8.5 | +7.7 [3.5, 12.0] |
| 6 h | also lowest 3 km (scale) | +8.5 | +6.1 | +10.6 | +18.0 |
| 12 h | balloon only | -2.2 | -3.1 | -8.3 | +.1 |
| 12 h | also lowest 3 km (scale) | +3.5 | -1.7 | +3.9 | -8.2 |
| 24 h | balloon only | -.5 | -.8 | -3.4 | +.9 |
| 24 h | also lowest 3 km (scale) | +.5 | -6.3 | -3.5 | -7.5 |

Cover is repaired (.899-.901). Questions:
1. Why does the net lose at 6 h once the lowest 3 km are given? By height (0-3, 3-6, 6-18 km): does it fit the fresh levels less closely than the linear update, or does it spread them wrongly upwards? Was that input pattern in its training at all?
2. Where does the +7.7 % in the largest wind change at 6 h come from: members too smooth, too rough, or the widening factor?
3. Is one owner for the spread still possible? Compare the obvious candidate: linear update first, the net only for what is left. It must fix, not hide. If yes: Blueprint, screen on 2019-21, rule first. If no: say "close" and what would reopen it.

## Part 2: next GPU wave
After `dr44_tiepair_s101` (about 2 h) the GPU has nothing left. From open ideas and issues, name at most three trainings worth a GPU hour now, ranked, each with the weakness it treats, the evidence that it can move it, and a rule. Leave out noise forms for iss.58 (closed after your 089). If the honest answer is "the next bank rebuild with `depart-every-row` in it", specify that rebuild: contents, order, hours, and judge years that are still fresh for that idea. Note the seed veto D-01.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
