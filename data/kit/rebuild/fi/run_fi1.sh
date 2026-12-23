#!/bin/bash
# Final investigation rerun fi1 (2026-12-12, FINAL_VARIANT_TEST_PLAN step 7): Q3 K1-K10 with tag fi1 (new logs, old ones kept), then the report.
cd /c/Users/Senai/Tempest-ARKNET
export PYTHONPATH=. Q3_TAG=fi1 Q3_IDS='0[mno]' CUDA_VISIBLE_DEVICES=-1 PYTHONIOENCODING=utf8
echo "$(date +%H:%M) fi1 start" >> data/kit/rebuild/fi/fi1.log
.venv/Scripts/python.exe -E scripts/q3_kinks.py K10 K3 K2 K6 K1 >> data/kit/rebuild/fi/fi1.log 2>&1
.venv/Scripts/python.exe -E scripts/q3_kinks.py report > /dev/null 2>&1
echo "$(date +%H:%M) fi1 done" >> data/kit/rebuild/fi/fi1.log
