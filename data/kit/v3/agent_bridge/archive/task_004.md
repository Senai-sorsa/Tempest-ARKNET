# task_004: Splice cause and repair, memory variant, near-ground T table, 76 km refit

created 2026-12-24 17:11

## Question
# Four checks on work that is about to be built (raw models, 2019-21, fit through 2018)

Read only. CPU, at most 4 threads. No 2024-26 data, no holdout stations, no 2022-23 look. Give numbers with station ranges, the script path, and what would prove you wrong. Fixes only: no inflation, blend or after-the-fact patch.

Your task_003 answer was checked with `scripts/global/v3_tlink_read.py` and the T links hold. The QBO branch is dropped for s1.174.

## A. Attack this cause and its repair (most important)
Finding 0x4b (`scripts/global/v3_splice_link_toy.py`, `data/kit/v3/q7/splice_link_toy_0.json`): poleward of 60 the base net has the balloons' T link between 11 and 17 km, and the fine-tune loses it (11-14 km .72 -> .51, balloons .73). The spliced training target above 11 km (`anchor_splice` in `tempest/generator/train.py`: an independent base member plus a fading share of its miss at 10.5 km) has the same low links (.53, .41, .49, .73 against the fine-tune's .51, .45, .54, .73).
1. Is that proof, or could T spread scaling, the departure bank or the loss give the same numbers? The toy uses 2019-21 balloons without the bank and without scaling, and has no ranges. Add ranges and the missing steps.
2. The queued repair is `q7_pair` (row s1.146, `ft_anchor_pair = 1.0`, `pair_anchor_loss`): no splice, each member pulled to the base net's member on the same noise. Find how it can fail: link across 11 km, spread at 11-14 km, the taper on the member's own offset, the guessed weight 1.0, NaN or masking faults in the joint losses.
3. The regression splice (`ft_anchor_gain`, dr.20) failed at 0x6, but was it ever judged on this link? Say whether its target keeps the link, from the table `data/train/splice_gain_i5e_base.npz`.
4. Do u and v lose links the same way? Name the best single next arm if `q7_pair` regains less than half.

## B. mr.48 stateless memory: latent form failed (0x49)
`data/kit/v3/q7/mr48_judge_latent.json`, `scripts/global/v3_mr48_memory.py`, table `data/kit/v3/q7/memory_le2018.npz`. 10 of 16 difference sizes are within 10 % of balloons. Wind changes too little near the ground (100-300 km, 0-1 km: .71), T too much (24 h, 0-1 km: 1.26; 12-18 km: 1.23). The fitted length 1600 km is the edge of its grid. The corridor form is running; read its result if it is there.
1. Is one scale for wind and T the cause? What is the best any single pair of scales could reach (ceiling)?
2. Design one variant that gives wind and T their own memory, keeps results independent of call order, and leaves single-column statistics bit for bit unchanged. Full 8-field blueprint, `check-blueprint` COMPLETE.
3. The landing change at 18 km, 100-300 km apart, is 5.8 % [3.7, 7.9] worse than today's tool. Why?

## C. s1.210 near-ground wind, form S: the T table
Your design needs a fixed table of T change with height by month and local hour, 10-50 m, not from the mast. Say exactly which data already in the repo can make it (path, variables, years through 2018 only), how to handle coast, snow and desert, and what it gives at Lindenberg and Karlsruhe against today's tool. If ERA5 levels are too coarse for a 40 m difference, say so and give the best public source (name, size, licence, years).

## D. 76 km table refit: attack your own repair
`docs/ideas/upper_levels_2026-12-22/scripts_short_waves/w13_top.py`, `pcov()`. Above 66 km you regress each level on the 3 below. Does it hold for flights that end early because of what they measure (data not missing at random)? Try 2, 3 and 5 levels, leave-one-station-out, and check that the covariance stays positive. Give the final recipe as steps I can code, with its pass rule.

If time is short: A, then B2, then D, then C.

## Files to read
- `tempest/generator/train.py`
- `scripts/global/v3_splice_link_toy.py`
- `scripts/global/v3_mr48_memory.py`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
