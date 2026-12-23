cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23), detached, chained after laneE_t18. s1.196 rc6 shrink of the opt-in re-order (api.GLOBAL_REORDER_SHRINK): full pytest, bundle_v3 bench on t40 (t40_model), judge vs s1.189b on bench44 + t40, seeds 4 5.
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
for i in $(seq 1 900); do grep -q "laneE_t18 done" $C && break; sleep 60; done
grep -q "laneE_t18 done" $C || { echo "laneE_t19 STOP: laneE_t18 not done after 15 h $(date '+%m-%d %H:%M')" >> $C; exit 1; }
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t19 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
P=$U/pytest_s1196_v1.log
if [ ! -e $P ]; then
  echo "pytest s1196 start $(date '+%m-%d %H:%M') log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest s1196 rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(date '+%m-%d %H:%M')" >> $C
fi
O=$U/s1196_judge_v1; test -e $O.json && { echo "s1196 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; echo "laneE_t19 done $(date '+%m-%d %H:%M')" >> $C; exit 0; }
if [ ! -e data/kit/rebuild/t40_model.npz ]; then
  echo "s1196 bench t40_model (bundle_v3) start $(date '+%m-%d %H:%M') log=$G/bench_t40_model.log" >> $C; t0=$(date +%s)
  nice -n 19 .venv/Scripts/python.exe -W ignore scripts/global/rebuild_bench.py model --tag t40 --model-out t40_model > $G/bench_t40_model.log 2>&1
  echo "s1196 bench t40_model rc=$? secs=$(( $(date +%s) - t0 )) $(date '+%m-%d %H:%M')" >> $C
fi
test -e data/kit/rebuild/t40_model.npz || { echo "t40_model FAILED bench; laneE_t19 done (no judge) $(date '+%m-%d %H:%M')" >> $C; exit 1; }
echo "s1196 judge (rc6 vs s1189b, bench44 + t40, seeds 4 5) start $(date '+%m-%d %H:%M') log=$O.log" >> $C; t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe -W ignore scripts/global/v3_s1196_reorder_shrink_judge.py $O > $O.log 2>&1
echo "s1196 judge rc=$? secs=$(( $(date +%s) - t0 )) $(grep "s1.196 verdict" $O.log | cut -c1-300) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t19 done $(date '+%m-%d %H:%M')" >> $C
