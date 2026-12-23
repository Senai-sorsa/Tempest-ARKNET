#!/bin/bash
# DP10q: pooled weights per var x height band
cd /c/Users/Senai/Tempest-ARKNET
P=$(cygpath -w /c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/dp10q_poolvb.py)
CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. .venv/Scripts/python -u -W ignore "$P" results/MF_global/ref_s1_p100.pt results/MF_global/t49_s1_p100.pt results/MF_global/ref_p100.pt > data/kit/rebuild/dp10q_poolvb_s1.log 2>&1
echo "DP10q-s1 judged $(date +%H:%M) rc $?" >> data/kit/rebuild/chain_DP10k.log
