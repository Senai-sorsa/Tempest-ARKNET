#!/bin/bash
# run.sh script args...: takes the shared RAM lock, runs one CPU script at low priority, releases the lock
cd "$(dirname "$0")/../../../.."; D=docs/ideas/forecast_research_2026-12-22
until mkdir $D/.ramlock 2>/dev/null; do sleep 20; done
s=$1; shift
CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=3 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=".;$D/scripts_main;$D/scripts_atmosphere" nice .venv/Scripts/python.exe -W ignore -u $D/scripts_atmosphere/$s "$@"
trash $D/.ramlock
