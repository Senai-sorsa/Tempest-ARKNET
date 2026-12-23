cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23), detached, chained after laneE_t14. s1.185 heavy tails 19-34 km (api.STRAT_TAILS = tails.npz): full pytest, then judge (A balloons 2020-21 served sampler M 3999, B served F1a T/u above 34 km seeds 6 7).
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
for i in $(seq 1 900); do grep -q "laneE_t14 done" $C && break; sleep 60; done
grep -q "laneE_t14 done" $C || { echo "laneE_t15 STOP: laneE_t14 not done after 15 h $(date '+%m-%d %H:%M')" >> $C; exit 1; }
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t15 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
P=$U/pytest_s1185_v1.log
if [ ! -e $P ]; then
  echo "pytest s1185 start $(date '+%m-%d %H:%M') log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest s1185 rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(date '+%m-%d %H:%M')" >> $C
fi
O=$U/s1185_judge_v1; test -e $O.json && { echo "s1185 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; echo "laneE_t15 done $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1185 judge (A balloons 2020-21 6000 per belt M 3999; B F1a T SABER 1000 lidar 600 MLS 1000 + u balance 1000, n96 seeds 6 7) start $(date '+%m-%d %H:%M') log=$O.log" >> $C
t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe -W ignore scripts/global/v3_s1185_heavy_tails_judge.py --out $O.json > $O.log 2>&1
echo "s1185 judge rc=$? secs=$(( $(date +%s) - t0 )) $(grep VERDICT $O.log | cut -c1-300) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t15 done $(date '+%m-%d %H:%M')" >> $C
