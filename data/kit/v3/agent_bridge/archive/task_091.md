# task_091: Patches for D-32 (guards at reported heights) and D-33 (several places in one forecast run)

created 2026-12-26 19:53

## Question
# Two small patches after the user's rulings on D-32 and D-33 (both: yes, 2026-12-26)

Take this before the open research packets: it is short, and later goal-2 tables wait for part 1. No repo edits, no git: answer with two separate diffs plus tests, as in 077.

## Part 1: D-32, goal-2 guards at reported heights
File `scripts/global/v3_goal2_table.py`; your method and numbers are in answer 083 (section on 250 m steps and low Ri).
- Guards 1 (wind steps) and 2 (low Ri): print the same-heights ratio beside today's ratio. The same-heights one decides `guard_met`. The JSON keeps both, named clearly.
- Ruling: future tables only. The recorded table 0xde stays as written, so give an option that reproduces its old reading exactly.
- Build the mask of reported heights once, into a versioned file with a hash, as `scripts/global/reported_wind.py` does; refuse to overwrite; 2019-21 only, holdout places refused. Members and balloons get the same treatment, and so does the Earth-GRAM reference.
- Only the guards change. Scores, wins and losses must stay identical: show that.
- Reproduce your 1.05 [.99, 1.10] and 4.56 for arm I. Say so if they differ.
- Earth-GRAM: ratios or W/T/L only, never an absolute value.

## Part 2: D-33, several places in one forecast run
`GlobalForecast.sample_places` (`tempest/output/global_forecast.py`) already ties by default, but `tempest_arknet/api.py` takes one place per call (see the functions near lines 582 and 1674).
- Propose the smallest public call for several places. It uses the tie by default and has a switch for separate seeds.
- One place alone must stay bit for bit as now, through every existing call.
- State what happens to the layers that the API adds after `sample()` (station climatology, router, balloon layers): do they keep the tie, or break it?
- State what happens for mix bundles and for places whose run start differs.
- Change "opt-in" in the `sample_places` text to the new status.
- Tests: one place unchanged, order of places, a repeated place, the switch.

## Answer
Diffs with the line-end note, tests run and their result, what you could not check, and any reason not to apply either patch.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
