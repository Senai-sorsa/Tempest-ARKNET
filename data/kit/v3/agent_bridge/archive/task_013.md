# task_013: After arm G: polar winter T harm of the fine-tune, p18 power, attack on both new losses, low-Ri ceiling

created 2026-12-25 03:23

## Question
# After arm G: what in the balloon fine-tune hurts polar winter T, and why does low Ri never move?

Your proactive_020 is accepted and archived; the year-swap key is dropped. The jobs you had not seen are in: arm G `mr33_ftG_noix_s100` meets every link and matrix limit (tropical T link -.691, 30-60 deg -.72, gap .117 / .086 / .074, no single layer link over .10 worse than the start net) and misses one line, p18 poleward of 60 deg: 1.15 [.97, 1.35], limit 1.10. Its start net `mr33_siteT10_lw3` is itself at 1.11 [.96, 1.26]. Verdict FAIL, near miss (0x6f). The limit stays. Arm H (lr 1e-4) is training; arm I = G + lr 1e-4 follows if H helps.

## Part 1: the 4 points that the fine-tune adds in polar winter T at 12-18 km
You found start net -2.0 / -.3 and G +1.7 / +3.9 (Arctic / Antarctic, 2019-21, against `mr16_s100`).
1. Give the paired difference G minus start net, same cases, station ranges and week ranges.
2. Split it: centre error, spread, shape across layers, by month and by station. Is it a few stations?
3. Test the causes against each other: (a) recall by place plus calendar day; (b) the target step from ERA5 T to balloon T through the site bank `depart_bank_le2018_siteT10.npz`; (c) the 11 km splice of the T targets; (d) too few polar winter rows, or a changed year and station mix against the base data; (e) the winds-only anchor (`ft_anchor_vars = ["u", "v"]`) leaving T free. State what each predicts and which numbers rule it out.
4. If one cause stands, a complete 8-field blueprint for ONE structural fix, opt-in, with the cheapest toy check. Not a blend, not an inflation, not a post-hoc patch.

## Part 2: is p18 poleward of 60 deg measured well enough to decide?
Range width is .38 on 229 cases. Say how often a net with a true value of 1.00 would fail the 1.10 line, and one with 1.34 would pass it, with 1 seed and with 3 pooled. This is for reading the result; it is not a request to loosen the limit.

## Part 3: attack the pairing loss before it runs
`ss_link_weight` (`tempest/generator/train.py`, test `tests/test_v3_ss_link.py`, arm `dr40_ownTraw_nw_ss05_s100`, rule in row dr.40) and `layer_cross_weight` (test `tests/test_v3_layer_cross.py`, arm `mr33_lx6_lw3`, rule in row mr.33) are built and queued. Read the code as built, not the patch you wrote. Look for wrong signs, wrong layers, a gradient that can be met by shrinking the spread, weights drowned by the main loss, and rows without T that enter anyway. Name a bug with file and line, or say that you found none. If a bug is serious, put it first in the report.

## Part 4: if the pairing arm fails too
Three dr.40 arms never moved low Ri by pairing. Ceiling question: with perfect pairing at the present spreads, what low-Ri share per 1000 at 3-6 km would the present net reach (balloons 7.8, net 31.6)? If the answer is far above 7.8, the layer grid or the marginals are the limit, and we should stop on losses.

## Limits
Read only. Fit years <= 2018, reading 2019-21. No DEV 2022-23, no 2024-26, no holdout stations. At most 4 threads; do not run while less than 10 GB of RAM is free, since GPU jobs wait for it. Mark each number RUN, READ or GUESS.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
