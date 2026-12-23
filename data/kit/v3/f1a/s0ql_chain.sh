#!/bin/bash
cd /c/Users/Senai/Tempest-ARKNET
F=data/kit/v3/f1a; t=f1a_s23_d; R=data/raw
until grep -q "D6L done" $R/fetch_d6l_lidar_dev.log 2>/dev/null && grep -q "D6L done" $R/fetch_d6l_lidar_2023.log 2>/dev/null; do sleep 300; done
until [ "$(powershell -c '[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)' | tr -d '\r')" -ge 4 ]; do sleep 120; done
echo "lidar DEV judge start $(date +%H:%M)"
PYTHONPATH=. OMP_NUM_THREADS=4 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_lidar_judge.py --pt models/global/f1a/$t.pt --years 2022 2023 --sd-scale $F/${t}_sdk_2021.json --out $F/${t}_lidar_dev.json
until grep -q "D6L done" $R/fetch_d6l_lidar_2019.log $R/fetch_d6l_lidar_2020.log $R/fetch_d6l_lidar_2021.log 2>/dev/null && [ "$(grep -l 'D6L done' $R/fetch_d6l_lidar_2019.log $R/fetch_d6l_lidar_2020.log $R/fetch_d6l_lidar_2021.log | wc -l)" -eq 3 ]; do sleep 300; done
echo "lidar fit-year look start $(date +%H:%M)"
PYTHONPATH=. OMP_NUM_THREADS=4 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_lidar_judge.py --pt models/global/f1a/$t.pt --years 2019 2021 --sd-scale $F/${t}_sdk_2021.json --out $F/${t}_lidar_1921.json
echo "0ql chain done $(date +%H:%M)"
