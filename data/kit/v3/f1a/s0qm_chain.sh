cd /c/Users/Senai/Tempest-ARKNET
# 0qm (2026-12-17): lst arm f1a_s23_e_lst -> k fit (<= 2021), MLS DEV judge, then lidar DEV judge (true hour) after the D6L DEV pulls.
F=data/kit/v3/f1a; t=f1a_s23_e_lst; R=data/raw
ramok() { until [ "$(powershell -c '[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)' | tr -d '\r')" -ge 4 ]; do sleep 120; done; }
ramok; echo "calib start $(date +%H:%M)"
test -e $F/${t}_sdk_2021.json || PYTHONPATH=. OMP_NUM_THREADS=4 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_calib.py --pt models/global/f1a/$t.pt --years 2020 2021 --threads 4 --out $F/${t}_sdk_2021.json || { echo "calib failed"; exit 1; }
ramok; echo "MLS judge start $(date +%H:%M)"
test -e $F/${t}_sdk_mls_dev.json || PYTHONPATH=. OMP_NUM_THREADS=4 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_mls_judge.py --pt models/global/f1a/$t.pt --years 2022 2023 --sd-scale $F/${t}_sdk_2021.json --out $F/${t}_sdk_mls_dev.json || echo "MLS judge failed"
until grep -q "D6L done" $R/fetch_d6l_lidar_dev.log 2>/dev/null && grep -q "D6L done" $R/fetch_d6l_lidar_2023.log 2>/dev/null; do sleep 300; done
until grep -q "0ql chain done\|lidar fit-year look start" $F/s0ql_chain.log 2>/dev/null; do sleep 120; done   # one lidar judge at a time
ramok; echo "lidar DEV judge start $(date +%H:%M)"
test -e $F/${t}_lidar_dev.json || PYTHONPATH=. OMP_NUM_THREADS=4 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_lidar_judge.py --pt models/global/f1a/$t.pt --years 2022 2023 --sd-scale $F/${t}_sdk_2021.json --out $F/${t}_lidar_dev.json || echo "lidar judge failed"
echo "0qm chain done $(date +%H:%M)"
