#!/bin/bash
# CM1: S2 + RV1 V3 members mixed with station-clim members, w per var x band fit on B5 <= 2021, judged DEV 2022-23
cd /c/Users/Senai/Tempest-ARKNET
CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. .venv/Scripts/python -u -W ignore data/kit/rebuild/cm1_climmix.py > data/kit/rebuild/cm1_climmix.log 2>&1
echo "CM1 judged $(date +%H:%M) rc $?" >> data/kit/rebuild/chain_CM1.log
