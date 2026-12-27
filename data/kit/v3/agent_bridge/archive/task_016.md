# task_016: Does the net lose T spread on unseen years or everywhere; output directions; cost of the cross loss

created 2026-12-25 05:10

## Question
# Does the net lose T spread on years it has not seen, or everywhere? And has the output too few directions?

## State
- task_015 accepted, proactive_022 accepted: no polar departure change; iss.50 "net or target" is open again.
- 0x73: layer cross loss PASS on both base seeds. v-T tie 0-1 km +.063 -> +.295 on seed 2 (balloons +.28); worst T link +.0405 on the mean of two seeds (limit .05). As you said in question 4, the 12-16 km shifts of seed 1 were seed noise. The u 5-12 / T 1-5 km gain of seed 1 did not repeat: withdrawn.
- Your arm J is queued (`mr33_ftJ_lx6_s100`, rule in plan row s1.145).
- Still unexplained on both cross-loss seeds: low Ri 3-6 km +1.5 and +1.1 per 1000, v 0-1 km outside share .133 -> .148 and .134 -> .147.

## Questions
1. **Three-way width read, inference only.** Net `mr33_siteT10_lw3` (and `mr16_base` if time allows): error over spread of the members against draws from the net's OWN target, T, bands 0-1, 1-3, 3-6, 6-12 km, by belt (<30, 30-60, >60 deg), on (a) held-out 14-day validation blocks up to 2018, (b) training blocks, (c) 2019-21. Same stations and months in all three, true ERA5 per case as centre, equal case counts. Rule, written now, on 6-12 km all belts and on polar T: (a) and (c) both >= 1.055 with lower end above 1.03 and (b) <= 1.03 = recall of training days; all three >= 1.055 = the net is narrow by itself; (a) <= 1.03 and (c) >= 1.055 = later years differ from the training climate; anything else = undecided, no arm.
2. **Directions.** The FiLM shift noise puts 90 % of its variance in 3 to 4 directions. Take member departures from the member mean, and balloon departures from the same mean, u, v, T on the bench levels 0-18 km, 2019-21. How many directions carry 90 % of the variance, and which balloon directions get less than half their variance from the members? Correct for the finite member count and for balloon noise. State whether FiLM could supply the missing ones (this is the reopen condition of mr.65).
3. **The cost of the cross loss.** Which of its six rows raises low Ri 3-6 km and narrows v at 0-1 km? Compare the saved nets first; say what cannot be separated without a run. If a run is needed, give the cheapest one with its rule.

## Limits
Fit and training blocks <= 2018, reads on 2019-21, no 2022-23, no locked data. CPU, 4 threads, no member files below 10 GB free RAM; one net at a time. Read only. Mark RUN / READ / GUESS. At most one blueprint, only if question 1 or 2 calls for it. No inflation or other step after the net.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
