# task_021: Low Ri: what is left; Crucible hemisphere-sign; driver law per index

created 2026-12-25 09:25

## Question
Three parts, most important first. Read only, CPU, 2019-21 and earlier only, raw members. Write each part when it is done; do not wait for the others. State what you did not check.

## A. Low Ri after the correlation loss: what is left (largest part)
Files: plan rows dr.40, mr.33, mr.84 in `docs/plans/V3_SPRINT_PLAN.md`; iss.12, iss.45; `data/kit/v3/q7/dr40_ownTraw_nw_ss15_s100_stab.json`, `..._ss05_s100_stab.json`; reader `scripts/global/v3_layerstab_read.py`.
Known: the nets have about three times the balloons' share of low Ri at 3-6 km (23.6 per 1000 against 7.8). Own T, and a loss on the shear-stability link at .05 and .15, cut it by about 4 per 1000. With swapped shear the net's count hardly moves (+4 to +5 %, balloons +129 %): the pairing is not learned. `bsd1000_base` (smooth departures) is trained and will be read soon.
1. Split the excess at 3-6 km into (a) wrong marginals of stability, (b) wrong marginals of shear, (c) missing pairing. Give each share with a range over stations, per belt. A swap or rank-exchange on the members gives the ceiling: how low would the count go with perfect pairing and the present marginals?
2. Does the training target itself hold the pairing (same swap test on the target rows)? If not, no loss on this target can teach it. Say so plainly.
3. Then either ONE arm with an 8-field blueprint and a rule fixed beforehand, or a reasoned close. No post-hoc patch, no inflation, no `low_ri_weight`.

## B. Crucible: hemisphere-sign
Attack this idea; you are the critic. One new input tanh(lat / 10), approved as D-02, judged at left-out stations only. Aim: southern members turn the northern way in the lowest km (iss.17).
Check: which present inputs already carry the hemisphere (Coriolis, season terms, others in `tempest/generator`), whether the input can be used to memorise stations, whether the fault is in the target and not in the inputs, and whether the queued turning loss (`mr33_lx10_lw3`) makes it pointless. Give the strongest case against, a verdict, and if it survives, the judge with numbers.

## C. Driver law, choice per index (your proactive_033, accepted as iss.52)
The plain blocked form fails your own rule through WWV at 24 months. Design the choice per index (and lead, if needed) from origins through 2018 only, without looking again at 2019-21, and run the hindcast. Report error / spread, 90 % cover and CRPS change with ranges by blocks of years, and the exact form of `cov="blocked"` for `fit()`. Say if a simpler form does as well.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
