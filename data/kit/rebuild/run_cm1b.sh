#!/bin/bash
# CM1b (fit on B5 2021 only): S2 + RV1 V3 members mixed with station-clim members, w per var x band fit on B5 <= 2021, judged DEV 2022-23
cd /c/Users/Senai/Tempest-ARKNET
CM1_FITYEARS=2021 CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. .venv/Scripts/python -u -W ignore data/kit/rebuild/cm1_climmix.py > data/kit/rebuild/cm1b_fit2021.log 2>&1
echo "CM1b judged $(date +%H:%M) rc $?" >> data/kit/rebuild/chain_CM1.log
