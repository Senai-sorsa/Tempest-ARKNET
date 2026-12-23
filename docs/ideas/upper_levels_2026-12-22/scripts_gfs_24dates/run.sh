#!/bin/bash
# usage: run.sh script args...   (CPU, low priority)
export CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1
s=$1; shift; exec nice -n 15 .venv/Scripts/python.exe -W ignore -u docs/ideas/upper_levels_2026-12-22/scripts_gfs_24dates/$s "$@"
