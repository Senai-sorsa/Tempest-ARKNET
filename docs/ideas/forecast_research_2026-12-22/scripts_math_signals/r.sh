#!/bin/bash
# r.sh name : one script under 1 GB, CPU only. FC = folder of the shared sample.
: "${FC:?set FC to the sample folder}"
cd "$(dirname "$0")/../../../.."; F=docs/ideas/forecast_research_2026-12-22
CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=3 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=".;$F/scripts_main;$F/scripts_gap" nice .venv/Scripts/python.exe -W ignore -u $F/scripts_math_signals/$1.py > $F/scripts_math_signals/$1.out 2>&1
