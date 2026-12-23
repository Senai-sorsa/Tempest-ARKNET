cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23), detached, chained after laneE_t11. s1.194 joint wind v5 (UPPER_WIND_JOINT_FORM): full pytest, then judge (s1.182 + s1.192 with v5, rules a b c).
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
for i in $(seq 1 900); do grep -q "laneE_t11 done" $C && break; sleep 60; done
grep -q "laneE_t11 done" $C || { echo "laneE_t12 STOP: laneE_t11 not done after 15 h $(date '+%m-%d %H:%M')" >> $C; exit 1; }
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t12 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
P=$U/pytest_s1194_v1.log
if [ ! -e $P ]; then
  echo "pytest s1194 start $(date '+%m-%d %H:%M') log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest s1194 rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(date '+%m-%d %H:%M')" >> $C
fi
O=$U/s1194_judge_v1; test -e $O.json && { echo "s1194 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; echo "laneE_t12 done $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1194 judge (joint wind v5: s1.182 judge S1182_TOP=77 + s1.192 judge with v5, rules a b c; rockets 9000 flights) start $(date '+%m-%d %H:%M') log=$O.log" >> $C
t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe scripts/global/v3_s1194_joint_v5_judge.py $U/rocket.npz $U/rocket_served2.npz models/global/upper_wind_spread_v1b data/kit/v3/s1192/tide_v.npz data/kit/v3/s1192/joint_wind_v4.npz $O.json > $O.log 2>&1
echo "s1194 judge rc=$? secs=$(( $(date +%s) - t0 )) $(grep VERDICT $O.log | cut -c1-300) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t12 done $(date '+%m-%d %H:%M')" >> $C
