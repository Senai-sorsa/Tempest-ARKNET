# Repo map: where everything is (2026-12-23)

**On the `gemini-research` branch** some paths below differ, because large and local files are left out:

| Path in the working repo | On this branch |
|---|---|
| `data/kit/ledger.jsonl`, `data/kit/plan_rows.jsonl` | `docs/results/evidence/` |
| `data/kit/rebuild/results.jsonl` | `data/condensed/results_latest.csv.gz` (latest rows) |
| `data/kit/runs.jsonl` | present |
| run logs and queue scripts, such as `data/kit/v3/gxs/*.log` | packed in `bundles/`; find them in `bundles/INDEX.csv` |
| large arrays in `data/` | summaries in `data/condensed/` (see `DATA_GUIDE.md`) |
| `data/raw/`, `models/`, `out/` | not here |

Only on this branch: `bundles/`, `data/condensed/`, and the root files `RESEARCH_BRIEF.md` (current state),
`TRIED.md` (ideas with verdicts), `ROADMAP.md` (stages), `GEMINI.md` (known non-bugs) and `DATA_GUIDE.md` (data).

This file lists every top-level folder, grouped by job, with its entry file and its state:
**live** (used now), **legacy** (still imported or cited, so it stays put, but no new work goes there),
**frozen** (part of a handed-off kit; change only with the user) or **archive** (kept for history only).
`tests/test_repo_map.py` fails if a tracked top-level folder is missing from this file.

Why the code folders were not regrouped into new top-level folders: the four Python packages
(`tempest`, `tempest_weather`, `tempest_weather_v2`, `tempest_arknet`) are named in `pyproject.toml`,
the `tempest` CLI and pytest `testpaths`. They are also imported in about 250 files. `new_plan_kit/`
and `docs/plans/GLOBAL_PLAN.md` are named by path in about 480 more. Moving them would break imports,
the frozen Grace kit (s1.64) and every older note that cites a path. The groups below do the same job
without moving anything.

## Where is X (start here)

| You want | Go to |
|---|---|
| Rules, locks, research method | `docs/plans/HANDOVER_RULES_AND_LOCKS.md` |
| The live plan and its change log | `docs/plans/V3_SPRINT_PLAN.md` §0-§1 (log: §1.2) |
| Current state and next steps | `docs/plans/V3_HANDOVER_2026-12-24.md` (always the newest `docs/plans/V3_HANDOVER_*.md`) |
| Index of all plans (live, kept, archived) | `docs/plans/README.md` |
| Experiment ids (`0wi`, `AV19`, ...) | `docs/plans/MASTER_PLAN.md` §7 |
| Closed ideas and why | `docs/plans/V3_CLOSED_IDEAS.md` |
| Every idea, tried or not, with its evidence | `docs/ideas/ideas.jsonl` (schema: `docs/ideas/README.md`) |
| How a new idea is found, written down, attacked and tested (both agents) | `docs/plans/INNOVATION_PLAYBOOK.md` |
| Killed ideas with kill code and the part worth saving | `docs/ideas/slop_graveyard.jsonl` (add: `scripts/queue/bridge.py kill-idea`) |
| Main issues the plan works on (iss.NN), which ideas target them | `docs/ideas/issues.jsonl`; LEDGER_REPORT §17 |
| Pattern report (levers, hard cells, gate noise, ideas vs ledger) | `docs/results/LEDGER_REPORT.md` (made by `scripts/ledger_report.py`) |
| Findings and next steps of the 2026-12-21 analysis; the research reports behind it | `docs/results/LOG_ANALYSIS_2026-12-21.md`; `docs/ideas/deep_research_2026-12-21/` |
| Results narrative | `docs/results/REBUILD_LOCAL_EXPERIMENTS.md`; V2 era: `docs/results/ALL_EXPERIMENTS.md` |
| Recipe configs of record (GX25b) | `configs/rebuild/gxs_lr4nf4k_s100.toml` (and `_s200`, `_s300`) |
| Training loop and every lever with its default | `tempest/generator/train.py` (`DEFAULTS`) |
| Recipe post-processing runtime | `tempest/output/v3_post.py` (test: `tests/test_v3_post.py`) |
| Bench and scoring | `scripts/global/rebuild_bench.py`, `scripts/global/rebuild_exp.py`, gate: `scripts/global/v3_e_score.py` |
| Shipped global runtime (no torch) | `tempest/output/global_atmosphere.py` -> `tempest_arknet/api.py`; `tempest/runtime/` |
| Queue logs and results | `data/kit/v3/gxs/` (not in git): `data/kit/v3/gxs/queue_digest.md` = finished jobs in short form, `data/kit/v3/gxs/chain.log` = history |
| Queue an experiment so it runs past usage limits (default) | `scripts/queue/dispatch.py add / start / status / digest`; the jobs: `scripts/queue/queue.jsonl`, checked by `scripts/queue/validate_queue.py`; how-to: `ExpirmentationGuide.md` |
| Talk to the research partner `claude3`; check a blueprint | `scripts/queue/bridge.py`; briefs: `.claude/loop.md` (Main), `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` |
| Retired legacy queue: must never run alongside `scripts/queue/dispatch.py` | `scripts/queue/enqueue.sh`, `scripts/queue/keep.sh`, `scripts/queue/status.sh`, `scripts/queue/jobs.txt` (kept for the record; `scripts/queue/lib.sh` holds the shell helpers they and the old `gemq*.sh` share) |
| Work through finished jobs and queue the next ones | `docs/plans/QUEUE_AGENT_NOTES.md`; `scripts/queue/dispatch.py digest`; after a reboot `scripts/queue/dispatch.py start` |
| Run records (who ran what, git state, args) | `tempest/runinfo.py` -> `data/kit/runs.jsonl` and `<out>.run.jsonl` (not in git) |
| Paired-change ledger | `scripts/ledger_build.py` -> `data/kit/ledger.jsonl` (not in git) |
| Every written plan row with verdict, levers, ideas, reason tags | `scripts/plan_rows.py` -> `data/kit/plan_rows.jsonl` (not in git; LEDGER_REPORT §12) |
| Verdicts said in past chats, checked against the plans | `scripts/chat_results.py <transcript dirs>` -> `data/kit/chat_results.jsonl` (not in git; LEDGER_REPORT §13) |
| Rebuild all of the above in one go | `bash scripts/ideas_refresh.sh` |
| The same evidence, committed (for a clone without `data/`) | `docs/results/evidence/ledger.jsonl`, `docs/results/evidence/plan_rows.jsonl` (made by `scripts/evidence_export.py`) |
| Brief for an outside model (Gemini) asked for ideas; scan before sending | `docs/ideas/GEMINI_BRIEF_TEMPLATE.md`; `python scripts/evidence_export.py --scan FILE` |
| Take the answer in (issue check, duplicates, draft plan rows) | `python scripts/ideas_intake.py ANSWER.json` (`--apply` to add) |
| Tag a run with the idea it tests | `idea <id>` in a queue script (`scripts/queue/lib.sh`) or `TEMPEST_IDEA=<id>`; `tempest/runinfo.py` records it and `ledger_build` links the pairs |
| Score rows | `data/kit/rebuild/results.jsonl` (not in git) |
| Open questions for the user | `Questionstoasklater.md`; short to-do list: `To-do-Concise.md` |

## Groups

### Runtime and deployment (what users install and run)

| Folder / file | State | What it is | Entry |
|---|---|---|---|
| `tempest_arknet/` | live | public API and Monte Carlo draws for the shipped global model | `tempest_arknet/api.py` |
| `tempest/runtime/`, `tempest/output/` | live | torch-free runtime pieces, router, output writers | `tempest/output/global_atmosphere.py` |
| `tempest_weather_v2/` | legacy | V2 site tool; still provides the `tempest` CLI (`pyproject.toml`) | `tempest_weather_v2/cli.py` |
| `tempest_weather/` | legacy | V1 package, still imported by V2 code | `tempest_weather/` |
| `examples/` | live | runnable quickstart | `examples/monte_carlo_quickstart.py` |
| `pyproject.toml`, `uv.lock` | live | package definition, CLI, test paths, locked deps | |
| `requirements-grace.txt` | frozen | cluster install list for the Grace kit (s1.64) | |
| `bundle_git_hash.txt`, `tempest_g_bundle.tar.sha256` | frozen | commit and checksum of the global data bundle (`docs/global/BUNDLE.md`) | |

### Training and modelling

| Folder | State | What it is | Entry |
|---|---|---|---|
| `tempest/` | live | core package: ingest, profiles, generator, calibrate, scoring, output (one subfolder per stage) | `tempest/README.md` |
| `configs/` | live | TOML settings. `configs/rebuild/` = V3 (`gxs_*` is the current series); `configs/s25/` = New_Plan §25 arms; top level = V2 generator and region configs | `configs/README.md` |
| `scripts/` | live | hand-run scripts and job queues; `scripts/global/` = V3 global work | `scripts/README.md` (prefix index at the end) |
| `new_plan_kit/` | legacy | step scripts for `archive/New_Plan.md` (V2 era); still imported by `paper/` and some scripts | `new_plan_kit/README.md` |

### Evaluation and comparison

| Folder | State | What it is | Entry |
|---|---|---|---|
| `tests/` | live | pytest suite for `tempest/` and scripts (`.venv/Scripts/python -m pytest`) | |
| `results/` | live (append only) | committed result folders from the global stages (G1-G5, H9, MF_global, realism) | `results/README.md` |
| `flight_sim_trial/` | legacy | rocket flight-sim validation (apogee and landing sensitivity); read by a few scripts | `flight_sim_trial/README.md` |
| `paper/` | live | Earth-GRAM comparison figures and the scripts that draw them | `paper/README.md` |
| `notebooks/` | legacy | Colab instructions for the ARCO-ERA5 fill and WeatherBench 2 | `notebooks/README.md` |

### Documentation

| Folder / file | State | What it is | Entry |
|---|---|---|---|
| `docs/` | live | all written docs, by type: `plans/`, `results/`, `ideas/`, `notes/`, `research/`, `reviews/`, `specs/`, `global/`, `final_test*/`, `pages/` (site) | `docs/README.md` |
| `README.md` | live | project overview and code map | |
| `CLAUDE.md` | live | entry point for AI sessions (points to the rulebook) | |
| `REPO_MAP.md` | live | this file | |
| `Questionstoasklater.md`, `To-do-Concise.md` | live | questions for the user; short to-do list (cited by the rulebook) | |
| `ATTRIBUTION.md`, `LICENSE` | live | data and code credits, license | |
| `archive/` | archive | old plans, logs and scripts, each under its old path | `archive/README.md` |

### Data and outputs (not in git; on this machine only)

| Folder | What it is |
|---|---|
| `data/` | raw downloads (`data/raw/`, some locked: see the rulebook §locks), built stores, and `data/kit/` (run records, ledger, bench files, queue logs) |
| `models/` | trained weights (`.pt`, `.onnx`) |
| `out/` | scratch outputs of older scripts |

These folders are git-ignored, so they have no backup through git. Never overwrite a file in them; write a new tag.
