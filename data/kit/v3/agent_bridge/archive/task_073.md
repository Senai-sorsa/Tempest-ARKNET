# task_073: Why the 0-1 km fine-tune gain is recall, and one fix that carries to new stations

created 2026-12-26 11:09

## Question
Read-only, no files over 100 MB anywhere on C: (disk is short: 6 GB free on 2026-12-26 11:10).

Leave-stations-out result (0xd5 in MASTER_PLAN section 7, `data/kit/v3/q7/q7_lso_ftI_s100*`): most of the fine-tune's gain at 0-1 km is recall. Left-out stations: +2.04 % [.66, 3.85] worse than arm I, only -.45 % [-1.53, +.65] better than the base. T aloft (1-18 km) gets worse at new stations.

1. Where does the recall sit: mean offset per station, day cycle, or spread? By variable, height, and distance from the nearest training station.
2. Which inputs let the net recognise a station (elevation, land cover, embedding, exact place)? Test by shuffling or rounding inputs on the finished net.
3. Design one structural fix that carries to new stations (for example station-level dropout, station-balanced loss, shrunken fine-tune). 8-field blueprint, `check-blueprint` complete, rule in numbers, at most one GPU training. No blend and no post-hoc patch.
4. Say whether the airport and pad goals lean on the same recall.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
