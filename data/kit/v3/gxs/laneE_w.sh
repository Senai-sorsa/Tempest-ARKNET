#!/bin/bash
cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
echo "s1175 judge-w (a2 + waves W1, (c) + waves W2; upper_wind_waves_v1) start $(date '+%m-%d %H:%M') log=data/kit/v3/upper/laneE/s1175_judge_w_v1.log" >> data/kit/v3/gxs/chain.log
t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe scripts/global/v3_laneE_spread.py judge-w models/global/upper_wind_spread_v1b models/global/upper_wind_waves_v1 data/kit/v3/upper/laneE/rocket.npz data/kit/v3/upper/laneE/s1175_judge_w_v1.json > data/kit/v3/upper/laneE/s1175_judge_w_v1.log 2>&1
echo "s1175 judge-w rc=$? secs=$(($(date +%s)-t0)) $(date '+%m-%d %H:%M')" >> data/kit/v3/gxs/chain.log
