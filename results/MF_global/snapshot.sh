#!/bin/sh
# Backup snapshot (global mode F handover §9.2): job files with relative paths, git diff, untracked list, sha256 of large files.
# usage: sh results/MF_global/snapshot.sh  (from the repo root)
set -e
D="C:/Users/Senai/Tempest-ARKNET_backups/modeF_global_$(date +%Y%m%d_%H%M)"
mkdir -p "$D"
for f in tempest/forecast/modeF_global.py tempest/forecast/modeF_global_eval.py tempest/output/global_forecast.py \
  tempest_arknet/api.py tempest_arknet/__main__.py tempest_arknet/__init__.py tempest_arknet/README.md tempest_arknet/nearterm.py \
  tests/test_modeF_global.py tests/test_global_stages.py tempest_arknet/tests/test_tempest_arknet.py tempest/export_onnx.py \
  docs/agent/handovers/PROGRESS_2026-12-01_global_modeF.md docs/results/GLOBAL_MODEF.md docs/results/GLOBAL_PROJECT_REPORT.md \
  docs/plans/GLOBAL_PLAN.md "docs/notes/Global work on supercomputer.md"; do
  [ -f "$f" ] && mkdir -p "$D/$(dirname "$f")" && cp "$f" "$D/$f"
done
for d in results/MF_global models/global/modeF_v1 docs/results/global_modeF; do
  [ -d "$d" ] || continue
  mkdir -p "$D/$d"
  find "$d" -type f -size -20M | while read -r f; do mkdir -p "$D/$(dirname "$f")"; cp "$f" "$D/$f"; done
done
git diff > "$D/tracked.patch" 2>/dev/null
git status --porcelain --untracked-files=all | grep '^??' | grep -v '.tmp.driveupload' > "$D/untracked.txt" || true
for f in data/train/mfg_*.npz results/MF_global/*.pt; do [ -f "$f" ] && { ls -l "$f"; sha256sum "$f"; }; done > "$D/large_files.txt" 2>/dev/null || true
echo "$D"
