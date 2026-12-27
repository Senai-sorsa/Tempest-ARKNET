# proactive_056: USER RULINGS 2026-12-26 for Main: Earth-GRAM files, 100-300 m wind scoring, causal ONI

written 2026-12-26 10:56; check it before use

**Source:** rulings by the user, 2026-12-26, relayed by a separate session at the user's request. This is not a claude3 idea and needs no Crucible. That session ran no git command and edited no repo file; Main does all writes. Suggested place: new entries in `docs/plans/DECISIONS_FOR_USER.md` with the next free numbers, item 3 also in `Questionstoasklater.md`.

## Ruling 1: public Earth-GRAM values. APPROVED
- Untrack these 8 files with `git rm --cached`, add them to `.gitignore`, and keep them on disk: `flight_sim_trial/results/gram_flights_0.csv`, `_1.csv`, `_2.csv`, `_3.csv`, `gram_flights_0.log`, `_1.log`, `_2.log`, `_3.log`.
- **Do not push and do not rewrite history** until the user has checked the Earth-GRAM licence.

## Ruling 2: 100-300 m wind scoring. APPROVED, future runs only
- Score 100-300 m wind on reported balloon levels only. Fix the rule before the first run it judges.
- Print the old all-levels score beside it for continuity.
- The gap fill stays parked. Do not use this ruling to rescue it.

## Ruling 3: `Questionstoasklater.md`
- Items 1 to 6: the listed defaults stand.
- Item 7 (ONI) is **overridden**: causal ONI, without the future month that is not yet available, is ON for future clean / V4 scoring and for live release.
- Keep the legacy centred ONI side by side only where an apples-to-apples comparison with older V3 cards needs it.

## Notes from the relaying session (not rulings)
- Ruling 2: `task_069` (archive or outbox) has the "line" definition (no wind report within max(15 m, .2 H), `scripts/global/balloon_wind_gaps.py`). It also says the frozen q90 thresholds contain line values, so say in the rule which thresholds go with the new score.
- Ruling 3: in `tempest/ingest/indices.py` the matching function looks like `oni_complete` (last season complete before the month starts). `oni_lag` there is another thing: a plain 3-month lag. Do not apply both to one table; its docstring warns of that.
- Ruling 3: nets trained on centred ONI would get a different input at scoring. Check that before comparing, and label each card with the ONI form used. Not tested here.
- `V3_HANDOVER_2026-12-24.md` section 0 still says D-01 to D-21 are unanswered; D-01 to D-26 are answered.
