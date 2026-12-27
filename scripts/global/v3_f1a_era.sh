#!/bin/bash
# F1a era test (0qe): MERRA-2 upper T has breaks (1998-99 AMSU, 2004-08 MLS T assimilated: 70 km -12 K).
# Arm A trains inside the MLS era only (2005-08), arm B adds the pre-MLS years (1991-2008); both checked on 2009-10.
# Keeps the cache growing as D6 years land (f1a_cache.py skips done years). CPU, nice, 6 threads, new tags only.
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
L=data/kit/v3/f1a/chain_variants.log
until test -e data/kit/v3/f1a/cache/2010.npz; do
  PYTHONPATH=. OMP_NUM_THREADS=2 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_cache.py >> data/kit/v3/f1a_cache_e.log 2>&1
  test -e data/kit/v3/f1a/cache/2010.npz || sleep 1200; done
run() { t=$1; shift; test -e data/kit/v3/f1a/$t.json && return; echo "$t start $(date +%H:%M)" >> $L
  PYTHONPATH=. OMP_NUM_THREADS=6 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_train.py --tag $t --check 2009 2010 --threads 6 --dropout 0.1 "$@" > data/kit/v3/f1a/$t.log 2>&1
  echo "$t done $(date +%H:%M) $(tail -1 data/kit/v3/f1a/$t.log)" >> $L; }
run f1a_era_a0508 --train 2005 2008
run f1a_era_b9108 --train 1991 2008
echo "era test done $(date +%H:%M)" >> $L
