#!/bin/bash
# 0oe C8: pairs builds one at a time (three in parallel hit 0.2 GB free RAM next to two Mode F trains, 15:27)
cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONIOENCODING=utf8 OMP_NUM_THREADS=4
while tasklist //FI "IMAGENAME eq python.exe" //V //FO CSV 2>/dev/null | grep -q x; [ -n "$(powershell -c "Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | ? {\$_.CommandLine -like '*c8_pairs*igra_heights_cur*'} | select -first 1 -expand ProcessId")" ]; do sleep 30; done
for arm in c8 orig; do
  src=data/igra_heights_$arm; [ $arm = orig ] && src=data/igra_heights
  echo "$(date +%H:%M) start $arm" >> data/kit/rebuild/c8/pairs_seq.log
  nice .venv/Scripts/python.exe -E -u scripts/global/c8_pairs.py --igra $src --out data/train/balloon_pairs_c8x_${arm}.npz > data/kit/rebuild/c8/pairs_${arm}_r2.log 2>&1
  echo "$(date +%H:%M) done $arm rc=$?" >> data/kit/rebuild/c8/pairs_seq.log
done
