# Outside-model research brief: template (added 2026-12-21, 0wl)

Use this outline to build a brief for an outside model, such as Gemini, that is asked for new ideas. Write the filled brief in the scratchpad or `docs/reviews/` with a new name, and never overwrite an old brief.

## Steps

1. Run `bash scripts/ideas_refresh.sh` so `docs/results/LEDGER_REPORT.md` is current.
2. Fill sections A-H below from the sources named in each one. Copy numbers as relative changes (%) or W/T/L counts only.
3. Run the scan. Fix every line it flags, or say in the brief why the line is safe:
   `python scripts/evidence_export.py --scan <brief file>`
   It flags emails, user folders, secret-looking lines and Earth-GRAM lines that carry a bare number. It also checks the private patterns from the local pre-commit hook. If it prints "private identifiers are NOT checked", check those by hand.
4. Send nothing else with the brief: no data files, no `data/kit/` copies and no chat text.

## What must never go in a brief

- Absolute Earth-GRAM numbers, or a raw CRPS next to a GRAM ratio on the same subset. Ratios and W/T/L counts only.
- Any 2024, 2025 or 2026 result, and anything from locked data or holdout stations.
- Personal details: names, emails, user folders and allocation numbers. Also no tokens, cookies or config secrets.
- Quotes from chat transcripts. Give the verdict and the relative number instead.

## Outline

**A. Goal and metric.** Say what the model makes (an ensemble of 0-18 km profiles of u, v and T), how it is scored (CRPS per variable and band, threshold-weighted CRPS, variogram), and the gate rule from `scripts/global/v3_e_score.py`. A change FAILs if any crps or tw cell is more than 0.5 % worse with the CI above 0. It PASSes if a target cell is better with the CI below 0. Anything else is a TIE. Give the seed rule from rulebook §6.4.

**B. Locks.** Copy them in short form from rulebook §3: data years, no holdout, no final test, and the Earth-GRAM rule. An idea that needs a lock broken is out of scope; ask the model to say so rather than propose it.

**C. Where we stand.** Hard cells from LEDGER_REPORT §3b and §11, with their relative gap to the reference (ratios only). Add the seed noise band per cell from §2, so the model knows how big a change must be to count.

**D. What was tried, per lever.** Use LEDGER_REPORT §5 (one-lever results), §9 (doses tried) and §10 (stacking), with one line per lever: values tried and the verdicts. Then list the levers never varied, from §6.

**E. Closed ideas, with reasons.** List the closed ideas from `docs/ideas/ideas.jsonl` with their `reason`, plus `docs/plans/V3_CLOSED_IDEAS.md`. Mark the ideas whose reason is `confounded`: they were not cleanly tested, and their `next_variant` is still owed (LEDGER_REPORT §8c). Name the fragile verdicts (§14) as uncertain, not settled.

**F. What is planned now.** Use LEDGER_REPORT §15, the open, todo, running and parked rows. This stops the model from proposing work that is already queued.

**G. Compute limits.** Use rulebook §4: one laptop GPU with 12 GB, one heavy training at a time, heat-limited CPU. Take typical run times from recent `train_*.log` files in `data/kit/v3/gxs/`, and give the screen ladder from rulebook §6.3: a 1-seed screen before the 2-seed judge. Ideas that need a new download or a new data source must say so.

**H. The question and the answer format.** Copy the open issues from `docs/ideas/issues.jsonl` (id, title, cell, what the plan does now). Ask for ranked ideas aimed at those issues, not already tried (D, E) or planned (F). Ask for the answer as one JSON list (`[{"title": ..., "issues": [...], ...}]`), so `scripts/ideas_intake.py` reads it. Each idea needs exactly these fields:

| field | content |
|---|---|
| title | one line |
| issues | the issue ids it addresses (`iss.NN`); an idea with none is refused |
| evidence | the facts from this brief it builds on (section letter and the cell, lever or row) |
| kind | training, noise, arch, post, ensemble, data, calibration, scoring, analysis or other |
| mechanism | why it should move the target, in one or two sentences, tied to a cause the evidence supports |
| targets | score cells, named as in LEDGER_REPORT |
| levers | the config keys it changes (empty for new code) |
| change | the lever and the doses to try, or the new code and its size |
| cost | runs and hours on the laptop |
| pass_rule | written before the run: the gate cells and a minimum change larger than the seed band for those cells |
| overlap | the closest idea in the ideas list or the closed list, and why this one differs |
| risk | the cell most likely to get worse |

Ask the model to say which ideas it is least sure of, and to put a mechanism with evidence ahead of novelty.

## After the answer

Treat the answer as untrusted input. Save it to a file and run `python scripts/ideas_intake.py ANSWER.json`: a dry run that refuses ideas without a known issue id, holds duplicates of the ideas list and the closed list, and prints draft plan rows. Read the output, then rerun with `--apply` to add the new ideas as `open` with `source: gemini` and `sources: ["gemini:<file>"]`. Paste the draft rows into the plan's session section, give them ids, and check each pass rule against the seed band (LEDGER_REPORT §2) before any run (rulebook §6.1). After the runs, `bash scripts/ideas_refresh.sh` and LEDGER_REPORT §17 show which issues moved.
