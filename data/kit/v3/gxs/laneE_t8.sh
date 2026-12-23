cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23), detached, chained after laneE_t7. s1.189 (b): api.GLOBAL_REORDER opt-in re-order of bundle_v3 members; (a) flight tables.
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
for i in $(seq 1 300); do grep -q "laneE_t7 done" $C && break; sleep 60; done
grep -q "laneE_t7 done" $C || { echo "laneE_t8 STOP: laneE_t7 not done after 5 h $(date '+%m-%d %H:%M')" >> $C; exit 1; }
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t8 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
P=$U/pytest_s1189_v1.log
if [ ! -e $P ]; then
  echo "pytest s1189 start $(date '+%m-%d %H:%M') log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest s1189 rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(date '+%m-%d %H:%M')" >> $C
fi
O=$U/s1189_judge_v1; test -e $O.json && { echo "s1189 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; echo "laneE_t8 done $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1189b judge (dev_model vs served re-order, DEV 2022-23, own station left out) start $(date '+%m-%d %H:%M') log=$O.log" >> $C
t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe scripts/global/v3_s1189_reorder_judge.py $O > $O.out 2>&1
echo "s1189b judge rc=$? secs=$(( $(date +%s) - t0 )) $(grep VERDICT $O.log) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t8 done $(date '+%m-%d %H:%M')" >> $C
