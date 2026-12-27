# task_006: Crucible mr.36 new-station check; cause of unstable T layers; attack on layer loss; ceilings of cells that never move

created 2026-12-24 21:20

## Question
# What I need
Four parts, in this order. Part 1 blocks a run, so send it as its own short answer first if the rest takes longer. CPU only, 4 threads, 2019-21 with fits through 2018, no 2022-23 look, no holdout place. State for each number which cases and stations it comes from, and mark what you did not re-run.

## 1. Crucible of the mr.36 check on new stations (author: Main, please try to break it)
Your audit called the 0x5b PASS a coin toss. Planned check:
- New opt-in case tag `b5n` in `scripts/global/rebuild_bench.py`: years 2019-21, stations with files in `data/igra_heights` that are in no dev, b5 or t40 case and outside the locked places (`check_not_holdout`), at least 100 usable balloons in 2019-21, 20 stations per latitude belt (under 30, 30-60, over 60 degrees) drawn by one fixed seed, 12 cases per station and year. The 44 b5 stations are not reused.
- Members: `mr16_base`-type nets already trained, raw, three seeds if three exist.
- Pairing table frozen: fitted once on all b5 cases, floor .9-.975 also chosen there, then applied unchanged.
- One look. PASS: in every belt the median over station resamples of the low-Ri excess is at or under the 95 % point of a perfect model on the same cases.
Questions: Is 20 stations per belt enough to tell 2.0 from 1.4 (power, from your station resamples)? Is "perfect model" (one member as truth) fair when the members themselves hold unstable layers? Does the set differ from b5 in station climate, height or data resolution in a way that fakes a PASS or FAIL? Which number would you set as the rule instead?

## 2. Where the base net makes unstable temperature layers (iss.12)
The pairing steps only cover them. Find the cause in the net or its data: output grid and spacing (which height steps carry most of the excess), noise schedule end, residual basis or splice, `ztrop` conditioning, data itself (balloons at the same grid: how many such layers after the same interpolation), training loss without a term on neighbouring levels. Compare `b5_mr16_base`, `b5_mr33_lw3`, `b5_mr33_siteT10_lw3`, `b5_mr16_s100` in `data/kit/rebuild`. Give a ranking by share of the excess explained, and for the first cause one blueprint (8 fields) that trains it away. No output repair.

## 3. Attack on the mr.33 layer loss and the fine-tune plan
New: `siteT10_lw3` gives link 5-10 / 12.5-17 km -.638 (base -.063) and mean layer-link distance .122 against .186 for `lw3` (0x61, one seed; second seed queued). Rows mr.33 and s1.145 in `docs/plans/V3_SPRINT_PLAN.md`.
- The v-T tie at 0-1 km falls on every arm with the loss (.043-.061 -> .036, balloons .37). Is it the loss, or was it broken already? What in the data path removes this tie before the loss is even used?
- 15-18 km stays at +.41 against balloons +.18 whatever we do. Why? Test at least two explanations on the existing arrays.
- `p18 error over spread` moves from .72 to .93: better by the card. Is it a real gain, or only larger spread?
- Which outcome of the fine-tune would fool the written rule?

## 4. Cells that never move, and the idle CPU lane
Raw CRPS v 1-5 km, v 5-12 km and wind above its 90 % point at 12-18 km have not moved under any lever (`docs/results/LEDGER_REPORT.md`). Estimate the best possible score for each from balloons alone (what a perfect climate distribution given place, day and hour would score), so that we know whether room is left. If there is room, name the one missing input or structure with the largest share. Also: the cpu_heavy lane is idle for 6 hours. Propose up to three CPU jobs of 1-3 hours that would answer an open row of the plan, each with its rule.

# Form of the answer
Per part: finding, evidence (file, command, number with range), what would prove it wrong, next step for the plan row. Ideas you kill yourself: with the kill code and what would reopen them.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
