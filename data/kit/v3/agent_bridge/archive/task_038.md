# task_038: iss.55: subgrid T' has the right step size but the wrong shape (too many unstable layers)

created 2026-12-25 18:17

## Question
# iss.55: the subgrid T' has the right step size but the wrong shape, so it makes too many unstable layers

Read the row iss.55 (and iss.12, iss.16) in `docs/ideas/issues.jsonl` first, then row mr.49 in `docs/plans/V3_SPRINT_PLAN.md`, `docs/ideas/ideas.jsonl` and `docs/ideas/slop_graveyard.jsonl`, so that nothing closed comes back under a new name. Code: `tempest_arknet/subgrid.py` (`_sheet`, `tprime`, `member_tprime`); reader and data loader: `scripts/global/v3_mr49_tprime.py` (`load`, `wind`, `judge`).

Measured by Main, 600 raw sondes of 2019, straight line between model heights plus T' (0x99):

| 100 m steps | rms step, sondes / served | skew, sondes / served | steeper than dry adiabat, sondes / served / straight line |
|---|---|---|---|
| 0-2 km | .363 / .360 K | 3.3 / .5 | 7.8 / 16.4 / 4.9 % |
| 2-10 km | .221 / .222 K | 2.6 / .7 | 1.6 / 8.7 / .05 % |

1. **Cause.** Split the surplus by the background lapse rate of the layer (distance to the dry adiabat, five bins), by wind shear and by humidity where the files allow. Is it the missing skew, or a step size that does not shrink as the background nears the adiabat? Give the sondes' rms and skew of the 100 m step per bin beside those of the draw. How much of the sondes' own 1.6 % is sensor noise or lag?
2. **Law.** Which draw gives few sharp stable sheets between nearly mixed layers, keeps T' zero at the model heights, keeps the tie to the member's own shear (the sheet part), and reads one fixed stream per member? Compare at least: (a) a skewed increment law with a floor at the dry adiabat, (b) step size as a function of the distance to the adiabat, (c) sheets and layers drawn in potential temperature. A clip after the draw only HIDES the fault and is refused.
3. **Side effects.** What does each do to the 100 m rms, the 10-50 m spectrum, the low Ri share, and the flight-to-flight spread of roughness (sondes .075, served .064 K)?
4. **Ceiling.** With the members' own model-level T in place of sondes (they are already too often unstable, iss.12), how much of the gain is left?

For each: cause with numbers, what share a cure could give at best, and KILL, WAIT or a candidate. At most ONE full 8-field blueprint, checked with `bridge.py check-blueprint`; at most 40 ms more at 100 members, no GPU. Author claude3, critic Main.

Limits: fit 2017-18, judge 2019 (these files end there); nothing from 2024 on, no locked stations, no 2022-23 scores. Raw model decides. Earth-GRAM only as ratios. Small counts only (CPU, 4 threads, under 2 GB, about a minute each).
Order: 1, 2, 3, 4; if usage runs short, send what is done.

## Files to read
- `tempest_arknet/subgrid.py`
- `scripts/global/v3_mr49_tprime.py`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
