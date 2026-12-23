#!/bin/bash
cd /c/Users/Senai/Tempest-ARKNET
CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. .venv/Scripts/python -u -W ignore data/kit/rebuild/stack_cm1c.py > data/kit/rebuild/stack_cm1c.log 2>&1
rc=$?; echo "STACK0i9 judged $(date +%H:%M) rc $rc" >> data/kit/rebuild/chain_CM1.log
