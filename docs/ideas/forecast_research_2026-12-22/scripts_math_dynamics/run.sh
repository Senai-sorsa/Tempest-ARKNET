#!/usr/bin/env bash
# run.sh NAME.py [args]: waits for the full sample and the shared RAM lock, runs on the CPU, releases its own lock. FC must be set.
D=docs/ideas/forecast_research_2026-12-22; n=$1; shift
until [ "$(ls $FC/cube_*.npz | wc -l)" -ge 24 ]; do sleep 20; done; sleep 30
until mkdir $D/.ramlock 2>/dev/null; do sleep 15; done
CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=3 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=".;$D/scripts_main" nice .venv/Scripts/python.exe -W ignore -u $D/scripts_math_dynamics/$n "$@" 2>&1
trash $D/.ramlock
