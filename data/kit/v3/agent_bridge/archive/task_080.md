# task_080: Tested patch (user ruling D-30): causal ONI for clean, V4 and live

created 2026-12-26 14:00

## Question
Tested patch, confirmed by the user on 2026-12-26 (D-30): ONI without the not yet available future month is ON for future clean / V4 scoring and live release. The old centred ONI stays side by side only for comparison with older V3 cards.
1. Trace every place where ONI reaches a net, the climatology or the drivers (training build, `scripts/global/rebuild_bench.py`, `tempest/output/atmosphere.py`, `tempest/scoring/`, one-call tool). Say which use the centred form.
2. `oni_complete` in `tempest/ingest/indices.py` looks like the right function; never combine it with `oni_lag` or `oni_lag3` on one table. `oni_lag3` as a feature: does it need a change?
3. Nets trained on centred ONI get another input: measure the shift (size, and CRPS change on 2019-21 for one reference net), and say whether future training files need the causal form too.
4. Patch as an explicit option with the ONI form written on each card, default of old commands bit for bit; list which queued rows should switch and which must stay for a fair pair (base and arm always the same form). Tests.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
