# Documents: index

Live documents only. Superseded plans, old handovers and old loop logs are in [`../archive/`](../archive/README.md), at the same path they used to have (for example `docs/plans/V3_WORKPLAN.md` is now `archive/docs/plans/V3_WORKPLAN.md`).

**What is happening now:** [plans/README.md](plans/README.md) (reading order), then [plans/V3_SPRINT_PLAN.md](plans/V3_SPRINT_PLAN.md) (the live plan) and the newest `plans/V3_HANDOVER_*.md`.

## Plans (`plans/`): live

| File | What it is |
|---|---|
| [HANDOVER_RULES_AND_LOCKS.md](plans/HANDOVER_RULES_AND_LOCKS.md) | The rulebook: behavior, research method, locks |
| [V3_SPRINT_PLAN.md](plans/V3_SPRINT_PLAN.md) | **The live plan**: rows s1.NN / g.NN / s2.NN, change log §1.2 |
| [V3_HANDOVER_2026-12-21.md](plans/V3_HANDOVER_2026-12-21.md) | Newest state handover |
| [MASTER_PLAN.md](plans/MASTER_PLAN.md) | §7 is the experiment table (row ids) |
| [V3_CLOSED_IDEAS.md](plans/V3_CLOSED_IDEAS.md) | Closed ideas with reasons (reopenable with evidence) |
| [ideas/ideas.jsonl](ideas/ideas.jsonl) | Every idea, tried or not, with status and evidence ([ideas/README.md](ideas/README.md)) |
| [V3_BUG_LEDGER.md](plans/V3_BUG_LEDGER.md) | Handoff-kit bugs checked against this branch |
| [V3_ADDITIONAL_BREAKTHROUGH_REVIEW.md](plans/V3_ADDITIONAL_BREAKTHROUGH_REVIEW.md) | GX25b review |
| [V3_GRACE_HANDOFF.md](plans/V3_GRACE_HANDOFF.md) | Manual Grace run (frozen kit s1.64) |
| [V3_SHIPPING_GATE.md](plans/V3_SHIPPING_GATE.md) | Bundle manifest and CI checks (targets) |
| [DATA_TO_GET.md](plans/DATA_TO_GET.md) | Data wish list |

## Plans (`plans/`): kept in place, not live

| File | Why it stays here |
|---|---|
| [GLOBAL_PLAN.md](plans/GLOBAL_PLAN.md) | Global model G0-G5; read by `results/MF_global/snapshot.sh` and cited by ~330 code files |
| [FREEZE_CHECKLIST_DRAFT.md](plans/FREEZE_CHECKLIST_DRAFT.md) | Executed 2026-12-12; `scripts/q3_kinks.py` (K9) reads its hash table |
| [V3_YEAR_SCAN.md](plans/V3_YEAR_SCAN.md) | Output of `scripts/v3_year_scan.py` |

## Plans: archived 2026-12-21 (`archive/docs/plans/`)

V3 reference: `V3_FINAL_PLAN.md`, `V3_WORKPLAN.md`, `V3_PHYSICS_LEDGER_REVIEW.md`, `V3_PRE_GRACE_REVIEW_FOR_GEMINI.md`, `REBUILD_PLAN.md`.
Pre-V3: `FINISHING_PLAN.md`, `COMPARISON_TEST_PLAN.md`, `LAUNCH_PLAN.md`, `DATA_PHASE_PLAN.md`, `validation_formatting_flight_sim_integration_spec.md`.
Older plans and idea lists archived 2026-12-17 are listed in [`../archive/README.md`](../archive/README.md).

## Other folders

| Folder | What is in it | Start with |
|---|---|---|
| [`results/`](results/) | Results, experiment write-ups, weaknesses; `results/logs/` = run logs written by scripts | [REBUILD_LOCAL_EXPERIMENTS.md](results/REBUILD_LOCAL_EXPERIMENTS.md), [WEAKNESSES.md](results/WEAKNESSES.md), [FINAL_REPORT.md](results/FINAL_REPORT.md), [EARTHGRAM_COMPARISON.md](results/EARTHGRAM_COMPARISON.md) |
| [`specs/`](specs/) | Technical specs for single parts | [atmosphere-outputs.md](specs/atmosphere-outputs.md) |
| [`global/`](global/) | Cluster bundle and global results format | [BUNDLE.md](global/BUNDLE.md) |
| [`data/`](data/) | What is downloaded, download lists; `data/colab/` = steps the user runs in Colab | [DATA_NEEDS.md](data/DATA_NEEDS.md) |
| [`reviews/`](reviews/) | `external/` = outside reviews as received; `triage/` = our verdicts on them; `internal/` = own audits | [triage/](reviews/triage/) |
| [`research/`](research/) | Background research and idea backlog | [FUTURE_OPTIONS.md](research/FUTURE_OPTIONS.md) |
| [`notes/`](notes/) | The user's working notes and idea lists (read as data) | [Useful results.md](notes/Useful%20results.md) |
| [`final_test/`](final_test/), [`final_test_2026h2/`](final_test_2026h2/) | Outputs written by `scripts/final_test.sh` / `final_test_2026h2.sh` (read by `scripts/final_report_tables.py`; do not move) | [final_test/tables.md](final_test/tables.md) |
| [`paper/`](paper/) | Paper guide | [PAPER_GUIDE.md](paper/PAPER_GUIDE.md) |
| [`templates/`](templates/) | Pad observation template | [pad_observations.csv](templates/pad_observations.csv) |
| `index.html`, `pages/`, `assets/`, `labs/`, `tests/` | Documentation website (GitHub Pages) and lab notebooks | [index.html](index.html) |

[AI_MISTAKES_CHECKLIST.md](AI_MISTAKES_CHECKLIST.md): checklist of past agent mistakes; read before big changes.

Root files that stay at the repo root: `To-do-Concise.md` (read by `scripts/q3_kinks.py`), `Questionstoasklater.md`, `bundle_git_hash.txt` and `tempest_g_bundle.tar.sha256` (cluster bundle records).

Folder layout history (moves on 2026-11-06 and 2026-11-22): see the old index, [`archive/docs/README_2026-11-22.md`](../archive/docs/README_2026-11-22.md).
