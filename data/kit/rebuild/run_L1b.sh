#!/bin/bash
# L1b (0kn, 2026-12-10): GX22k seeds on lidar truth (ARM Lamont + Cloudnet, 2022-23), raw, CPU only
cd /c/Users/Senai/Tempest-ARKNET
for a in gx22k_tfade3 gx22k_tfade3_s100 gx22k_tfade3_s200; do for t in arm cn; do
  [ -f data/kit/rebuild/${t}_$a.npz ] && continue
  echo "$a $t start $(date +%H:%M)"
  CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -u -W ignore scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --tag $t --model-out ${t}_$a > data/kit/rebuild/L1_${t}_$a.log 2>&1 || echo "$a $t FAILED"
done; done
echo "L1b benches done $(date +%H:%M)"
P="CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -u -W ignore data/kit/rebuild/L1_lidar_compare.py"
eval $P gx22k_tfade3 gx22k_tfade3_s100 gx22k_tfade3_s200 gx22h_ssruv > data/kit/rebuild/L1b_vs_gx22h.log 2>&1
eval $P gx22k_tfade3 gx22k_tfade3_s100 gx22k_tfade3_s200 clim > data/kit/rebuild/L1b_vs_clim.log 2>&1
echo "L1b scored $(date +%H:%M)"
