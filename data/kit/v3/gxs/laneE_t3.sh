cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23 02:25), detached. s1.181 fair re-check of s1.177 after the s1.179 judge ends (CPU only, one judge at a time).
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE
until grep -q "^s1179 judge rc=" $G/chain.log; do sleep 60; done
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "s1181 judge STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $G/chain.log; exit 1; }
O=$U/s1181_judge_v1; test -e $O.json && { echo "s1181 judge skip: $O.json exists $(date '+%m-%d %H:%M')" >> $G/chain.log; exit 0; }
echo "s1181 judge (fair re-check of s1.177: base / CK, n 96, seeds 2 3, fresh SABER 600 + lidar 120/site + lidev) start $(date '+%m-%d %H:%M') log=$O.log" >> $G/chain.log
t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe scripts/global/v3_s1181_tcurve_recheck_judge.py --out $O.json > $O.log 2>&1
echo "s1181 judge rc=$? secs=$(( $(date +%s) - t0 )) $(date '+%m-%d %H:%M')" >> $G/chain.log
echo "laneE_t3 done $(date '+%m-%d %H:%M')" >> $G/chain.log
