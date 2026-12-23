cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23), detached, chained after laneE_t8. s1.191 member snap: step `snap` after cap (v3_post_stack_snap), seeds a b c, judge once.
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log; R=data/kit/rebuild
for i in $(seq 1 300); do grep -q "laneE_t8 done" $C && break; sleep 60; done
grep -q "laneE_t8 done" $C || { echo "laneE_t9 STOP: laneE_t8 not done after 5 h $(date '+%m-%d %H:%M')" >> $C; exit 1; }
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t9 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
P=$U/pytest_s1191_v1.log
if [ ! -e $P ]; then
  echo "pytest s1191 start $(date '+%m-%d %H:%M') log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest s1191 rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(date '+%m-%d %H:%M')" >> $C
fi
for r in a b c; do S=lr4nf4k_msw3${r}_lqm70s50_sshigh_uv_a16blrocap
  [ -f $R/${S}snap.npz ] || { t0=$(date +%s); nice -n 19 .venv/Scripts/python.exe scripts/global/v3_post_stack_snap.py make $r snap $S ${S}snap > $G/post_${S}snap.log 2>&1
    echo "s1191 snap $r rc=$? secs=$(( $(date +%s) - t0 )) $(date '+%m-%d %H:%M')" >> $C; }
done
O=$U/s1191_judge_v1; test -e $O.json && { echo "s1191 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; echo "laneE_t9 done $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1191 judge (recipe vs + snap, DEV 2022-23, seed a port check, b c judged) start $(date '+%m-%d %H:%M') log=$O.log" >> $C
t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe scripts/global/v3_s1191_snap_judge.py $O > $O.out 2>&1
echo "s1191 judge rc=$? secs=$(( $(date +%s) - t0 )) $(grep VERDICT $O.log) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t9 done $(date '+%m-%d %H:%M')" >> $C
