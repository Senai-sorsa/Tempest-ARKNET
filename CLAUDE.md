# Tempest-ARKNET: agent entry point

Read before any action:

1. `docs/plans/HANDOVER_RULES_AND_LOCKS.md`: the rulebook (behavior, research method, locks, machine limits, protocol). It wins over everything except the user's newest message.
2. The newest `docs/plans/V3_HANDOVER_*.md`, now `docs/plans/V3_HANDOVER_2026-12-24.md`: current state and next steps.
3. `docs/plans/V3_SPRINT_PLAN.md` §0-§1: the live plan and its change log (§1.2).

Where things are (full map: `REPO_MAP.md`):
- Run records: `tempest/runinfo.py` writes them to `data/kit/runs.jsonl` and to `<out>.run.jsonl`. Score rows: `data/kit/rebuild/results.jsonl`.
- **Experiments run detached by default, through the dispatcher** `scripts/queue/dispatch.py` (`add`, `status`, `digest`; `start` only on the user's go). Jobs: `scripts/queue/queue.jsonl`, checked by `scripts/queue/validate_queue.py`. Finished work: `data/kit/v3/gxs/queue_digest.md`. How-to: `docs/plans/QUEUE_AGENT_NOTES.md`, `ExpirmentationGuide.md`. `enqueue.sh` and `keep.sh` are retired legacy scripts and must never run alongside `dispatch.py`.
- Two agents: Main follows `.claude/loop.md`; the read-only research partner `claude3` follows `docs/plans/CLAUDE3_RESEARCH_BRIEF.md`. New ideas: `docs/plans/INNOVATION_PLAYBOOK.md`; killed ideas: `docs/ideas/slop_graveyard.jsonl`.
- Queue logs: `data/kit/v3/gxs/` (`chain.log`, `train_/bench_/score_*.log`; `gemq*.sh` there are finished older queues).
- Results narrative: `docs/results/REBUILD_LOCAL_EXPERIMENTS.md`. Experiment ids: `docs/plans/MASTER_PLAN.md` §7.
- Ideas, tried or not: `docs/ideas/ideas.jsonl`. Pattern report: `docs/results/LEDGER_REPORT.md` (rebuild: `bash scripts/ideas_refresh.sh`; how to use it: rulebook §2).

Do not copy rules into this file. Add or change them in the rulebook, following its §0.
