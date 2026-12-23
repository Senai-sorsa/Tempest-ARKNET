#!/bin/bash
# DP10m: 3-member HRES mix (scratch script dp10m_mix3.py), CPU, read-only
cd /c/Users/Senai/Tempest-ARKNET
P=$(cygpath -w /c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/dp10m_mix3.py)
CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. .venv/Scripts/python -u -W ignore "$P" results/MF_global/ref_p100.pt results/MF_global/t49_clim_p100.pt results/MF_global/ref_s1_p100.pt > data/kit/rebuild/dp10m_mix3.log 2>&1
echo "DP10m judged $(date +%H:%M) rc $?" >> data/kit/rebuild/chain_DP10k.log
