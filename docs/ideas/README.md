# Ideas list (`ideas.jsonl`), started 2026-12-21

One JSON object per line, one line per idea: tried or not, adopted or dead. Its job is to stop two mistakes: re-running a closed idea without new evidence, and calling a lever "untried" when it was tried (for example, Student-t `noise_t_nu` was varied in 0w4/0w5; only `noise_t_dims` and `noise_t_clip` were never varied).

To ask an outside model for ideas, start from `GEMINI_BRIEF_TEMPLATE.md` (its answer format maps onto these fields) and take the answer in with `scripts/ideas_intake.py` (below). `bash scripts/ideas_refresh.sh` rebuilds everything; `python scripts/ledger_report.py` alone joins the list to the experiment ledger. Its "Ideas" section shows the ledger pairs for each idea's `levers` / `plan_ids`, and flags an `open` or `in-code` idea that already has pairs.

## Fields

| field | meaning |
|---|---|
| `id` | short unique slug |
| `title` | one line |
| `kind` | training, noise, arch, post, ensemble, data, calibration, scoring, analysis, other |
| `status` | `adopted` (in the recipe of record), `closed` (tested, not adopted), `in-code` (switch exists, never screened on V3), `open` (proposed, not built), `parked` (blocked or deferred), `out-of-scope` (not the V3 0-18 km generator) |
| `mechanism` | why it might help, in one sentence |
| `targets` | the score cells it should move (names as in `docs/results/LEDGER_REPORT.md`) |
| `levers` | config keys in `tempest/generator/train.py` DEFAULTS, or `script:<name>` for post steps |
| `plan_ids` | MASTER_PLAN §7 row ids (0xx) that tested it |
| `evidence` | short history with verdicts |
| `sources` | where it came from: a repo path, or `downloads:<file name>` for the user's own idea files (not in the repo) |
| `reason` | why a closed or parked idea stopped, one tag: no_gain, noise_level, confounded (the test did not isolate it, so not a clean negative), regression, tail_regression, spread_collapse, stack_fail, no_shared_basin, not_capacity_limited, already_calibrated, overlap, deferred, blocked, untested, unclear; empty for live ideas |
| `next_variant` | the variant still owed (the untested arm, or the clean re-test of a confounded one); empty when none. LEDGER_REPORT §8c lists them |
| `source` | where the idea came from, one word: `repo`, `downloads`, `chat` or `gemini` (backfilled from `sources` on 2026-12-21) |
| `issues` | the `iss.NN` ids from `issues.jsonl` the idea targets; empty until a session links it. LEDGER_REPORT §17 lists unlinked ideas whose targets match an issue cell |

## Issues list (`issues.jsonl`)

The main problems the plan works on, one per line, so every idea can name the problem it targets. The log-analysis session fills and updates it; it was seeded on 2026-12-21 with the six hard cells of LEDGER_REPORT §3b (iss.01-06), with `plan_now` left empty.

| field | meaning |
|---|---|
| `id` | `iss.NN` |
| `title` | the problem in one line |
| `cell` | the score cell (named as in LEDGER_REPORT) or the symptom, for a bug or a process issue |
| `evidence` | LEDGER_REPORT sections, pair names or plan row ids |
| `plan_now` | what the plan already does about it (row ids) |
| `status` | `open`, `in-progress`, `resolved` or `parked` |

`python scripts/ledger_report.py` checks both files (an idea naming an unknown issue fails) and writes §17: each issue with its ideas, their pairs and plan verdicts.

## Killed ideas (`slop_graveyard.jsonl`)

Ideas that must not come back under a new name, one per line. Add with `python scripts/queue/bridge.py kill-idea`, never by hand. The gates and kill codes are in `docs/plans/INNOVATION_PLAYBOOK.md` §4. A tested idea with an unfair test does not go here: it stays in `ideas.jsonl` with `reason: confounded`.

| field | meaning |
|---|---|
| `id`, `title` | short unique slug, one line |
| `code` | `KILL_GRAVEYARD`, `KILL_SLOP`, `KILL_POSTHOC_OR_BLOAT`, `KILL_MATH_OR_LEAK` or `KILL_UNTESTABLE` |
| `kind` | `TRUE_DEAD_END` (failed or cannot work: hard ban), `HIDES_BACKUP` (covers a fault; plan row mr.77), `SUPERSEDED` (a better form is live), `KILLED_ON_PAPER` (stopped by the critic) |
| `evidence` | `repo` (own runs), `handoff` (tests of an outside kit, not repeated here), `paper` (argued, not run) |
| `reason`, `salvage` | why it died; the small part worth keeping |
| `reopen_if` | what has to change before it may come back |
| `source`, `date` | where it came from, when it was logged |

## Taking in an outside answer (Gemini)

`python scripts/ideas_intake.py ANSWER.json` (or a markdown table) is a dry run: it refuses ideas with no issue id or an unknown one, holds duplicates (same lever, or a title or mechanism that reads like an idea in this list or in `V3_CLOSED_IDEAS.md`), and prints draft plan rows with the pass rule and seed rule for the plan's session section. Add `--apply` to append the new ideas as `open`, `source: gemini`, `sources: ["gemini:<file>"]`. A held duplicate is not lost: if it is really a new dose or variant, add it to the old idea's `next_variant` by hand.

## Adding or changing an idea

Edit the line by hand. When a row closes, set `status` and `plan_ids` and add the verdict to `evidence`. Reopening a `closed` idea needs a reason in `evidence` (a new input, a new target, or a bug in the old test). The older idea lists this file was built from stay where they are: `archive/docs/plans/` (INNOVATIVE_IDEAS, ADDITIONAL_IDEAS_V2, MODEF_IDEAS), `docs/notes/` (Almost ideas, Secondary ideas, Innovative idea review, Wind and rule-fix ideas), `docs/research/FUTURE_OPTIONS.md` and `docs/plans/V3_CLOSED_IDEAS.md`. Not every item in them is copied here. V2-era Mode F, launch-day and rocketry items were left out.
