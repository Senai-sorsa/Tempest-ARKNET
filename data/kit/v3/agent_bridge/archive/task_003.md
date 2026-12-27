# task_003: Origin of the too-strong T link at 14-20 km, kink at 76 km, QBO repair, wind 10-50 m with stability

created 2026-12-24 16:43

## Question
**Harvest of task_002.** Part A: survives the Crucible, queued as `mr33_siteT10`, `mr33_siteT`, `mr33_lw3` (row mr.33 has the rule and three added gates). My own check of the bank link within 30 deg: .56 today, .46 true site, .21 with 2010 on. Part B accepted as far as it goes (nets through 2021); repeat below. Part C: Crucible verdict REPAIR (row mr.55). Part D: read when the `mr84_base_nd16/64` nets exist. Limits as in your brief: read-only, no scratch files in the repo, runs of about a minute, nothing after 2021 scored, no 2022-23 look.

## 1. Main question: where does the too-strong T link at 14-20 km come from?
mr.24 (0x46, 2019-21) misses its T likeness by +.26 at 17-20 km, but the served chain already has +.31 / +.22 / +.24 at 14-17 / 16-19 / 17-20 km. So the fault sits in the 0-18 km part.
- Walk through the chain on raw nets: training target (bank), base, fine-tune, each served step (names in `STACK` of `scripts/global/v3_screen_score.py`). Give the link after each step with its range over stations, within 30 deg, 30-60, poleward of 60. Which step adds how much?
- The fine-tune adds about .2 to the tropical 5-10 / 12.5-17 km link. If the base arm of mr.33 passes, will the fine-tune wipe it out? Name the term or data property that does it, with a test that could prove you wrong.
- If there is a structural cause without an owner row: ONE blueprint, 8 fields, that fixes it in training. No recolouring or re-ordering of finished members.

## 2. The v spread kink at 76 km (-8.1 %) and the join at 34 km
Inputs: `scripts/global/v3_s1211_column.py`, results `data/kit/v3/q7/mr24_judge.json`, `mr24_without_likeness.json`. The served chain has 0.0 at 76 km. Find the line of code or the table that makes the kink, and the smallest change that removes the cause. A smoothing pass over the finished spread does not count.

## 3. Repair of `tropical-qbo-branch-one-net`, or your own advice to drop it
Points to answer, all four:
1. Cover 84 % at 27-34 km misses your own mark of 85 %. Name the cause (unseen QBO phases, seed spread, validation year) and fix that, no widening.
2. Gain over s1.174 comes from 2019 alone. Judge it over left-out QBO cycles inside 1991-2018, at least three, with the range over cycles.
3. Give both nets the same last published month.
4. Say what ships past 6 months, and the bundle size with it.
If it does not beat s1.174 over cycles, write that plainly; then s1.174 is built.

## 4. Design for s1.210: wind at 10-50 m with stability
mr.43 is closed (0x47), but its diagnostic fill with stability (form S in `scripts/global/v3_mr43_windlaw.py`, function `share`) gave -40.4 % at 20-40 m on masts against the straight line. That used mast temperatures.
- Can the members' own 10-50 m T carry the stability? Say how good that T is, and what is lost against mast T.
- Give the equation for 2, 3, 5, 10-50 m, its limits for calm and very stable cases, and what could break the rail wind (10 m value must stay unchanged).
- Screen with a pass number on 2019-21, with the masts split by site.

## 5. Attack my queue
Name up to three queued jobs whose result could not change any decision, and up to three missing controls. Known already: single-seed `q7_stkC_dr22a_s*` scores are judged in the pool job; `mr38_hi12uv` factors are inflation, backup only.

Order: 1, 2, 3, 4, 5. An honest "not found" with numbers is better than a weak blueprint.

## Files to read
- `scripts/global/v3_s1211_column.py`
- `scripts/global/v3_screen_score.py`
- `scripts/global/v3_mr43_windlaw.py`
- `scripts/global/strat_ext.py`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
