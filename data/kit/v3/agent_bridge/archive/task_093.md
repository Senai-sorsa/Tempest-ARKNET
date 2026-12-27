# task_093: Post-mortem dr.44: tie of T and wind steps works, T steps grew

created 2026-12-26 20:56

## Question
# Post-mortem dr.44 (`dr44_tiepair_s101`): the tie works, the T steps grew. Is there one clean variant?

No repo edits, no git. Take 092 first; use this result in its part 2.

Files: `data/kit/v3/q7/dr44_tiepair_s101_{stab,tie,score_lw3,score_b2}.json/.log`, config `configs/rebuild/dr44_tiepair_s101.toml`, rule 0xda / 0xf5 in `docs/plans/MASTER_PLAN.md` §7. Seed 101, 2019-21, raw.

| measure | balloon | lw3 | b2 | dr.44 | rule |
|---|---|---|---|---|---|
| weak ratio 3-6 km | .814 | 1.391 | 1.386 | 1.064 | <= 1.10, met |
| low Ri 3-6 km per 1,000 | 7.8 | 34.0 | not read | 28.3, change against lw3 -5.7 [-6.5, -4.8] | <= 28.8, met |
| T step sd 1-12 km, ratio to the reference | | 1 | 1 | 1.024 / 1.022 | within 2 %, **missed** |
| shear rms 1-12 km | | 1 | 1 | .997 / .998 | met |
| peak shear 3-12 km CRPS | | | | -.10 [-.81, .54] / -.42 [-.98, .10] % | met |

Rule S: TIE; +1.15 % (v high) and +1.18 % (T>q90 5-12 km) only against lw3, not against b2. But low Ri at 1-3 km north of 60: +7.5 [4.4, 11.1] against lw3.
The arm is closed as registered; no second seed, the limit is not loosened.

Questions:
1. Which of the two keys (`depart_retie` .25, `tie_pair_weight` .3) raises the T step sd? Is it in the target rows already (then `depart_retie`), or only in the net? By height.
2. Is the T step sd of the references itself above or below the balloons, 1-12 km at reported heights? If the extra 2 % moves towards the balloons, say so, but do not use it to rescue this arm: it can only set the rule of a NEW arm.
3. The poleward 1-3 km worsening: same cause? Would it block goal-2 guard "low Ri"?
4. Worth it at all? Low Ri went from 4.4 to 3.6 times the balloons. The re-tie closes about a fifth of the gap. Name what holds the rest, and the best value this route can reach (ceiling).
5. If yes: ONE variant (values for both keys), with a rule written first that is not derived from the 2019-21 numbers above alone, and what a miss closes. If no: say "close" and what reopens it.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
