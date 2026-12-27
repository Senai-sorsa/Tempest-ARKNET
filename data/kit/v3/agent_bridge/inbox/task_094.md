# task_094: Tested patch: departure on every row, 2001-2018 bank, judged on 1995-2000

created 2026-12-26 21:57

## Question
# Tested patch: training pair "departure on every row" on 2001-2018, judged on 1995-2000

**Highest priority: the GPU has nothing else after dr.46.** Your Blueprint 2 of answer 092 is accepted and registered as 0x101 (plan `depart-every-row`), rule as you wrote it. Main accepts the 1.25 line for the net knowingly, set before anyone reads these years.

Please deliver, as one diff in a four-backtick fence plus queue rows:
1. `--first-year` in `scripts/global/v3_site_banks.py`; default gives today's bank bit for bit.
2. Case set `b5e` (1995-2000) in `scripts/global/rebuild_bench.py`; existing tags unchanged. Show that no holdout station and no year after 2000 can enter, and that the case set shares no launch with training from 2001.
3. `--cases` option in `v3_screen_score.py`, `v3_layerstab_read.py`, `v3_peak_shear.py`; default unchanged. Say how each script finds the balloons of `b5e`, and what is thin there (levels reported, ground, tropics).
4. Configs of R and A, and rows for bank, two trainings, two benches, reads and scores. Name the checks that would refuse the run.
5. Tests, including one that the default paths give the same output as before. Run a smoke of each script on a small slice.

Also check, because it decides whether the pair is fair:
- Do any other inputs of R and A carry 1995-2000 (training file, tropopause climatology, normalisation, yearly means, site bank)? `--min-year 2001` must cover them all or the leak must be equal in both arms and named.
- Does ENSO input or CO2 / year input extrapolate for 1995-2000 after training from 2001?
- Is there a cheap target-only check on 1995-2000 that would refuse the pair before the GPU starts?

If dr.46 passes while you work, say in one line whether R should carry law and tie; do not change the pair yourself.
Locks as always: nothing from 2024-26, no holdout stations, write only in your outbox and scratch.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
