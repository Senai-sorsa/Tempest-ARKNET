cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23), detached, chained after laneE_t17 and laneE_t18bench. s1.195 rank repair (j2 low_rc6t) on the t40 tag (40 new tropical stations, 2022-23): full pytest, build the recipe stages for seeds a b c, then judge (rules a-e).
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
for i in $(seq 1 900); do grep -q "laneE_t17 done" $C && grep -q "laneE_t18bench done" $C && break; sleep 60; done
grep -q "laneE_t17 done" $C && grep -q "laneE_t18bench done" $C || { echo "laneE_t18 STOP: laneE_t17 or t18bench not done after 15 h $(date '+%m-%d %H:%M')" >> $C; exit 1; }
grep -qE "^t40_.* FAILED bench" $C && { echo "laneE_t18 STOP: t40 bench had a FAILED step $(date '+%m-%d %H:%M')" >> $C; exit 1; }
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t18 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
P=$U/pytest_s1195_v1.log
if [ ! -e $P ]; then
  echo "pytest s1195 start $(date '+%m-%d %H:%M') log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest s1195 rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(date '+%m-%d %H:%M')" >> $C
fi
O=$U/s1195_judge_v1; test -e $O.json && { echo "s1195 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; echo "laneE_t18 done $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1195 build (t40 recipe stages a b c) start $(date '+%m-%d %H:%M') log=$U/s1195_build_v1.log" >> $C; t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe -W ignore scripts/global/v3_s1195_rank_repair_judge.py build > $U/s1195_build_v1.log 2>&1
rc=$?; echo "s1195 build rc=$rc secs=$(( $(date +%s) - t0 )) $(date '+%m-%d %H:%M')" >> $C
[ $rc -eq 0 ] || { echo "laneE_t18 done (build failed) $(date '+%m-%d %H:%M')" >> $C; exit 1; }
echo "s1195 judge (j2 low_rc6t on t40, seeds a b c, served check) start $(date '+%m-%d %H:%M') log=$O.log" >> $C; t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe -W ignore scripts/global/v3_s1195_rank_repair_judge.py judge $O > $O.log 2>&1
echo "s1195 judge rc=$? secs=$(( $(date +%s) - t0 )) $(grep "s1.195 verdict" $O.log | cut -c1-300) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t18 done $(date '+%m-%d %H:%M')" >> $C
