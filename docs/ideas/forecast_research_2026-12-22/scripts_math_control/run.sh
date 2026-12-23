#!/bin/bash
# bash run.sh script.py log [args]: CPU only, low priority, output to a new log
cd "$(dirname "$0")/../../../.."
S=docs/ideas/forecast_research_2026-12-22/scripts_math_control
[ -e "$S/$2" ] && { echo "log $2 exists, use a new name"; exit 1; }
CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=3 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=".;docs/ideas/forecast_research_2026-12-22/scripts_main;$S" nice .venv/Scripts/python.exe -W ignore -u "$S/$1" "${@:3}" 2>&1 | tee "$S/$2"
