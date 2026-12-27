#!/bin/bash
# F1a smoke variants on the 1991-98 -> 1999-2002 split (CPU, nice, 6 threads); one at a time, new tags only.
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
L=data/kit/v3/f1a/chain_variants.log
run() { t=$1; shift; test -e data/kit/v3/f1a/$t.json && return; echo "$t start $(date +%H:%M)" >> $L
  PYTHONPATH=. OMP_NUM_THREADS=6 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_train.py --tag $t --train 1991 1998 --check 1999 2002 --threads 6 "$@" > data/kit/v3/f1a/$t.log 2>&1
  echo "$t done $(date +%H:%M) $(tail -1 data/kit/v3/f1a/$t.log)" >> $L; }
run f1a_v_w1024 --width 1024 --epochs 12
run f1a_v_d5 --depth 5 --epochs 12
run f1a_v_wd1e2 --wd 1e-2 --epochs 12
run f1a_v_lr3e3 --lr 3e-3 --epochs 12
run f1a_v_ep24 --epochs 24
echo "variants all done $(date +%H:%M)" >> $L
