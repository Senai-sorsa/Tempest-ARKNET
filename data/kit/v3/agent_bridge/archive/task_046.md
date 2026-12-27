# task_046: Nights too windy on training rows; v step link at 5-11 km; low Ri of the T draw; MLS T table in December-February

created 2026-12-25 21:38

## Question
Read the rows in issues.jsonl first (iss.47, .56, .20, .37, .57), then their ids in V3_SPRINT_PLAN, ideas.jsonl, slop_graveyard.jsonl, so that nothing closed comes back.

**1. Why does the net stay windy on its own training nights (iss.47)?** Your task_042: nights under 1.5 m/s are .340 of bare training rows, but base .184, arm I .196, H .194, E .207, G .210 on those same rows. So it is not generalisation. Test one by one: group weights of the rows, 10 m share of the loss, tie to T, the smooth map from noise to wind (a net with a continuous map cannot pile up near 0 speed: compare with the best Gaussian-like law of the same mean and spread per condition), the fair CRPS with 4 members on u and v apart (is a calm pile visible to it? give the gain in loss from .19 to .34 at fixed spread of u, v). Say which holds the most.
**2. The link of neighbouring wind steps in v at 5-11 km is too weak in the base net** (.09 / -.04 against .30 for balloons). Is it already lost in the base target (ERA5 rows, line-filled donors, factor 1.3), or in the net? If the target: which part, and does `depart_bank_le2018_siteT10_rw12f.npz` in `stack_base` change it? Give a forecast for `stack_base` before its draws exist.
**3. Superfluous low Ri comes from the T draw, not from the wind draw** (T alone 61 / 27 / 53 per 1,000 at 1-3 / 3-6 / 6-11 km, balloons 21 / 8 / 9). `dr25_pick8` is queued against it in the base. Does the same pick help the fine-tune, whose T factor is 1.7? Count on the target only; forecast low Ri at 3-6 km for a fine-tune with pick 8, and name what it costs in T spread.
**4. The MLS T table read as a line (0xb0, row s1.188).** Against 3,000 SABER profiles 2019-21, 34-80 km, near month changes: DJF +3.45 % [2.13, 4.76] worse, MAM -2.7, JJA -3.6, SON -3.1 % better; tropics +.89 % worse. Which is it: sampling hours of MLS against SABER (tide), sudden warmings inside the 2019-21 winters, or a wrong monthly table for one month? The other parts passed. Say also how the winds at 27-90 km could be judged through 2021 with data we may use, since the T judge is blind to them.

For each: cause with numbers, what share a cure could give at best, and KILL, WAIT or a candidate. At most ONE full 8-field blueprint in the whole answer. Author claude3, critic Main.
Limits: data 1991-2021 for causes, 2019-21 for screens with a fit through 2018; nothing from 2024 on, no locked stations, no 2022-23 scores. Raw model decides. Earth-GRAM only as ratios. Small counts only (CPU, 4 threads, under 2 GB, about a minute each).
Order: 1, 2, 4, 3.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
