# Experimentation guide: a queue that runs for hours without you

User's instruction (2026-12-23): "Make sure to set up tests and expirments, so that this queue can continue for hours even after the usage limit is reached ... so that future sessions default to doing this and can do so with minimal token usage very easily, using already set up infastructure."

**Default for every experiment:** build it, smoke it, then queue it with `scripts/queue/enqueue.sh`. Never run a judge in the foreground and never hold a run open in the session. A detached step keeps running and chains to the next one, even after a usage limit, a closed session or a missed wakeup. The rules themselves are in `docs/plans/HANDOVER_RULES_AND_LOCKS.md`, and they win over this file. This file covers how to apply them cheaply.

## 1. The two commands

```bash
# queue one step (detaches itself; returns at once)
bash scripts/queue/enqueue.sh NAME AFTER TAG OUT 'COMMAND'
# e.g.
bash scripts/queue/enqueue.sh laneE_t23 laneE_t22 s1200 data/kit/v3/upper/laneE/s1200_judge_v1 \
  '.venv/Scripts/python.exe -W ignore scripts/global/v3_s1200_launch_day_judge.py $OUT'

# check the queue (wakeups: run this first, read nothing else unless a line asks for it)
bash scripts/queue/status.sh        # chain.log tail, open steps, STOP lines, live shells, RAM / C: / GPU
```

What one step does, in order. All lines go to `data/kit/v3/gxs/chain.log`.
1. It writes `NAME start`. It refuses a NAME that has already started.
2. It waits for `AFTER done` (default up to 20 h, `WAIT_H`). Use `-` to start at once.
3. It checks disk: C: must have 16 GB free, otherwise it writes `NAME STOP disk`.
4. It runs the full pytest once per TAG at 16 threads to `data/kit/v3/upper/laneE/pytest_TAG_v1.log`. `PYTEST=0` skips it; use that only when no code changed.
5. It runs COMMAND under `nice -n 19` from the repo root, with `$OUT` exported and `CUDA_VISIBLE_DEVICES=-1` unless you set it. COMMAND is skipped if `OUT.json` already exists. Its stdout goes to `OUT.log`.
6. It writes `TAG rc= secs= <last line matching GREP, default "verdict">`, then `NAME done`. The next step starts on that line.

Chain several steps by giving each one the previous NAME as AFTER. Queue them all at once: they wait for each other. To insert a step later, make it wait for the current last step. The older `data/kit/v3/gxs/laneE_tN.sh` launchers (sed copies of each other) write the same `NAME done` lines, so both styles can chain to each other.

GPU step: set `CUDA_VISIBLE_DEVICES=0` in COMMAND. Queue only one heavy GPU step at a time. Check `status.sh` for GPU < 80 °C before you queue.

Dry test of a new chain: `QDIR=<scratch>/q UDIR=<scratch>/q PYTEST=0 bash scripts/queue/enqueue.sh dry_a - x <scratch>/q/x 'echo "x verdict: ok"'`.

**Keep it alive:** also add the step to `scripts/queue/jobs.txt` (same fields as `enqueue.sh`). `bash scripts/queue/keep.sh` starts a detached keeper that restarts listed steps that were killed or stopped; run it once after a reboot. `keep.sh report` prints one result line per listed step. What to do with the results: `docs/plans/QUEUE_AGENT_NOTES.md`.

## 2. How to write an experiment so it can run unattended

Each experiment is one judge script, `scripts/global/v3_sNNNN_<name>_judge.py OUT [--smoke]`:
- **The rule goes in the docstring before the run** (numbers, cells, seeds, CI). Copy the same rule into the plan row (rulebook §6.1).
- **`--smoke`** runs the whole path on a few cases in minutes. Run it in the session (in the background if it takes over a minute) before you queue. A smoke checks the mechanics only; its numbers mean nothing.
- **The script ends with** `print("sN.NNN verdict:", json.dumps({...,"pass": bool, "why": [...]}))`, and it writes `OUT.json` via a `.tmp` file and `os.replace`. That printed line is what `chain.log` keeps, so a wakeup reads only that line.
- **It never overwrites.** It refuses an existing output. A rerun gets a new `_vN` stem.
- **It fails loudly.** A raised error gives `rc!=0` in `chain.log`. Do not catch and print.
- **It fits only on ≤ 2021 and judges on 2022-23 (DEV).** Holdout stations and locked data stay out (rulebook §3).
- If a fit must happen first, put it in the same COMMAND: `test -e fit.npz || python fit.py > fit.log 2>&1; python judge.py $OUT`.

Code under test goes in as an opt-in flag or keyword, and it must be bit for bit when off. Write a `tests/test_v3_sNNNN_*.py` with these checks:
- off equals the default;
- every not-applied case equals off and carries a flag;
- an applied case changes only the intended fields, and the derived values stay finite;
- bad input raises.

Run that file alone first (`pytest -q -x tests/test_v3_sNNNN_*.py`). The queue runs the full suite.

## 3. Per-experiment checklist (keep it short)

1. Mark the plan row (`docs/plans/V3_SPRINT_PLAN.md`) **running**. Insert `**running** (NAME, queued <time> via scripts/queue/enqueue.sh after AFTER: ...). Was: ` in front of the old status.
2. Run the smoke, then the test file, then `enqueue.sh`.
3. Commit the code, test, judge and plan edit by name (§5).
4. Go to the next item. Do not wait for the run.

## 4. Wakeup cycle (every 30 min, minimal tokens)

Prompt template for `ScheduleWakeup(1800)`. Update the step lists each time:

> Wakeup check cycle (V3 sprint §2.10). 1) `bash scripts/queue/status.sh`. 2) Record each new verdict line in 4 places (plan row, MASTER_PLAN §7 next free id, REBUILD_LOCAL_EXPERIMENTS, To-do-Concise). Next ids: <0x..>. 3) Message the peer per finished judge; commit by name after the secret scan; end the reply with skipped/risk lines. 4) Queue now: <steps>. 5) Next to build: <items>. 6) ScheduleWakeup(1800) with this prompt updated.

The four places for a verdict follow rulebook §6.6. To read why a run failed, read `OUT.json` or the tail of `OUT.log`, not the whole log. A `STOP` line means a gate was hit:
- fix the cause (disk, or a missing AFTER);
- queue the step again under a new NAME;
- never delete or edit chain.log lines.

Before the session may hit a limit, queue enough steps to keep the machine busy for hours. Queue the built items in order; each waits for the one before.

## 5. Commit and safety recipe

```bash
git status --porcelain
git add -- <new files by name>            # never -A; never data/, models/, flight_sim_trial/, another session's files
git diff --cached | grep -iE "^\+.*(netid|password|cookie|api[_-]?key|Co-Authored)"   # exit 1 = clean (+ private name pattern)
git commit -m "sN.NNN <what> ; queued as NAME after AFTER" -- <paths>
```

Gates come from rulebook §4:
- at most 16 threads, `nice -n 19`;
- 2 GB RAM free (4 GB for heavy jobs); never kill a job for low RAM;
- C: keeps 15 GB free (16 GB at queue start);
- GPU under 80 °C, and one GPU training at a time.

Stop only processes this session started.

## 6. Where things are

| What | Where |
| --- | --- |
| queue log (shared by all steps and sessions) | `data/kit/v3/gxs/chain.log` |
| step logs | `data/kit/v3/gxs/NAME.out`; results `OUT.json`, `OUT.log`; pytest `data/kit/v3/upper/laneE/pytest_TAG_v1.log` |
| queue tools | `scripts/queue/enqueue.sh`, `scripts/queue/status.sh`, `scripts/queue/lib.sh` (idea tags) |
| judges | `scripts/global/v3_s*_judge.py` |
| rules, locks, limits | `docs/plans/HANDOVER_RULES_AND_LOCKS.md` |
| live plan and rows | `docs/plans/V3_SPRINT_PLAN.md` §2.10 |
