#!/usr/bin/env bash
# REBUILD T15 (MASTER_PLAN §7): train ARM with snapshot_steps (configs/rebuild/ARM.toml), bench every snapshot on the 2021
# balloon selection set (rebuild_bench.py cases --tag sel first), then score them with rebuild_select.py. One job at a time;
# never overwrites (existing .pt / npz / log are kept and skipped).
#   bash scripts/global/rebuild_t15.sh t15_p07_snap
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=.venv/Scripts/python
D=data/train/rebuild_g4v3_1M.npz
A=$1
M=models/rebuild/$A.pt
[ -f "$M" ] || $PY -W ignore -u -m tempest.generator.train --data $D --out $M --max-year 2023 --min-year 1991 --config configs/rebuild/$A.toml \
    > data/kit/rebuild/train_$A.log 2>&1
for P in models/rebuild/${A}_step*.pt; do
  S=sel_$(basename "$P" .pt)
  [ -f data/kit/rebuild/$S.npz ] || $PY -W ignore -u scripts/global/rebuild_bench.py model --tag sel --pt "$P" --raw --model-out $S > data/kit/rebuild/bench_$S.log 2>&1
  echo "$(date +%H:%M) $S done"
done
L=data/kit/rebuild/select_$A.log
[ -f $L ] || $PY -W ignore scripts/global/rebuild_select.py $A > $L 2>&1
echo "$(date +%H:%M) $A selection scored -> $L"
