#!/bin/bash
# usage: run.sh script.py log args...   (prescribed CPU prefix; refuses to overwrite a log)
cd /c/Users/Senai/Tempest-ARKNET; D=docs/ideas/deep_research_2026-12-21/scripts_open_checks; s=$1; l=$2; shift 2
test -e $D/$l && { echo "$l exists"; exit 1; }
CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=4 PYTHONPATH=. nice .venv/Scripts/python.exe -W ignore -u $D/$s "$@" > $D/$l 2>&1; cat $D/$l | cut -c1-1500
