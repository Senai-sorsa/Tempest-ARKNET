#!/usr/bin/env bash
# bash run.sh script.py : takes the shared memory lock, runs on the CPU, gives the lock back. FC must be set.
cd "$(dirname "$0")/../../../.."; D=docs/ideas/forecast_research_2026-12-22
until mkdir $D/.ramlock 2>/dev/null; do sleep 20; done
CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=3 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=".;$D/scripts_main;$D/scripts_math_algebra" nice .venv/Scripts/python.exe -W ignore -u $D/scripts_math_algebra/$1 > $D/scripts_math_algebra/${2:-${1%.py}}.log 2>&1
echo "exit $?"; trash $D/.ramlock
