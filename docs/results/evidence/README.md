# Pattern evidence (committed copies)

Made by `scripts/evidence_export.py` (run by `bash scripts/ideas_refresh.sh`) from `data/kit/`, which is not in git.

- `ledger.jsonl`: one row per paired change (variant vs control, per-cell relative differences, verdict, linked `ideas`).
- `plan_rows.jsonl`: one row per MASTER_PLAN / V3_SPRINT_PLAN result row (id, verdict, text, `refs`).

Free text that mentions Earth-GRAM is replaced by a pointer to the source row; ratios only. `scripts/ledger_report.py` reads these when `data/kit/` is missing. Do not edit by hand: rerun the refresh.

## Querying with DuckDB

Both files load with `read_json_auto`. Run from the repo root (duckdb CLI, the duckdb Python package, or an MCP client). The cell arrays are `[rel change, CI low, CI high, call]`, mixed types, so cast the parts. Checked 2026-12-21.

```sql
-- gate outcomes by pair kind
SELECT kind, gate.verdict AS verdict, count(*) AS n
FROM read_json_auto('docs/results/evidence/ledger.jsonl') WHERE gate IS NOT NULL GROUP BY ALL ORDER BY ALL;

-- biggest one-lever moves on one cell (quote cell names: they contain spaces)
SELECT variant, base, round(100 * cells."crps T 0-1 km"[1]::DOUBLE, 2) AS pct, cells."crps T 0-1 km"[4] ->> '$' AS call
FROM read_json_auto('docs/results/evidence/ledger.jsonl')
WHERE kind IN ('training', 'data', 'arch', 'post') AND cells."crps T 0-1 km" IS NOT NULL ORDER BY pct LIMIT 10;

-- plan rows that failed with a trade-off tag
SELECT id, source, left(what, 80) AS what
FROM read_json_auto('docs/results/evidence/plan_rows.jsonl') WHERE verdict = 'FAIL' AND list_contains(reason_tags, 'tradeoff');
```

Relative numbers only: never join these to absolute scores or to Earth-GRAM output.
