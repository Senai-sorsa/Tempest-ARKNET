cd /c/Users/Senai/Tempest-ARKNET
# I6 ladder v5: v4 showed chi00 too strong at lag 6 h (twCRPS up to +6 %) while chi025 ~ chi00 at 12 / 24 h -> chi should decay with a time constant (OU, tau_chi ~ 8 h: rho .47 at 6 h, .22 at 12 h, .05 at 24 h). Test lag 6 h at chi-rho 0.5 and 0.25. One CPU job beside BUFR. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
P="env PYTHONPATH=. OMP_NUM_THREADS=4 .venv/Scripts/python -u scripts/global/h9a_lag_pairs.py --save-diffs --lag 6"
R=results/H9/h9a_lag6_v5
echo "I6v5 start $(date +%H:%M)" >> $L
test -e ${R}chi05.csv || $P --chi-chain --chi-rho 0.5 --out ${R}chi05.csv > data/kit/rebuild/exp_I6v5_l6chi05.log 2>&1 || echo "I6v5 failed chi05 $(date +%H:%M)" >> $L
test -e ${R}chi025.csv || $P --chi-chain --chi-rho 0.25 --out ${R}chi025.csv > data/kit/rebuild/exp_I6v5_l6chi025.log 2>&1 || echo "I6v5 failed chi025 $(date +%H:%M)" >> $L
test -e data/kit/rebuild/exp_I6v5_tail.log || env PYTHONPATH=. .venv/Scripts/python -u scripts/global/i6_tail_score.py results/H9/h9a_lag6_v4base_diffs.npz ${R}chi05_diffs.npz ${R}chi025_diffs.npz results/H9/h9a_lag6_v4chi00_diffs.npz > data/kit/rebuild/exp_I6v5_tail.log 2>&1 && echo "I6v5 scored $(date +%H:%M)" >> $L || echo "I6v5 failed tail $(date +%H:%M)" >> $L
