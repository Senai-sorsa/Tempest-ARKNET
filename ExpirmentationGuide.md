# Experimentation guide: a queue that runs for hours without you

User's instruction (2026-12-23): "Make sure to set up tests and expirments, so that this queue can continue for hours even after the usage limit is reached ... so that future sessions default to doing this and can do so with minimal token usage very easily, using already set up infastructure."

**Default for every experiment:** build it, smoke it, then queue it with `scripts/queue/dispatch.py` (§0). Never run a judge in the foreground and never hold a run open in the session. A detached step keeps running and chains to the next one, even after a usage limit, a closed session or a missed wakeup. The rules themselves are in `docs/plans/HANDOVER_RULES_AND_LOCKS.md`, and they win over this file. This file covers how to apply them cheaply.

## 0. The default since 2026-12-24: the dispatcher

```bash
PY=.venv/Scripts/python
$PY scripts/queue/dispatch.py add -h            # one job: id, lane, priority, depends_on, command, out path
$PY scripts/queue/validate_queue.py             # after every batch of new jobs
$PY scripts/queue/dispatch.py start             # detached; keeps the GPU and CPU lanes full
$PY scripts/queue/dispatch.py status            # what runs, waits, failed
$PY scripts/queue/dispatch.py digest            # finished jobs in short form; --ack after you recorded them
```

- `scripts/queue/queue.jsonl` holds the jobs, one JSON object per line. It is read again while the dispatcher runs, so the order can change at any time.
- `scripts/queue/bridge.py` passes work to and from the research partner `claude3`. `bridge.py check-blueprint FILE` checks a new idea, `bridge.py kill-idea` logs a refused one.
- A **new mechanism** needs a blueprint that survived the Crucible before it is queued: `docs/plans/INNOVATION_PLAYBOOK.md`.
- The Main session follows `.claude/loop.md`.

**Retired legacy, never to run alongside `dispatch.py`:** `enqueue.sh`, `keep.sh`, `status.sh` and `jobs.txt` in `scripts/queue/`. The two queues do not see each other's jobs, so together they would overload the machine. The files stay for the record of older runs.

## 1. What one job does

```bash
$PY scripts/queue/dispatch.py add --id X_v1 --idea-id I --plan-row mr.NN --lane cpu_heavy --priority 4_SEC_SCORE \
  --depends-on EARLIER_JOB --out data/kit/v3/q7/X_v1 --cmd '"$DISPATCH_PY" -W ignore scripts/global/X.py $OUT'
```

1. It waits for its place: the number in `priority`, then `order`, then the place in the file; and for every job in `depends_on`.
2. It waits for the machine: a free lane (gpu 1, cpu_heavy 1, cpu_light 2), 16 threads in all, GPU below 80 °C, RAM, and 16 GB free on C:.
3. It runs `cmd` from the repo root with `$OUT` set. The GPU is visible in the gpu lane only. The command must write `$OUT.json`, or name another file with `--artifact`. Its stdout goes to `$OUT.log`.
4. If `$OUT.json` is there already, the job is skipped. Always use a new stem.
5. A crashed or timed-out job is not run again, and its dependents are blocked. Fix it, smoke it, and add it as `_v2` with a new id and a new stem.
6. The full pytest runs as its own job in the `pytest_barrier` lane, alone on the machine.

Queue all steps of a chain at once. A job that must come earlier gets `--front`. After a reboot the dispatcher has to be started again. Everything else about it: `docs/plans/QUEUE_AGENT_NOTES.md` §1.

## 2. How to write an experiment so it can run unattended

Each experiment is one judge script, `scripts/global/v3_sNNNN_<name>_judge.py OUT [--smoke]`:
- **The rule goes in the docstring before the run** (numbers, cells, seeds, CI). Copy the same rule into the plan row (rulebook §6.1).
- **`--smoke`** runs the whole path on a few cases in minutes. Run it in the session (in the background if it takes over a minute) before you queue. A smoke checks the mechanics only; its numbers mean nothing.
- **The script ends with** `print("sN.NNN verdict:", json.dumps({...,"pass": bool, "why": [...]}))`, and it writes `OUT.json` via a `.tmp` file and `os.replace`. The digest shows that verdict, so a wakeup reads only that.
- **It never overwrites.** It refuses an existing output. A rerun gets a new `_vN` stem.
- **It fails loudly.** A raised error gives `rc!=0`, and the digest shows the job as crashed. Do not catch and print.
- **It fits only on ≤ 2021 and judges on 2022-23 (DEV).** Holdout stations and locked data stay out (rulebook §3).
- If a fit must happen first, put it in the same COMMAND: `test -e fit.npz || python fit.py > fit.log 2>&1; python judge.py $OUT`.

Code under test goes in as an opt-in flag or keyword, and it must be bit for bit when off. Write a `tests/test_v3_sNNNN_*.py` with these checks:
- off equals the default;
- every not-applied case equals off and carries a flag;
- an applied case changes only the intended fields, and the derived values stay finite;
- bad input raises.

Run that file alone first (`pytest -q -x tests/test_v3_sNNNN_*.py`). The `pytest_barrier` jobs run the full suite.

## 3. Per-experiment checklist (keep it short)

1. Mark the plan row (`docs/plans/V3_SPRINT_PLAN.md`) **running**. Insert `**running** (JOB_ID, queued <time> in scripts/queue/queue.jsonl). Was: ` in front of the old status.
2. Run the smoke, then the test file, then `dispatch.py add`, then `validate_queue.py`.
3. Commit the code, test, judge and plan edit by name (§5).
4. Go to the next item. Do not wait for the run.

## 4. Wakeup cycle (every 30 min, minimal tokens)

The Main session runs a bare `/loop 30m`, which follows `.claude/loop.md`. In short:
1. `dispatch.py status`, then `dispatch.py digest`. Read nothing else unless a line asks for it.
2. Record each new verdict in the places of rulebook §6.6, then `digest --ack`.
3. Queue the next jobs, run `validate_queue.py`, commit by name.

To read why a run failed, read `$OUT.json` or the tail of `$OUT.log`, not the whole log. Never delete or edit lines of `chain.log`. Keep enough jobs queued for 12 to 24 hours, so that a usage limit stops nothing.

## 5. Commit and safety recipe

```bash
git status --porcelain
git add -- <new files by name>            # never -A; never data/, models/, flight_sim_trial/, another session's files
git diff --cached | grep -iE "^\+.*(netid|password|cookie|api[_-]?key|Co-Authored)"   # exit 1 = clean (+ private name pattern)
git commit -m "sN.NNN <what>; queued as JOB_ID" -- <paths>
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
| finished jobs in short form; history | `data/kit/v3/gxs/queue_digest.md`; `data/kit/v3/gxs/chain.log` |
| results and logs of one job | `$OUT.json`, `$OUT.log` |
| dispatcher, its jobs, its checker | `scripts/queue/dispatch.py`, `scripts/queue/queue.jsonl`, `scripts/queue/validate_queue.py` |
| research partner, blueprints, killed ideas | `scripts/queue/bridge.py`, `docs/plans/INNOVATION_PLAYBOOK.md`, `docs/ideas/slop_graveyard.jsonl` |
| how to work through the queue; routine of the Main session | `docs/plans/QUEUE_AGENT_NOTES.md`; `.claude/loop.md` |
| retired legacy queue, never beside `dispatch.py` | `scripts/queue/enqueue.sh`, `scripts/queue/keep.sh`, `scripts/queue/status.sh`, `scripts/queue/jobs.txt` |
| judges | `scripts/global/v3_s*_judge.py` |
| rules, locks, limits | `docs/plans/HANDOVER_RULES_AND_LOCKS.md` |
| live plan and rows | `docs/plans/V3_SPRINT_PLAN.md` §2.10 |
