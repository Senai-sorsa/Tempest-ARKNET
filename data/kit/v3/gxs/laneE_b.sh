#!/bin/bash
cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
echo "s1158 b judge (tide on a, refit table; paired B5 five numbers x k to cov90 .90 on fit rows) start $(date '+%m-%d %H:%M') log=data/kit/v3/upper/laneE/s1158b_judge_v1b.log" >> data/kit/v3/gxs/chain.log
t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe scripts/global/v3_laneE_spread.py judge-b models/global/upper_wind_spread_v1b data/kit/v3/upper/laneE/rocket.npz data/kit/v3/upper/laneE/s1158b_judge_v1b.json > data/kit/v3/upper/laneE/s1158b_judge_v1b.log 2>&1
echo "s1158 b judge rc=$? secs=$(($(date +%s)-t0)) $(date '+%m-%d %H:%M')" >> data/kit/v3/gxs/chain.log
