#!/bin/bash
cd /c/Users/Senai/Tempest-ARKNET
F=data/kit/v3/f1a; t=f1a_s23_d
until [ "$(powershell -c '[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)' | tr -d '\r')" -ge 4 ]; do sleep 120; done
echo "calib start $(date +%H:%M)"
PYTHONPATH=. OMP_NUM_THREADS=4 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_calib.py --pt models/global/f1a/$t.pt --years 2020 2021 --threads 4 --out $F/${t}_sdk_2021.json || { echo "calib failed"; exit 1; }
until [ "$(powershell -c '[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)' | tr -d '\r')" -ge 4 ]; do sleep 120; done
echo "judge start $(date +%H:%M)"
PYTHONPATH=. OMP_NUM_THREADS=4 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_mls_judge.py --pt models/global/f1a/$t.pt --years 2022 2023 --sd-scale $F/${t}_sdk_2021.json --out $F/${t}_sdk_mls_dev.json
echo "0qk chain done $(date +%H:%M)"
