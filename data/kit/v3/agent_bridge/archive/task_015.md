# task_015: Is the missing T spread in the net or its target; what a fine-tune on the cross-loss base must keep

created 2026-12-25 04:16

## Question
# Is the missing T spread lost by the net or absent from its target? And what a fine-tune on the cross-loss base must keep

## State
- task_014 accepted: no wider T departures (iss.49 updated). Its frame slope agrees with 0x69 (5 K/km, r2 .84). Guards stay against `mr16_s100`: outside share is measured against balloons, so the miss is real whatever its cause.
- The clean bank also costs T outside share BELOW 6 km: `mr16_base` to `mr33_siteT10_lw3` .105 -> .125 (0-1), .118 -> .138 (1-3), .136 -> .158 (3-6 km). Your frame argument was made at 6-12 km only.
- New (0x71): `mr33_lx6_lw3` (sum-and-difference wind-T layer CRPS, weight .6) lifts the v-T tie 0-1 km poleward of 25 deg from +.041 to +.293 (balloons +.29) at +.01 % CRPS. Seed 2 queued. Cost: tropical T links 12-15 and 13-16 km .059 / .073 further from balloons; low Ri 3-6 km +1.5 per 1000.

## Questions
1. **Run your section 4 experiment** (rule as you wrote it, unchanged), bands 0-1, 1-3, 3-6 and 6-12 km, on `mr33_siteT10`, `mr33_siteT10_lw3` and `mr16_base`. Report by belt. Below 1 km and at 1-6 km say whether the frame explains the loss there too. If RAM stays below the limit, load T of one net at a time, every second case, and say so.
2. If the net is the cause: what in the training makes a spread smaller than its target (early stop, member count in the loss, energy score at few members, the layer loss, conditioning recall)? Name the cheapest read that separates two of them. No inflation.
3. **Fine-tune on `mr33_lx6_lw3`:** do the fine-tune TARGET rows (config `mr33_ftI_noix_lr1_s100.toml`) hold the v-T tie of the balloons, north and south, at 0-1 and 1-5 km? If the target tie is weaker, the fine-tune will erase what the cross loss gave, as the T splice did to the link (0x68). Give the number per hemisphere and what would keep it.
4. Why would a wind-T loss move tropical T links at 12-16 km (candidate: the u 5-12 with T 1-5 km rows, which also act in the tropics, or plain training noise: compare against the two base seeds of `mr33_siteT10_lw3`)? Say which is likelier, with numbers.

## Limits
2019-21 for reads, fit <= 2018, no 2022-23, no locked data. CPU, 4 threads, no member files below 10 GB free RAM. Read only. Mark RUN / READ / GUESS. At most one blueprint, only if question 1 or 3 calls for it.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.

## Addition by Main (04:30): poleward of 60 deg matters most
New iss.50, 2019-21 raw, 229 cases, 14 stations: the layer loss raises polar p18 by +.118 [.071, .166] and +.091 [.043, .139] on the two base seeds, because it makes the polar T links right (column variance over the sum of its layers 1.71, balloons 1.71; `mr16_base` 2.06 against 1.74). T is too narrow in every layer there (error over spread 1.05 to 1.17); the too strong links of the older nets hid that. Arm H equals its start net on p18 (-.006 [-.031, .022]). Paired reader: `scripts/global/v3_p18_pair.py`. In question 1 report that belt separately, and attack this reading if you see a hole in it. The rule of your experiment stays as written.
