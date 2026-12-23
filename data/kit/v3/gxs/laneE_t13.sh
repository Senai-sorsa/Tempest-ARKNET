cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23), detached, chained after laneE_t12. s1.183 learned links 19-34 km (api.STRAT_LINKS): full pytest, then judge (part A dr28 bed stacks a b c, part B served F1a T + u 36-60 km).
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
for i in $(seq 1 900); do grep -q "laneE_t12 done" $C && break; sleep 60; done
grep -q "laneE_t12 done" $C || { echo "laneE_t13 STOP: laneE_t12 not done after 15 h $(date '+%m-%d %H:%M')" >> $C; exit 1; }
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t13 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
P=$U/pytest_s1183_v1.log
if [ ! -e $P ]; then
  echo "pytest s1183 start $(date '+%m-%d %H:%M') log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest s1183 rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(date '+%m-%d %H:%M')" >> $C
fi
O=$U/s1183_judge_v1; test -e $O.json && { echo "s1183 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; echo "laneE_t13 done $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1183 judge (strat links: A dr28 stacks a b c; B served F1a T SABER 1500 + MLS 1500 + lidar all, u balance 1500, n96 seeds 4 5) start $(date '+%m-%d %H:%M') log=$O.log" >> $C
t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe -W ignore scripts/global/v3_s1183_strat_links_judge.py --out $O.json > $O.log 2>&1
echo "s1183 judge rc=$? secs=$(( $(date +%s) - t0 )) $(grep VERDICT $O.log | cut -c1-300) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t13 done $(date '+%m-%d %H:%M')" >> $C
