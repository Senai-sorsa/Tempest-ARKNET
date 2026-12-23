cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23), detached. s1.182 v3: joint wind draw to 77 km, no fade (joint_wind_v3.npz), fold refit with w13_top.py steps; rule unchanged.
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t6 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
P=$U/pytest_s1182_v3.log
if [ ! -e $P ]; then
  echo "pytest s1182 v3 start $(date '+%m-%d %H:%M') log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest s1182 v3 rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(date '+%m-%d %H:%M')" >> $C
fi
O=$U/s1182_judge_v3; test -e $O.json && { echo "s1182 judge v3 skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; echo "laneE_t6 done $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1182 judge v3 (to 77 km, no fade, 9000 flights, noisy, fold refit w13 steps) start $(date '+%m-%d %H:%M') log=$O.log" >> $C
t0=$(date +%s)
S1182_TOP=77 nice -n 19 .venv/Scripts/python.exe scripts/global/v3_s1182_joint_wind_judge.py $U/rocket.npz $U/rocket_served2.npz models/global/upper_wind_spread_v1b $O.json noisy > $O.log 2>&1
echo "s1182 judge v3 rc=$? secs=$(( $(date +%s) - t0 )) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t6 done $(date '+%m-%d %H:%M')" >> $C
