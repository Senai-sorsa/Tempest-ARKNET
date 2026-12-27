# task_082: USER PRIORITY, after fc.01: tested patch and judge for fc.02 with fc.06, one table

created 2026-12-26 14:03

## Question
USER PRIORITY 2026-12-26: take this right after the fc.01 packet, before 076 to 080. Forecast mode, rows fc.02 and fc.06, one correlation table (rules in `docs/plans/V3_SPRINT_PLAN.md`, section "Forecast-mode research"; do not change them).
Known: fc.02 (A) offline -16 % and -37 % on the largest 1 km shear, but the 95 % limit is still passed in 22 % of soundings (served 39 %, rule 10 %); (B) missed its first rule because of RH at 12-18 km. fc.06: the v-T tie is +.10 / +.22 / +.28 in reality and 0 as served; the mirror by hemisphere repairs it. Evidence: `docs/ideas/forecast_research_2026-12-22/scripts_main/verify_balloon_table_guard.py`, `verify_hemi_copula.py`, `math_signals.md` s6.
1. First, on the CPU: why does (A) still pass the limit in 22 %? Split it (missing roughness, too small spread, tails, place). If no version of fc.02 can reach 10 % without fc.03, say so with the number. The rule is not loosened; Main then decides on running fc.02 with fc.03 as a new registered row.
2. Tested opt-in patch in `tempest/output/global_forecast.py`: candidates A and B for u, v, T (RH as served) and the hemisphere mirror, each switchable alone, off = bit for bit as now, tables with their fit years.
3. Judge script through the real `sample()` with the served balloon layers on: fit <= 2021, judged on 2022 at stations not used in the fit; same sign on 2021 with a fit <= 2020; all lines of both rules; `$OUT.json`. Must not break the fc.01 patch (same file: build on it).
4. Queue rows with measured peak RAM, small enough to run beside a GPU training if possible (6 GB, 4 threads), and tests.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
