# S2-3 decision judge chain (2026-12-16). Rule (set before, V3_WORKPLAN S2-3): on DEV 2022-23 the net beats the shipped chain in
# 36-70 km CRPS with CI < 0 on MLS T (lidar / SABER judges follow). Waits for the 3 S2-3 arms (s23_chain.sh -> spool) and D6 2023.
cd /c/Users/Senai/Tempest-ARKNET
L=data/kit/v3/f1a/s23_chain.log
F=data/kit/v3/f1a
echo "$(date '+%m-%d %H:%M') judge: wait for s23 arms + D6 2023" >> $L
until [ -e $F/f1a_s23_b.json ] && [ -e $F/f1a_s23_c.json ] && [ -e $F/f1a_s23_d.json ] && grep -q "2023 done" data/raw/fetch_d6_merra2.log; do sleep 300; done
for t in f1a_s23_b f1a_s23_c f1a_s23_d; do
  [ -e $F/${t}_mls_dev.json ] && continue
  until [ "$(powershell -c "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)" | tr -d '\r')" -ge 4 ]; do sleep 120; done
  echo "$(date '+%m-%d %H:%M') judge $t DEV 2022-23" >> $L
  PYTHONPATH=. OMP_NUM_THREADS=4 nice .venv/Scripts/python.exe -W ignore -u scripts/global/f1a_mls_judge.py --pt models/global/f1a/$t.pt --years 2022 2023 --out $F/${t}_mls_dev.json > $F/${t}_mls_dev.log 2>&1
  echo "$(date '+%m-%d %H:%M') judge $t exit $?" >> $L
done
echo "$(date '+%m-%d %H:%M') judge chain done (S2-3 MLS DEV scored)" >> $L
