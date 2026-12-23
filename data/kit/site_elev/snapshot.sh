#!/bin/sh
# Backup snapshot (handover §8.2): copies the job's files with relative paths, a git diff, the untracked list, and sha256 of large npz.
# usage: sh data/kit/site_elev/snapshot.sh  (from the repo root)
set -e
D="C:/Users/Senai/Tempest-ARKNET_backups/site_elev_$(date +%Y%m%d_%H%M)"
mkdir -p "$D"
for f in tempest/output/global_atmosphere.py tempest/output/site_shift.py tempest_arknet/api.py tempest_arknet/__main__.py tempest_arknet/__init__.py \
  tempest_arknet/README.md tests/test_global_stages.py tempest_arknet/tests/test_tempest_arknet.py scripts/global/earthgram_global.py \
  scripts/global/site_elev_variants.py docs/agent/handovers/PROGRESS_2026-12-01_site_elevation.md Questionstoasklater.md \
  docs/results/GLOBAL_EARTHGRAM_COMPARISON.md docs/results/GLOBAL_PROJECT_REPORT.md docs/plans/GLOBAL_PLAN.md \
  "docs/notes/Global work on supercomputer.md" data/kit/site_elev/make_ref.py data/kit/site_elev/snapshot.sh; do
  [ -f "$f" ] && mkdir -p "$D/$(dirname "$f")" && cp "$f" "$D/$f"
done
for d in docs/results/global_gram_elev data/kit/site_elev/scores; do [ -d "$d" ] && mkdir -p "$D/$d" && cp -r "$d"/. "$D/$d/" 2>/dev/null || true; done
git diff > "$D/tracked.patch" 2>/dev/null
git status --porcelain --untracked-files=all | grep '^??' | grep -v '.tmp.driveupload' > "$D/untracked.txt" || true
find data/kit/site_elev -name '*.npz' -exec sha256sum {} \; > "$D/npz_sha256.txt" 2>/dev/null || true
find data/kit/site_elev -name '*.npz' -exec ls -l {} \; >> "$D/npz_sha256.txt" 2>/dev/null || true
echo "$D"
