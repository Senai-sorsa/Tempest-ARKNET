cd /c/Users/Senai/Tempest-ARKNET
# I6 ladder v3: v2 at lag 24 h (larger changes, where a decorrelated chi should matter more), same arms. One heavy CPU job beside BUFR: after the I4c overlays. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
until grep -q "I4c overlays built\|I4c failed" $L; do sleep 60; done
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
P="env PYTHONPATH=. OMP_NUM_THREADS=4 .venv/Scripts/python -u scripts/global/h9a_lag_pairs.py --lag 24 --save-diffs"
R=results/H9/h9a_lag24_v3
echo "I6v3 start $(date +%H:%M)" >> $L
test -e ${R}base.csv || $P --out ${R}base.csv > data/kit/rebuild/exp_I6v3_base.log 2>&1 || echo "I6v3 failed base $(date +%H:%M)" >> $L
test -e ${R}chi05.csv || $P --chi-chain --chi-rho 0.5 --out ${R}chi05.csv > data/kit/rebuild/exp_I6v3_chi05.log 2>&1 || echo "I6v3 failed chi05 $(date +%H:%M)" >> $L
test -e ${R}chi00.csv || $P --chi-chain --chi-rho 0.0 --out ${R}chi00.csv > data/kit/rebuild/exp_I6v3_chi00.log 2>&1 || echo "I6v3 failed chi00 $(date +%H:%M)" >> $L
test -e data/kit/rebuild/exp_I6v3_tail.log || env PYTHONPATH=. .venv/Scripts/python -u scripts/global/i6_tail_score.py ${R}base_diffs.npz ${R}chi05_diffs.npz ${R}chi00_diffs.npz > data/kit/rebuild/exp_I6v3_tail.log 2>&1 && echo "I6v3 scored $(date +%H:%M)" >> $L || echo "I6v3 failed tail $(date +%H:%M)" >> $L
