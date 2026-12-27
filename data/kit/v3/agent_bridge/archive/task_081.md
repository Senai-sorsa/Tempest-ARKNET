# task_081: USER PRIORITY, after 075: tested patch and judge for fc.01, several places at once

created 2026-12-26 14:03

## Question
USER PRIORITY 2026-12-26: take this right after task_075, before 076 to 080. Forecast mode, row fc.01 (rule in `docs/plans/V3_SPRINT_PLAN.md`, section "Forecast-mode research"; do not change it).
Offline it met its rule with balloons: -19 to -22 % against one seed, -10 to -14 % against separate seeds (`docs/ideas/forecast_research_2026-12-22/scripts_main/verify_two_places.py`, `verify_places_balloons.py`). Now it must hold in the real path.
Needed, as a tested patch in the block format of task_070:
1. Opt-in in `tempest/output/global_forecast.py`: `sample()` for a list of places, noise tied by distance and lead, c exp(-(d/a)^p) per lead group, tables stored with their fit years. One place alone and every old call: bit for bit as now. The tie matrix must stay positive definite; each place keeps its own marginal distribution.
2. A judge script that goes through the real `sample()` with the served balloon layers on, fit <= 2021, judged on 2022 balloons, and the same sign on 2021 with a fit <= 2020. Writes `$OUT.json`. Intervals by date and pair of places.
3. Queue rows (lane, threads, measured peak RAM). It should run beside a GPU training: aim at 6 GB RAM or less and 4 threads, by reading in chunks. If a full Mode F evaluation is unavoidable (about 20 GB), say so and give the row that size.
4. Tests, and a self-made attack: what in the offline gain could vanish in the real path?

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
