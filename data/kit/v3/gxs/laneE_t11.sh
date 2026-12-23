cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23), detached, chained after laneE_t10. s1.193 ozone input month slide (MONTH_SLIDE_O3): full pytest, then judge.
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
for i in $(seq 1 900); do grep -q "laneE_t10 done" $C && break; sleep 60; done
grep -q "laneE_t10 done" $C || { echo "laneE_t11 STOP: laneE_t10 not done after 15 h $(date '+%m-%d %H:%M')" >> $C; exit 1; }
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t11 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
P=$U/pytest_s1193_v1.log
if [ ! -e $P ]; then
  echo "pytest s1193 start $(date '+%m-%d %H:%M') log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest s1193 rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(date '+%m-%d %H:%M')" >> $C
fi
O=$U/s1193_judge_v1; test -e $O.json && { echo "s1193 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; echo "laneE_t11 done $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1193 judge (base / abc / abco; whole tool, balloons 2020-21, rockets, T SABER 3000 + MLS 3000 DEV 2022-23 + lidar 2019-23 all nights, n96 seeds 4 5) start $(date '+%m-%d %H:%M') log=$O.log" >> $C
t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe scripts/global/v3_s1193_o3_slide_judge.py --out $O.json > $O.log 2>&1
echo "s1193 judge rc=$? secs=$(( $(date +%s) - t0 )) $(grep VERDICT $O.log | cut -c1-300) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t11 done $(date '+%m-%d %H:%M')" >> $C
