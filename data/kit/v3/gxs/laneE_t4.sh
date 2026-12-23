cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8
# V3 2.10 (2026-12-23 04:20), detached. s1.182 joint wind draw 36-64 km: full pytest (16 threads) then the judge (CPU, GPU queue idle).
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t4 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
L=$U/pytest_s1182_v1.log
if ! test -e $L; then
  echo "$(date '+%Y-%m-%d %H:%M:%S') start pytest_s1182_v1 (full, 16 threads)" >> $C
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $L 2>&1
  echo "$(date '+%Y-%m-%d %H:%M:%S') pytest_s1182_v1 rc=$? log=$L" >> $C
fi
O=$U/s1182_judge_v1; test -e $O.json && { echo "s1182 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1182 judge (joint wind 36-64 km vs spread arm, rockets 1969-88, fold-refit bundles, 9000 flights, noisy) start $(date '+%m-%d %H:%M') log=$O.log" >> $C
t0=$(date +%s)
OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 nice -n 19 .venv/Scripts/python.exe scripts/global/v3_s1182_joint_wind_judge.py $U/rocket.npz $U/rocket_served2.npz models/global/upper_wind_spread_v1b $O.json noisy > $O.log 2>&1
echo "s1182 judge rc=$? secs=$(( $(date +%s) - t0 )) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t4 done $(date '+%m-%d %H:%M')" >> $C
