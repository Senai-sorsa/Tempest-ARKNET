#!/bin/bash
# AUD-E4: train + bench t3_lowrank8_invts (rebuild_t1.sh, T3 protocol), then score the T3 set on DEV 2022-23 only (no --confirm).
cd "$(dirname "$0")/../.."
L=data/kit/rebuild/chain_H.log
echo "$(date +%H:%M) AUDE4 start" >> $L
bash scripts/global/rebuild_t1.sh t3_lowrank8_invts >> $L 2>&1 || { echo "$(date +%H:%M) AUDE4 failed (train/bench)" >> $L; exit 1; }
[ -e data/kit/rebuild/exp_AUDE4.log ] || .venv/Scripts/python -W ignore -u scripts/global/rebuild_exp.py T3 > data/kit/rebuild/exp_AUDE4.log 2>&1 \
  && echo "$(date +%H:%M) AUDE4 scored" >> $L || echo "$(date +%H:%M) AUDE4 failed (score)" >> $L
