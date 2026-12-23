cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23), detached, chained after laneE_t16. s1.187 smooth T-shape weights above 34 km (UPPER_T_SHAPE = t_shape_nocurve.npz + UPPER_T_SHAPE_SMOOTH): full pytest, then judge (fresh SABER 600 + lidar 120/site + MLS 600, n 96, seeds 8 9, base vs S).
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
for i in $(seq 1 900); do grep -q "laneE_t16 done" $C && break; sleep 60; done
grep -q "laneE_t16 done" $C || { echo "laneE_t17 STOP: laneE_t16 not done after 15 h $(date '+%m-%d %H:%M')" >> $C; exit 1; }
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t17 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
P=$U/pytest_s1187_v1.log
if [ ! -e $P ]; then
  echo "pytest s1187 start $(date '+%m-%d %H:%M') log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest s1187 rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(date '+%m-%d %H:%M')" >> $C
fi
O=$U/s1187_judge_v1; test -e $O.json && { echo "s1187 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; echo "laneE_t17 done $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1187 judge (smooth T shape: base vs S, fresh SABER 600 + lidar 120/site + MLS 600, n 96, seeds 8 9) start $(date '+%m-%d %H:%M') log=$O.log" >> $C
t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe -W ignore scripts/global/v3_s1187_tshape_smooth_judge.py --out $O.json > $O.log 2>&1
echo "s1187 judge rc=$? secs=$(( $(date +%s) - t0 )) $(grep "s1.187 verdict" $O.log | cut -c1-300) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t17 done $(date '+%m-%d %H:%M')" >> $C
