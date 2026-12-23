cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23), detached, chained after laneE_t13. s1.184 corridor noise above 18 km (corridor.STRAT_NOISE = kernels4.npz): full pytest, then served judge (balloon pairs D, lags L, SABER pairs S, 2022-23).
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
for i in $(seq 1 900); do grep -q "laneE_t13 done" $C && break; sleep 60; done
grep -q "laneE_t13 done" $C || { echo "laneE_t14 STOP: laneE_t13 not done after 15 h $(date '+%m-%d %H:%M')" >> $C; exit 1; }
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t14 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
P=$U/pytest_s1184_v1.log
if [ ! -e $P ]; then
  echo "pytest s1184 start $(date '+%m-%d %H:%M') log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest s1184 rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(date '+%m-%d %H:%M')" >> $C
fi
O=$U/s1184_judge_v1; test -e $O.json && { echo "s1184 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; echo "laneE_t14 done $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1184 judge (served corridor on/off: balloon pairs 200-1000 km + lags 12-48 h u v T 20/24/30 km, SABER same-orbit pairs T 40-70 km; 600 pairs per kind, n48) start $(date '+%m-%d %H:%M') log=$O.log" >> $C
t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe -W ignore scripts/global/v3_s1184_corridor_noise_judge.py --pairs 600 --out $O.json > $O.log 2>&1
echo "s1184 judge rc=$? secs=$(( $(date +%s) - t0 )) $(grep VERDICT $O.log | cut -c1-300) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t14 done $(date '+%m-%d %H:%M')" >> $C
