#!/bin/bash
# F1a time-input arms (0qd): year-drift input on the 1991-98 -> 1999-2002 split (extrapolates forward, as DEV will).
# Then the MLS judge on 2004-05 once those cache years exist. CPU, nice, 6 threads, new tags only.
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
L=data/kit/v3/f1a/chain_variants.log
run() { t=$1; shift; test -e data/kit/v3/f1a/$t.json && return; echo "$t start $(date +%H:%M)" >> $L
  PYTHONPATH=. OMP_NUM_THREADS=6 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_train.py --tag $t --train 1991 1998 --check 1999 2002 --threads 6 "$@" > data/kit/v3/f1a/$t.log 2>&1
  echo "$t done $(date +%H:%M) $(tail -1 data/kit/v3/f1a/$t.log)" >> $L; }
run f1a_v_ylin --year-feat lin
run f1a_v_ylin_do01 --year-feat lin --dropout 0.1
echo "year arms done $(date +%H:%M)" >> $L
until test -e data/kit/v3/f1a/cache/2005.npz; do sleep 120; done
o=data/kit/v3/f1a/f1a_v_do01_mls_0405.json
test -e $o || { echo "mls judge do01 start $(date +%H:%M)" >> $L
  PYTHONPATH=. OMP_NUM_THREADS=6 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_mls_judge.py --pt models/global/f1a/f1a_v_do01.pt --years 2004 2005 --out $o > data/kit/v3/f1a/f1a_v_do01_mls_0405.log 2>&1
  echo "mls judge do01 done $(date +%H:%M) $(tail -1 data/kit/v3/f1a/f1a_v_do01_mls_0405.log)" >> $L; }
