# docs/plans index (2026-12-21)

Read in this order. Files stay where they are; "historical" files are kept because other files link to them.

## Live
| file | what it is |
|---|---|
| `HANDOVER_RULES_AND_LOCKS.md` | **The rulebook**: behavior, research method, locks, machine limits, protocol. Read first. |
| `V3_HANDOVER_2026-12-24.md` | The newest state handover: what is done, what is next. |
| `INNOVATION_PLAYBOOK.md` | How a new idea is found, written as an 8-field blueprint, attacked and tested. |
| `QUEUE_AGENT_NOTES.md`, `CLAUDE3_RESEARCH_BRIEF.md` | How Main works the queue; the brief of the research partner `claude3`. |
| `DECISIONS_FOR_USER.md` | Open questions for the user, each with a default. |
| `V3_SPRINT_PLAN.md` | The live plan: rows s1.NN / g.NN / s2.NN, change log in §1.2. |
| `MASTER_PLAN.md` | §7: every experiment id (0xx), with its rule and verdict. |
| `V3_CLOSED_IDEAS.md` | Closed ideas with reasons; reopen one with evidence. |
| `V3_BUG_LEDGER.md` | Known bugs and their status. |
| `V3_ADDITIONAL_BREAKTHROUGH_REVIEW.md` | The GX25b review (SimSchaake u/v high, opt-in E_WORSE_ALL gate). |
| `V3_GRACE_HANDOFF.md`, `V3_GRACE_FREEZE_s1_64.json`, `V3_GRACE_PARITY_s1_63.txt`, `V3_GRACE_PAYLOAD_DRYRUN_s1_62.txt` | Frozen Grace kit (s1.64, `e39d3c9`). Changes only with the user. |
| `V3_SHIPPING_GATE.md` | Bundle manifest and CI targets. |
| `DATA_TO_GET.md` | Data wish list (downloads only when needed; C: keeps 15 GB free). |

Pattern evidence: `docs/results/LEDGER_REPORT.md`, rebuilt with `bash scripts/ideas_refresh.sh` (ledger, plan rows, chat cross-check, report, and the committed copies in `docs/results/evidence/`). How to use it: rulebook §2 "How to find the next idea with the tools".

Ideas, tried or not, with evidence: `docs/ideas/ideas.jsonl`. Where everything else is: `REPO_MAP.md` (root).

## Kept here but not live (other files read them by path)
- `GLOBAL_PLAN.md`: the pre-V3 global plan. `results/MF_global/snapshot.sh` reads it and about 330 files cite it.
- `FREEZE_CHECKLIST_DRAFT.md`: executed 2026-12-12; `scripts/q3_kinks.py` (check K9) reads it.
- `V3_YEAR_SCAN.md`: output of `scripts/v3_year_scan.py`.

## Archived 2026-12-21 (now under `archive/docs/plans/`, same file names)
V3 reference: `V3_FINAL_PLAN.md`, `V3_WORKPLAN.md`, `V3_PHYSICS_LEDGER_REVIEW.md`, `V3_PRE_GRACE_REVIEW_FOR_GEMINI.md`.
Pre-V3: `REBUILD_PLAN.md`, `LAUNCH_PLAN.md`, `DATA_PHASE_PLAN.md`, `FINISHING_PLAN.md`, `COMPARISON_TEST_PLAN.md`,
`validation_formatting_flight_sim_integration_spec.md`. A comment or note that cites `docs/plans/<name>` for one
of these means `archive/docs/plans/<name>`.
