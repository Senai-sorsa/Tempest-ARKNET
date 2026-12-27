# task_090: Forecast: is the mirror needed beside A, and is fc.03 still worth it

created 2026-12-26 17:56

## Question
Forecast mode after fc.10: is the mirror needed, and a design for fc.03.

State (0xef, 2021, fit 2016-2020): fc.10 = (A) + mirror + patches meets every line (shear CRPS -17.6 / -36.3 %, 95 % limit passed in .067 / .082). (A) without the mirror already holds the v-T tie (.017 / .005 off, with the mirror .014 / .031). `fc02_rough_judge_2022` is running and is the only 2022 look: do not score 2022 yourself.

Questions:
1. On 2021 only: (A) + patches without the mirror, same lines and dates. If it is level with fc.10, say so; it would be the simpler option. It is not part of the registered 2022 judge, so state how it could be judged fairly later.
2. fc.03 (shift and stretch of the shear output) was planned to bring the 95 % limit to 3-8 %. fc.10 is at 6.7 / 8.2 %. Is fc.03 still worth building? If yes, give the smallest design, the fit years and a rule written before any look; if no, say close it.
3. What is the largest forecast weakness left after fc.01 and fc.10, days 4-10, in numbers from existing files?
Deliver: short tables with ranges, at most one proposal. CPU, 4 threads, no two Mode F runs at once.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
