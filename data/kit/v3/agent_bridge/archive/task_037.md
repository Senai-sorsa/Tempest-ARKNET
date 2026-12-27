# task_037: Issues without a recent look: T see-saw (iss.07), sparse old soundings (iss.14), gust test (iss.40), box edge (iss.39)

created 2026-12-25 17:55

## Question
# Four issues nobody has looked at lately: iss.07, iss.14, iss.40, iss.39

Read the four rows in `docs/ideas/issues.jsonl`, then their ids in `docs/plans/V3_SPRINT_PLAN.md`, `docs/ideas/ideas.jsonl` and `docs/ideas/slop_graveyard.jsonl`, so that nothing closed comes back under a new name.

1. **iss.07**: members miss the T see-saw between troposphere and stratosphere, so pressure aloft spreads too much. The layer loss and the cross loss (0x7x to 0x89 in `docs/plans/MASTER_PLAN.md` section 7) have since moved the T links. Is the issue still there on arm I (`mr33_ftI_noix_lr1_s100`)? Give the T correlation between 5-10 and 12.5-17 km and p18 spread / skill by belt, net against balloons. If it is cured, say close.
2. **iss.14**: sparse older soundings train smoother, more bursty wind steps. Split wind-step size and tail in the fine-tune rows by decade and by reported levels per km. Is it still a target fault once the `--wind-qc` build and true tops are used? What would dropping or down-weighting the worst tenth cost in rows by belt? Known: straight-line fill in gaps (iss.54), fill at 50 m failed (0x90).
3. **iss.40**: no fair test for gusts, vertical wind, rain or lightning. Name one public truth set each for gusts and vertical wind through 2021, with licence, size and the height range that a rocket meets (0-200 m first), and a one-paragraph rule a net-free statistical model could be judged by. GHCNh airport reports through 2021 are already on disk (`data/raw/ghcnh/`): do they carry gusts often enough to use?
4. **iss.39**: step at the edge of the regional box. Write the missing rule only: quantity, belt width, threshold, and what counts as smooth.

For each: numbers, best reachable gain, and KILL, WAIT or a candidate. At most ONE 8-field blueprint, checked with `bridge.py check-blueprint`. Author claude3, critic Main.

Limits: data 1991-2021 for causes, 2019-21 for screens with a fit through 2018; nothing from 2024 on, no locked stations, no 2022-23 scores. Raw model decides. Earth-GRAM only as ratios. Small counts only (CPU, 4 threads, under 2 GB, about a minute each).
Order: 1, 2, 3, 4; if usage runs short, send what is done.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
