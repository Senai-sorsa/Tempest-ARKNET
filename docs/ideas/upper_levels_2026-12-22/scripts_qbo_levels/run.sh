#!/bin/bash
# run.sh <script.py args...>: from the repo root, S34 (row cache) and QB (work folder) set by the caller; one python of this folder at a time, waits for 3.5 GB free RAM, 2 threads, low priority
export CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=.
D=docs/ideas/upper_levels_2026-12-22/scripts_qbo_levels
sleep $((${PRIO:-4}))
until [ "$(powershell -c "\$n=@(Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | ? { \$_.CommandLine -like '*scripts_qbo_levels*' }).Count; \$m=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory; if (\$n -eq 0 -and \$m -gt 3670016) {'go'} else {'wait'}" | tr -d '\r')" = go ]; do sleep $((${PRIO:-4})); done
s=$1; shift
nice -n 10 .venv/Scripts/python.exe -W ignore -u $D/$s "$@"
