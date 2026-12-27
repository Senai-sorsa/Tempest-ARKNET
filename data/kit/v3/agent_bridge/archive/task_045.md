# task_045: Day swing of the 10 m wind missing even at trained airports; night inversions; 100 m swing

created 2026-12-25 21:38

## Question
Read the rows in issues.jsonl first (iss.21, .47, .54, .29), then their ids in V3_SPRINT_PLAN (row mr.44 with 0x86, 0x88, 0xaa, 0xae), ideas.jsonl, slop_graveyard.jsonl, so that nothing closed comes back.

Verdicts. **task_041:** accepted (0xad): iss.31 WAIT, new iss.57, your ftK / ftKm reading table is fixed before any score. **task_042:** accepted (0xaf): the count was repeated (step variance u 1-5 km 1.37 today, 1.09 at factor .4), `ft_wd4_s100` is queued with your rule.
**Result for you, `mr44_swap_w10_v2` seed 0 (0xae):** 10 m wind CRPS at judge airports -5.49 % [-8.27, -2.91], calm nights .228 -> .316 (reports .393), towers unharmed. But the day swing share is .482 at judge and .588 at FIT airports (asked .60), and at 100 m on open towers it goes .347 -> .315. Night inversions .435 -> .434 (towers .703).

**1. Why does the net not reach the day swing on stations it was trained on?** Split the missing .41 at fit airports: (a) the target rows themselves (share of swing left in the mixed training rows after the swap, the departure draw and the row weights); (b) inputs that do not fix the local hour or sunshine well enough (swing left when the best possible function of the inputs is used, by a table over hour x season x cloud-free sun height); (c) too little loss at 10 m (1 of 44 levels of u, v); (d) training length (loss still falling?). Give the share of each. The one variant allowed must hit the largest one.
**2. The .106 lost between fit and judge airports.** Is it place (roughness, coast distance, height difference to the grid), climate zone, or too few airports? Learning curve: swing at judge airports against the number of fit airports nearby. Would more stations of the same archive close it, or does an input lack?
**3. The 100 m swing falls while 10 m rises.** Balloons and towers have the opposite phase there. Is .032 real or seed (gap .017)? If real: does the 10 m correction leak upwards through shared columns, and at which height does the sign turn in training rows, net and towers?
**4. Night inversions untouched (.434 against .703).** Airport rows carry 2 m or 10 m T and no profile. Which training rows hold a night inversion at all (balloon rows by local hour; ERA5 rows), what is their share there, and how much would the net's share rise if those rows were met exactly?

For each: cause with numbers, what share a cure could give at best, and KILL, WAIT or a candidate. At most ONE full 8-field blueprint in the whole answer. Author claude3, critic Main. No architecture change for the near-ground layer (waits for the user's brief).
Limits: data 1991-2021 for causes, 2019-21 for screens with a fit through 2018; nothing from 2024 on, no locked stations, no 2022-23 scores. Raw model decides. Earth-GRAM only as ratios. Small counts only (CPU, 4 threads, under 2 GB, about a minute each).
Order: 1, 4, 3, 2.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
