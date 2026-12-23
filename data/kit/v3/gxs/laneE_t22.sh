cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23), detached, chained after laneE_t21. s1.199 joint draw per height pattern along corridors and launch windows (tempest.output.corridor_pattern, corridor.CORRIDOR_PATTERN): full pytest, judge rules a-f (balloon pairs 100-300, 300-600 km, 400 cases each; 40 tracks).
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
for i in $(seq 1 1200); do grep -q "laneE_t21 done" $C && break; sleep 60; done
grep -q "laneE_t21 done" $C || { echo "laneE_t22 STOP: laneE_t21 not done after 20 h $(date '+%m-%d %H:%M')" >> $C; exit 1; }
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t22 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
P=$U/pytest_s1199_v1.log
if [ ! -e $P ]; then
  echo "pytest s1199 start $(date '+%m-%d %H:%M') log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest s1199 rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(date '+%m-%d %H:%M')" >> $C
fi
O=$U/s1199_judge_v1; test -e $O.json && { echo "s1199 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; echo "laneE_t22 done $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1199 judge (corridor pattern, pairs 100-300 300-600 km, 40 tracks) start $(date '+%m-%d %H:%M') log=$O.log" >> $C; t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe -W ignore scripts/global/v3_s1199_corridor_pattern_judge.py $O.json > $O.log 2>&1
echo "s1199 judge rc=$? secs=$(( $(date +%s) - t0 )) $(grep "s1.199 verdict" $O.log | cut -c1-300) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t22 done $(date '+%m-%d %H:%M')" >> $C
