#!/bin/bash
# usage: run.sh script.py log args...  (CPU only; refuses to overwrite a log)
cd "$(git rev-parse --show-toplevel)"; D=docs/ideas/deep_research_2026-12-21/scripts_temp_hard_cells; s=$1; l=$2; shift 2
test -e $D/$l && { echo "$l exists"; exit 1; }
CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONIOENCODING=utf-8 PYTHONPATH=. nice .venv/Scripts/python.exe -W ignore -u $D/$s "$@" > $D/$l 2>&1; tail -c 14000 $D/$l
