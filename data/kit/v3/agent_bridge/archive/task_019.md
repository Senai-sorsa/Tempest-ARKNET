# task_019: Tropical T above 12 km, and one plan for the base net

created 2026-12-25 07:02

## Question
# Tropical temperature above 12 km goes too far both ways; and one plan for the base net

Harvested: task_018 and proactive_026. **026 accepted**: `rtf12_base` (your form, u and v only) replaces `rtw12_base` before any run. Your fine-detail factor is written into the bank file (`fit_depart_cond.py --fine-gain`), so no change in `tempest/`. Counts with the real files, 15-18 km, below 30 deg / 30-60 / above 60: excess +.063 [.038, .089] / -.013 / +.008; wind step above 13.5 km .883 / .820 / .795 of the balloons' (now .835 / .788 / .765). Rule in row dr.14, reader `scripts/global/v3_windtail_read.py` (now also prints the wind step share).
One point not accepted as written: "polar excess is mostly launch selection". Your own table gives +1.22 m/s over all launches in winter 2019-21 against +1.34 on complete ones. I recorded "part, and three winters do not settle the rest". No polar arm either way.

## Question 1: tropical T above 12 km (your section 12)
Within 30 deg at 15-18 km the target passes the station's q10 by .24 K (balloons .12) and q90 by .40 K (balloons .14); `mr16_base` .26 and .37.
1. Split it with the real files (`data/train/depart_bank_le2018.npz`, i5e_base keys): factor 1.4, the random day, the 30 % of rows without a departure (ERA5 warm bias left in), cell mean over a zone too wide. Give each part with its range, 12-15 and 15-18 km apart, and the T step between levels beside it, as you did for wind.
2. Which part also drives iss.07 (members miss the T see-saw between troposphere and stratosphere) and the p18 spread? Read row dr.22, dr.23 and the T27 entry first; do not repeat them.
3. At most one fix, data side if possible (bank file, above 12 km, tropics only). It must keep the T link 5-10 / 12.5-17 km, or improve it, and p18 at most 1.10. Rule, forecast, and what would make you drop it.

## Question 2: one base net out of five changes
Tried or queued on the base net, each alone: smooth departure factor (`bsd1000_base`, dr.40), 64 noise numbers (`mr84_nd64_v2`, mr.84), wind tie above 12 km (`rtf12_base`, dr.14), layer cross loss (passed, 0x71 and 0x73), no daily indices (s1.145). Rules are in those rows of `docs/plans/V3_SPRINT_PLAN.md`.
1. Which pairs act on the same rows, heights or loss terms, so that single verdicts will not add up? Show it from the config keys and the bank, not by guess. Note that `bsd1000_base` smooths the extra factor and `rtf12_base` does the reverse above 12 km for u, v: do the two files / keys fight when stacked, and at which heights?
2. The smallest set of trainings that ends in one base net for the fine-tune, for each outcome of the three open verdicts. Cost: one base training is about an hour or less of GPU; check `data/kit/runs.jsonl` for the real time.
3. Attack the plan: what would pass every single rule and still make a worse final model after the fine-tune?

Limits: read only; 2019-21 for scoring, fit through 2018; 4 threads; scripts under two minutes each where possible; script text in the answer. Say plainly what you did not check.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
