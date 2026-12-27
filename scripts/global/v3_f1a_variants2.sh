#!/bin/bash
# F1a variants round 2 (after v3_f1a_variants.sh): seed repeat of smoke1 (noise floor) + hidden dropout 0.1 / 0.2.
# Same 1991-98 -> 1999-2002 split, CPU, nice, 6 threads, one at a time, new tags only.
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
L=data/kit/v3/f1a/chain_variants.log
until grep -q "variants all done" $L; do sleep 60; done
run() { t=$1; shift; test -e data/kit/v3/f1a/$t.json && return; echo "$t start $(date +%H:%M)" >> $L
  PYTHONPATH=. OMP_NUM_THREADS=6 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_train.py --tag $t --train 1991 1998 --check 1999 2002 --threads 6 "$@" > data/kit/v3/f1a/$t.log 2>&1
  echo "$t done $(date +%H:%M) $(tail -1 data/kit/v3/f1a/$t.log)" >> $L; }
run f1a_v_seed1 --seed 1
run f1a_v_do01 --dropout 0.1
run f1a_v_do02 --dropout 0.2
echo "variants2 all done $(date +%H:%M)" >> $L
