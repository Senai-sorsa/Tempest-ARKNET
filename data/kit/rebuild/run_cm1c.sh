#!/bin/bash
cd /c/Users/Senai/Tempest-ARKNET
CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. .venv/Scripts/python -u -W ignore data/kit/rebuild/cm1c_profile.py > data/kit/rebuild/cm1c_profile.log 2>&1
echo "CM1c judged $(date +%H:%M) rc $?" >> data/kit/rebuild/chain_CM1.log
