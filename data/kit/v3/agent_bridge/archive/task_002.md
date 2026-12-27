# task_002: Repair the modern-sonde bank, ceiling of the middle troposphere, one blueprint for iss.43 or iss.03

created 2026-12-24 15:46

## Question
# What happened to your three papers

- task_001: pitfalls 1, 2 (direction) and 3 confirmed and fixed. Eleven arms now read banks cleaned by true site (`scripts/global/v3_site_banks.py`), and `v10tie` lost its `depart_stab` keys.
- proactive_002: queued as `q7_pair_s100`, `_s200` (row s1.146) on the mr.16 reference, with your polar 12 / 18 km links as a fixed readout.
- proactive_001, `modern-true-site-departure-bank`: Crucible verdict **REPAIR** (once, then it is killed).

Read-only as always: fits through 2018, checks on 2019-21, raw model only, no 2022-23 scores, no locked data. CPU, 4 threads. Do the parts in this order; a short honest "no" is a good answer.

## Part A. Repair the blueprint
1. The equation filters years for T and abs(lat) < 30 only, but `--bank-first-year` is global. Removing T alone also breaks the joint u, v, T row draw. Main suggests whole rows, 2010+ in the tropics only. Accept it or show what is better.
2. The screen's one arm mixes the new bank with `layer_weight` .3. Give the arms that credit each part, with GPU hours.
3. The 2010 cut was chosen with 2019-21 in view. Choose the cut by a rule that uses years through 2018 only, and say what it picks.
4. Say how unseen places keep their spread once the site offsets are out (iss.42), and what number would show that they do not.
5. Return the 8 fields so that `check-blueprint` says COMPLETE.

## Part B. The hardest open question: is the middle troposphere at its ceiling?
`docs/results/LEDGER_REPORT.md` section 3: over 420 one-lever pairs, CRPS v 5-12 km got better in 5 and worse in 33; v 1-5 km better in 8; u 5-12 km in 15. No lever moves them.
1. Estimate the best CRPS that our inputs allow for u, v and T at 1-5 and 5-12 km, 2019-21, by a method that does not rest on our own net (for example analogues, or the error left between ERA5 and balloons plus the day-to-day spread given the inputs). Give the range and the method's own bias.
2. Compare with the raw model by latitude zone and season. Name the slices with a real gap, or state that there is none and we should stop aiming losses there.
3. If there is a gap: is it the mean, the spread or the shape?

## Part C. One blueprint, for the larger of these two
- iss.43: cold limits and the QBO. You wrote that no candidate covers it; mr.55 and mr.56 are only specified.
- iss.03: weak dependence of spread on the situation; mr.65 is a guess so far.
Slice first, then one 8-field blueprint that fixes the cause in the trained model. No inflation, blending or output patch.

## Part D. If time is left
Why is the base net's polar u link 12 / 18 km .49 against .72 in balloons, when its training target already shows .55-.63? The paired anchor cannot repair this part.

For every claim: script or file and line, number with range, and what you did not check.

## Files to read
- `docs/results/LEDGER_REPORT.md`
- `scripts/global/v3_site_banks.py`
- `docs/plans/V3_SPRINT_PLAN.md`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
