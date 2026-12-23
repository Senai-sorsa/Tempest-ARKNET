cd /c/Users/Senai/Tempest-ARKNET
export CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
# V3 2.10 (2026-12-23 04:35), detached. s1.182 v2 judge (joint_wind_v2 weights: equator calendar mix, 3-decimal rounding); the verdict that counts.
G=data/kit/v3/gxs; U=data/kit/v3/upper/laneE; C=$G/chain.log
until grep -q "^laneE_t4 done" $C; do sleep 60; done
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "laneE_t5 STOP disk C: < 16 GB free $(date '+%m-%d %H:%M')" >> $C; exit 1; }
O=$U/s1182_judge_v2; test -e $O.json && { echo "s1182 judge v2 skip: $O.json exists $(date '+%m-%d %H:%M')" >> $C; exit 0; }
echo "s1182 judge v2 (joint_wind_v2 weights, 9000 flights, noisy, fold refit) start $(date '+%m-%d %H:%M') log=$O.log" >> $C
t0=$(date +%s)
nice -n 19 .venv/Scripts/python.exe scripts/global/v3_s1182_joint_wind_judge.py $U/rocket.npz $U/rocket_served2.npz models/global/upper_wind_spread_v1b $O.json noisy > $O.log 2>&1
echo "s1182 judge v2 rc=$? secs=$(( $(date +%s) - t0 )) $(date '+%m-%d %H:%M')" >> $C
echo "laneE_t5 done $(date '+%m-%d %H:%M')" >> $C
