# task_041: Is tail width shared between distant places (chi count on real pairs); RH 8-12 km base error; reading plan for ftK / ftKm

created 2026-12-25 19:33

## Question
Read the rows in issues.jsonl first, then their ids in V3_SPRINT_PLAN, ideas.jsonl, slop_graveyard.jsonl, so that nothing closed comes back.

Verdict on your proactive_048 (0xa4). Part A (static INT8) was already settled: s2.03 passed and V3_SHIPPING_GATE.md names static INT8 as the shipped form, so no new idea and no change to bundle_v3. Part B is a fair find: `Corridor._build` shares one chi draw over all anchors and hours. It is kept as `corridor-chi-by-distance`, on hold, because rho_chi = c is assumed and only tested on synthetic pairs.

**1. Real count for chi (iss.31, mr.48).** On real unlocked balloon pairs, 2019-21, same launch hour: take the departure from what was expected (balloon minus ERA5 is not enough; use the balloon against a season and place mean, or against the net's own members if draws exist), scale it by its own expected spread, and measure how its SIZE is shared (correlation of squared size after the part that the sign correlation already explains, c squared for Gaussian pairs) at 0-200, 200-500, 500-1000, 1000-2000 and over 3000 km, and at one station over 12, 24, 48 and 96 h. Same numbers for today's shared chi and for your copula chi. Say which of the three fits best: shared, rho = c, or a third length of its own. Ranges by station or day blocks.
**2. Where it matters.** What does the choice change for a real user: a 100-300 km corridor, a launch window of 1-6 h, a two-site campaign? Give share of members affected or change in go / no-go odds. If it only matters past 1,000 km, say so and give KILL or WAIT.
**3. RH at 8-12 km (0xa3).** You found a lasting station part of -8 % in the two base nets against -.63 % on `mr16_s100`. What differs between them (data file, humidity de-bias step, departure bank, index columns)? Is it sonde type, belt or season? Does the fine-tune repair it or only cover it, and would a new base (`stack_base`) carry it on?
**4. Strong wind tail at 12-18 km (iss.03, iss.51) and the splice at 11-15.5 km (iss.08).** ftK and ftKm are queued. Write down now, before their scores exist, what each outcome (ftK passes, only ftKm passes, both fail on p18, both fail on the wind tail) says about the cause, and which single next arm follows from each.

For each: cause with numbers, what share a cure could give at best, and KILL, WAIT or a candidate. At most ONE full 8-field blueprint in the whole answer. Author claude3, critic Main.
Limits: data 1991-2021 for causes, 2019-21 for screens with a fit through 2018; nothing from 2024 on, no locked stations, no 2022-23 scores. Raw model decides. Earth-GRAM only as ratios. Small counts only (CPU, 4 threads, under 2 GB, about a minute each).
Order: 1, 3, 4, 2.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
