cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23), detached, chained after laneE_t19. s1.197 few members (tempest.output.few_members, api monte_carlo few=): full pytest, judge rules b-e (bench pools a b c + served whole profiles seeds 0 1 2).
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
for i in $(seq 1 1200); do grep -q "laneE_t19 done" $C && break; sleep 60; done
grep -q "laneE_t19 done" $C || { echo "laneE_t20 STOP: laneE_t19 not done after 20 h $(date '+%m-%d %H:%M')" >> $C; exit 1; }
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t20 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
P=$U/pytest_s1197_v1.log
if [ ! -e $P ]; then
  echo "pytest s1197 start $(date '+%m-%d %H:%M') log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest s1197 rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(date '+%m-%d %H:%M')" >> $C
fi
O=$U/s1197_judge_v1; test -e $O.json && { echo "s1197 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; echo "laneE_t20 done $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1197 judge (few members, n 20 of 100, b c d e) start $(date '+%m-%d %H:%M') log=$O.log" >> $C; t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe -W ignore scripts/global/v3_s1197_few_members_judge.py $O > $O.log 2>&1
echo "s1197 judge rc=$? secs=$(( $(date +%s) - t0 )) $(grep "s1.197 verdict" $O.log | cut -c1-300) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t20 done $(date '+%m-%d %H:%M')" >> $C
