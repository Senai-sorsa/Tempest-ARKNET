#!/bin/bash
# 0ol follow-up (2026-12-12): C8 / C8b were CPU-benched but scored vs the GPU-benched gx22le_sN; the
# device alone gives the same T 5-12 / tw T>q90 0-1 pattern (exp_dev_cpu_vs_gpu_devvs.log). Rescore device-matched.
cd /c/Users/Senai/Tempest-ARKNET
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
K=data/kit/rebuild/c8; Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz; L=data/kit/rebuild/chain_c8_cpufair.log
echo "start $(date +%H:%M)" >> $L
score() { s=$1
  for t in c8 cur; do eval CUDA_VISIBLE_DEVICES=-1 TRUTH=data/kit/rebuild/dev_truth_$t.npz ALLDEV=1 $P $K/dev_vs_truth.py gx22le_s${s}_cpu gx22c8p_s$s gx22c8b_s$s > data/kit/rebuild/exp_C8cpu_s${s}_$t.log 2>&1; done
  eval CUDA_VISIBLE_DEVICES=-1 ALLDEV=1 $P $K/dev_vs_truth.py gx22le_s${s}_cpu gx22c8p_s$s gx22c8b_s$s > data/kit/rebuild/exp_C8cpu_s${s}_g0.log 2>&1
  echo "s$s scored $(date +%H:%M)" >> $L; }
score 100
a=gx22le_s200_cpu
test -e data/kit/rebuild/$a.npz || eval CUDA_VISIBLE_DEVICES=-1 nice env $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/gx22le_s200.pt --raw --ix-fill0 --ztrop $Z --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
echo "$a benched rc=$? $(date +%H:%M)" >> $L
score 200
echo "done $(date +%H:%M)" >> $L
