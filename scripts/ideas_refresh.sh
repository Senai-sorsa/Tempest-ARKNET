# V3 0wl: rebuild every pattern-finding file in order, with one command. Run from the repo root:  bash scripts/ideas_refresh.sh
#   1. ledger_build     data/kit/rebuild/results.jsonl + run records -> data/kit/ledger.jsonl (paired score changes)
#   2. plan_rows        MASTER §7, the sprint plan, ALL_EXPERIMENTS  -> data/kit/plan_rows.jsonl (every written verdict)
#   3. chat_results     past Claude session transcripts for this repo -> data/kit/chat_results.jsonl (skipped if none found)
#   4. ledger_report    all of the above + docs/ideas/ideas.jsonl     -> docs/results/LEDGER_REPORT.md
#   5. evidence_export  committable copies                            -> docs/results/evidence/
# Reads no locked data and runs no model; it takes under a minute. Steps 1-3 need data/ (local only); on a fresh clone
# without it, run only:  python scripts/ledger_report.py   (it reads docs/results/evidence/).
set -e
cd "$(dirname "$0")/.."
PY=".venv/Scripts/python"; [ -x "$PY" ] || PY=".venv/bin/python"; [ -x "$PY" ] || PY=python
export TEMPEST_RUNINFO=0 PYTHONIOENCODING=utf-8 PYTHONPATH=.
$PY scripts/ledger_build.py
$PY scripts/plan_rows.py
# Claude Code keeps a project's transcripts in <config dir>/projects/<repo path with : \ / replaced by ->; check every account
proj=$( (pwd -W 2>/dev/null || pwd) | sed 's#[:\\/]#-#g')
dirs=""; for d in "$HOME"/.claude*/projects/"$proj"; do [ -d "$d" ] && dirs="$dirs $d"; done
if [ -n "$dirs" ]; then $PY scripts/chat_results.py $dirs; else echo "chat_results: no transcript folders for $proj, skipped"; fi
$PY scripts/ledger_report.py
$PY scripts/evidence_export.py
