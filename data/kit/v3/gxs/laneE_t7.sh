cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23), detached, chained after laneE_t6. s1.188: month slide (a)+(b) = api.MONTH_SLIDE, (c) = api.MONTH_SLIDE_F1A, both opt-in.
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
for i in $(seq 1 240); do grep -q "laneE_t6 done" $C && break; sleep 60; done
grep -q "laneE_t6 done" $C || { echo "laneE_t7 STOP: laneE_t6 not done after 4 h $(date '+%m-%d %H:%M')" >> $C; exit 1; }
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t7 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
P=$U/pytest_s1188_v1.log
if [ ! -e $P ]; then
  echo "pytest s1188 start $(date '+%m-%d %H:%M') log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest s1188 rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(date '+%m-%d %H:%M')" >> $C
fi
O=$U/s1188_judge_v1; test -e $O.json && { echo "s1188 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; echo "laneE_t7 done $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1188 judge (base / ab / abc; whole tool, balloons 2020-21, rockets, T SABER+lidar+MLS n96 seeds 4 5) start $(date '+%m-%d %H:%M') log=$O.log" >> $C
t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe scripts/global/v3_s1188_month_slide_judge.py --out $O.json > $O.log 2>&1
echo "s1188 judge rc=$? secs=$(( $(date +%s) - t0 )) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t7 done $(date '+%m-%d %H:%M')" >> $C
