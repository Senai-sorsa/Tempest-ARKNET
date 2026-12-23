#!/bin/bash
# usage: run.sh script.py [args]; from the repo root. Waits for 3.5 GB free RAM, 2 threads, no GPU.
while [ "$(powershell -NoProfile -Command '[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1KB)' | tr -d '\r')" -lt 3500 ]; do sleep 15; done
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONIOENCODING=utf-8
exec nice .venv/Scripts/python.exe -W ignore -u "$@"
