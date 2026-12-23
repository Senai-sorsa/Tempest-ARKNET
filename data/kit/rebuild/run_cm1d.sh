#!/bin/bash
# 0ic CM1d: CM1c on the S2 seed twin (s2_gx19b_i17c_s100): B5 bench (GPU) then cm1c_profile with CM1_MODEL (CPU).
# Rule (set before, 0ic): seed twin passes the CM1c rule (cm1c_joint), joint w within 0.10 of seed 0 (0.85), and T 0-1 km gain within +-50 % of seed 0 (-1.4 %).
cd /c/Users/Senai/Tempest-ARKNET
L=data/kit/rebuild/chain_CM1.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=s2_gx19b_i17c_s100
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ]; do sleep 60; done
test -e data/kit/rebuild/b5_$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --tag b5 --model-out b5_$a > data/kit/rebuild/bench_b5_$a.log 2>&1
test -e data/kit/rebuild/b5_$a.npz || { echo "CM1d failed: bench $(date +%H:%M)" >> $L; exit 1; }
eval CUDA_VISIBLE_DEVICES=-1 CM1_MODEL=$a $P -u data/kit/rebuild/cm1c_profile.py > data/kit/rebuild/cm1d_seed100.log 2>&1
rc=$?; echo "CM1d judged $(date +%H:%M) rc $rc" >> $L
