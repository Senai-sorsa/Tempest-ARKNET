#!/bin/bash
# s.sh name : a script that stays under 200 MB of loaded data, no memory lock. FC must be set.
: "${FC:?set FC to the sample folder}"
cd "$(dirname "$0")/../../../.."; F=docs/ideas/forecast_research_2026-12-22
CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=".;$F/scripts_main;$F/scripts_gap" nice .venv/Scripts/python.exe -W ignore -u $F/scripts_gap/$1.py > $F/scripts_gap/$1.out 2>&1
