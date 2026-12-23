#!/bin/bash
# V3 s1.62: Grace payload (V3_GRACE_HANDOFF §2). Dry-run first (prints every file, its max year and the total; writes nothing):
#   bash scripts/global/v3_grace_payload.sh --dry-run [ITEM ...]
#   bash scripts/global/v3_grace_payload.sh --out payload_v3/ [ITEM ...]   # files.txt + payload.json + code.tar.gz
# Refusals and the year check live in scripts/global/v3_check_payload.py (also run on Grace: ... check payload.json).
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=${PY:-.venv/Scripts/python}; [ -x "$PY" ] || PY=python
case "${1:-}" in
  --dry-run) shift; exec "$PY" scripts/global/v3_check_payload.py list "$@" ;;
  --out) [ $# -ge 2 ] || { echo "--out needs a folder" >&2; exit 2; }; o=$2; shift 2; exec "$PY" scripts/global/v3_check_payload.py list "$@" --out "$o" ;;
  *) echo "usage: $0 --dry-run [ITEM ...] | --out DIR [ITEM ...]" >&2; exit 2 ;;
esac
