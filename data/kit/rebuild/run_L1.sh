#!/bin/bash
# L1 (2026-12-10): final candidates on independent lidar truth (ARM Lamont + Cloudnet, 2022-23), raw models, CPU only
cd /c/Users/Senai/Tempest-ARKNET
for a in s2_gx19b_i17c gx22h_ssruv gx22h_ssruv_s100; do for t in arm cn; do
  [ -f data/kit/rebuild/${t}_$a.npz ] && continue
  echo "$a $t start $(date +%H:%M)"
  CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -u -W ignore scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --tag $t --model-out ${t}_$a > data/kit/rebuild/L1_${t}_$a.log 2>&1 || echo "$a $t FAILED"
done; done
echo "L1 benches done $(date +%H:%M)"
