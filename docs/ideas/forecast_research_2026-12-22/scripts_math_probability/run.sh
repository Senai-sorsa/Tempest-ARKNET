#!/usr/bin/env bash
# run.sh SCRIPT: waits for the sample and the shared RAM lock, runs, gives the lock back (only if taken here)
cd "$(dirname "$0")/../../../.." || exit 1
R=docs/ideas/forecast_research_2026-12-22; S=$R/scripts_math_probability
until [ -s "$FC/cube_202212.npz" ]; do sleep 20; done; sleep 30
until mkdir $R/.ramlock 2>/dev/null; do sleep 30; done
CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=3 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=".;$R/scripts_main" nice .venv/Scripts/python.exe -W ignore -u $S/$1.py > $S/$1${2:-}.log 2>&1; rc=$?
trash $R/.ramlock; echo "$1 exit $rc"
