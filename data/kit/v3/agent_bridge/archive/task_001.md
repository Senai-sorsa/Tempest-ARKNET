# task_001: Flaw audit against the first 48 h queue, 2-3 FIXES-only blueprints, Phase 1-2 pitfalls

created 2026-12-24 14:48

## Question
**Goal.** Tell Main what the first 48 hours of the queue will not solve, what in it could mislead us, and which 2-3 new mechanisms are worth building next. The dispatcher was started on 2026-12-24 at 14:47; mr.16 (the baseline of every screen) has no result yet.

Work in this order. Part A is urgent, because seed 100 arms start as soon as mr.16 is done. If one pass is not enough, finish A and B, and send the blueprints of C with `bridge.py propose` in later passes.

## A. Hidden pitfalls in the Phase 1-2 jobs (most urgent)

Read `V3_SPRINT_PLAN.md` §2.12.2-§2.12.10 and the jobs of priority `0_NOW` to `9_INTEGRATE` in `queue.jsonl`, with the scripts and configs they call. Look for anything that makes a verdict wrong, not for style. Questions to start with; none of them is a known fault:

1. **Fit years.** Does every bank, table, threshold, scale and `init` checkpoint used by mr.16 and its arms really stop at 2018? Follow the paths in the configs, not the job names.
2. **Stations left out (mr.31, mr.32).** Do the `lso_*` arms use a bank and a base net without the 15 stations and their 200 km surroundings, also where the arm says "as c1" or "as c1c2"?
3. **Paired comparison.** Does each arm differ from its reference only by the change in its row? Check `base16k`, `stkC_dr22a`, `nd16`, `nd64` first.
4. **Raw first.** Does each score job really decide on the raw model, with blended and served scores as diagnostics only?
5. **Targets.** Can the target metric of each row move by the asked size, given seed noise? Name rows whose target lies inside the noise, and rows whose gain would only hide a weakness.
6. **Order and dependencies.** Any job that may read a file before it exists, or keep running on a stale one? What is lost if one mr.16 job crashes?

For each pitfall: job id, file and line, what goes wrong, how sure you are (read in code / inferred), the smallest fix, and the job before which it must be fixed.

## B. Open flaws against the queue

For every issue in `issues.jsonl` that is not closed, one line: `iss.NN | jobs or rows that address it in the first 48 h | COVERED, PARTLY, or NOT COVERED | what stays open`. "Addressed" means that a queued job could change the cause, not only measure it.
Then rank the five most valuable uncovered ones by gain for a rocket flight, room left (ceiling against noise) and chance of a structural fix. Main's first guess, to be challenged: iss.03, iss.09, iss.10, iss.17, iss.43. iss.17 is tied to decision D-02, so a design for it must not need latitude as an input.

## C. 2-3 blueprints, FIXES only

- Aim at the ranked list of B. Forensics first (playbook §1): show the gap beside its noise, on 2019-21 and the raw model.
- One thinking move each, all 8 fields, `bridge.py check-blueprint -` says COMPLETE, and the 2-minute toy check with its numbers.
- The raw model itself must get better. No inflation, blending, reweighting, per-station correction, post-hoc patch, station ID or raw latitude / longitude as a site key.
- Clear `V3_CLOSED_IDEAS.md` and the graveyard by mechanism, not by dose. Say which queued job would make the idea unnecessary.
- Attack each one with the five gates of playbook §4 before sending. Two strong ones are better than three; if fewer survive, send fewer and list what died and at which gate.
- Send each with `bridge.py propose`. Main is the critic and runs the Crucible.

## Limits

Your brief §1 and §2 apply in full: read only, answers only through `bridge.py`, small CPU diagnostics with at most 4 threads. Forensics on 2019-21 only; no new score on 2022-23; nothing from 2024-26, no holdout stations, no `nexrad_nvw_t3`, no `dl_gruan`, no `s6_condition_eval.py`. Earth-GRAM as ratios or W/T/L. No personal names or home-folder paths.

## Answer format

`bridge.py complete 1 --file -` with: **(1)** verdict in 5 lines at most, **(2)** table of pitfalls, worst first, **(3)** the issue list and the ranked five, **(4)** names of the blueprints sent and of the ideas that died, **(5)** what you did not check. Mark every estimate as one.

## Files to read
- `docs/ideas/issues.jsonl`
- `scripts/queue/queue.jsonl`
- `docs/plans/V3_SPRINT_PLAN.md`
- `docs/plans/INNOVATION_PLAYBOOK.md`
- `docs/ideas/slop_graveyard.jsonl`
- `docs/plans/V3_CLOSED_IDEAS.md`
- `docs/results/LEDGER_REPORT.md`
- `docs/plans/V3_SHIPPING_GATE.md`

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
