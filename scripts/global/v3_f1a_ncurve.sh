#!/bin/bash
# F1a learning curve (after v3_f1a_variants2.sh): train on 2 / 4 years vs smoke1's 8, same 1999-2002 check.
# Slope says how much the full 1991-2019 train set should buy. CPU, nice, 6 threads, new tags only.
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
L=data/kit/v3/f1a/chain_variants.log
until grep -q "variants2 all done" $L; do sleep 60; done
run() { t=$1; shift; test -e data/kit/v3/f1a/$t.json && return; echo "$t start $(date +%H:%M)" >> $L
  PYTHONPATH=. OMP_NUM_THREADS=6 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_train.py --tag $t --check 1999 2002 --threads 6 "$@" > data/kit/v3/f1a/$t.log 2>&1
  echo "$t done $(date +%H:%M) $(tail -1 data/kit/v3/f1a/$t.log)" >> $L; }
run f1a_v_n2 --train 1991 1992
run f1a_v_n4 --train 1991 1994
echo "ncurve all done $(date +%H:%M)" >> $L
