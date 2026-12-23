#!/bin/bash
# DP10 (2026-12-09): arm G + clim prior (clim fit 1991-2015) vs arm G. Waits for the clim fit and an idle GPU.
cd /c/Users/Senai/Tempest-ARKNET
L=data/kit/rebuild/chain_DP10.log; S=/c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad
until grep -q "^wrote" data/kit/rebuild/dp10_climfit.log; do grep -qi "error\|Traceback" data/kit/rebuild/dp10_climfit.log && { echo "clim fit failed" >> $L; exit 1; }; sleep 60; done
echo "clim fit done $(date +%H:%M)" >> $L
busy() {  # one GPU training at a time: RV1m2 arm training, or GX-I17c pending / training
  tail -1 data/kit/rebuild/chain_RV1m2.log | grep -q " start " && return 0
  grep -q "RV1m2 done" data/kit/rebuild/chain_RV1m2.log && ! grep -q "trained" data/kit/rebuild/chain_GXI17c.log 2>/dev/null && return 0
  return 1; }
until ! busy && [ "$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits)" -lt 15 ] && [ "$(awk '/MemFree/{print int($2/1e6)}' /proc/meminfo)" -ge 6 ]; do sleep 60; done
echo "train start $(date +%H:%M)" >> $L
PYTHONPATH=. .venv/Scripts/python -u -W ignore scripts/global/dp6_gefs.py train --arm G --tag _clim --clim results/MF_global/clim_1deg_le2015.npz > data/kit/rebuild/train_dp6_G_clim.log 2>&1 || { echo "train failed" >> $L; exit 1; }
echo "trained $(date +%H:%M)" >> $L
PYTHONPATH=. .venv/Scripts/python -u -W ignore $(cygpath -w $S/dp10_judge.py) results/MF_global/clim_1deg_le2015.npz > data/kit/rebuild/dp10_judge.log 2>&1
echo "DP10 judged $(date +%H:%M)" >> $L
