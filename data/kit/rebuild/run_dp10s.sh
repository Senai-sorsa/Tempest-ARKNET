#!/bin/bash
# DP10s: 4-member mix vs 3-member ship form
cd /c/Users/Senai/Tempest-ARKNET
P=$(cygpath -w /c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/dp10s_mix4.py)
CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. .venv/Scripts/python -u -W ignore "$P" results/MF_global/ref_p100.pt results/MF_global/ref_s1_p100.pt results/MF_global/t49_clim_p100.pt results/MF_global/t49_s1_p100.pt > data/kit/rebuild/dp10s_mix4.log 2>&1
echo "DP10s judged $(date +%H:%M) rc $?" >> data/kit/rebuild/chain_DP10k.log
