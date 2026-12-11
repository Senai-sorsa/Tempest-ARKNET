#!/bin/bash
# REBUILD_PLAN T1 local screen (laptop GPU, 0 SU): train each arm on the 1M-row local build (years <= 2023, validation = the
# last 3), sample the 1,584 bench cases raw (no spread cal / clim blend, which were fit to bundle_v3), score with rebuild_exp T1.
#   bash scripts/global/rebuild_t1.sh [arm ...]     (default: every configs/rebuild/t1_*.toml)
# Never overwrites: an arm whose .pt or bench npz exists is skipped.
# MAXY=2021 bash ... trains on years <= 2021 (T32: with val_block_frac, so DEV 2022-23 stays out of training AND early stopping); default 2023 as before.
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=.venv/Scripts/python
D=${DATA:-data/train/rebuild_g4v3_1M.npz}   # T34: DATA=data/train/rebuild_g4v3_1M_vx.npz adds the vx50 vortex input
mkdir -p models/rebuild
ARMS=("$@"); [ ${#ARMS[@]} -eq 0 ] && ARMS=($(ls configs/rebuild/t1_*.toml | xargs -n1 basename | sed 's/\.toml$//'))
for A in "${ARMS[@]}"; do
  M=models/rebuild/$A.pt
  [ -f "$M" ] || $PY -W ignore -u -m tempest.generator.train --data $D --out $M --max-year ${MAXY:-2023} --min-year 1991 --config configs/rebuild/$A.toml \
      > data/kit/rebuild/train_$A.log 2>&1
  [ -f data/kit/rebuild/$A.npz ] || $PY -W ignore -u scripts/global/rebuild_bench.py model --pt $M --raw --model-out $A > data/kit/rebuild/bench_$A.log 2>&1
  echo "$(date +%H:%M) $A done"
done
