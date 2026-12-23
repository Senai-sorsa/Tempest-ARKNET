#!/bin/bash
# run.sh name : takes the RAM lock, runs name.py at low priority on the CPU, log beside the script, releases the lock.
cd "$(dirname "$0")/../../../.."; F=docs/ideas/forecast_research_2026-12-22
until mkdir $F/.ramlock 2>/dev/null; do sleep 20; done
CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=3 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=".;$F/scripts_main;$F/scripts_gap" nice .venv/Scripts/python.exe -W ignore -u $F/scripts_gap/$1.py > $F/scripts_gap/$1.log 2>&1
trash $F/.ramlock
