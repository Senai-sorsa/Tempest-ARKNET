# task_096: Blueprint: last step of the launch-day update without a net (mr.50)

created 2026-12-26 23:53

## Question
# Blueprint: last step of the launch-day update without a net (mr.50, after `mr50_sized_s51`)

`mr50_sized_s51` (record 0x105; 1000 pairs per block, 2019-21, fit to 2018) is better than dr.31 / dr.32 in 22 of 24 cells, worse in none, and still fails its rule on three points:
- cover at 6 h: .879 (balloon only) and .877 (lowest 3 km, served); limit .88-.92. 12 h and 24 h pass (.885-.888), all in the lower half.
- 24 h, balloon only: v -.6 % [-1.7, +.6], not clear.
The limits stay. These pairs (seeds 50 and 51) are used up: read them for diagnosis, never to choose a setting.

1. Why is cover below .90 at every lead? Split by height, variable and season, and test on the years to 2018 only: size law too small on average, wrong shape (tails, a normal draw where the left-over is not), or members that share an error. Name one cause with numbers.
2. Why does v at 24 h gain nothing for balloon only, while u and T do and the 3 km case gains 5.4 %?
3. If one structural cure follows from the fit years, write one 8-field Blueprint: coefficients from the fit years, no factor tuned on 2019-21, no plain inflation to reach .88 (that would hide, not fix). Say what u, v, T and the wind change lose by it.
4. Rule: the same limits on fresh pairs. Say how many unused launches 2019-21 still holds, how `scripts/global/v3_mr50_launch.py` would refuse the launches of seeds 50 and 51, and the chance of passing by luck now that this is the third look at these years.
5. If no cure follows from the fit years, say "closed" and what dr.31 / dr.32 can take over from it, if anything.

Do task_094 before this one: the GPU has nothing else.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
