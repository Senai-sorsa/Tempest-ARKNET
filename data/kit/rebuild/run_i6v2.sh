cd /c/Users/Senai/Tempest-ARKNET
L=data/kit/rebuild/chain_H.log
P="env PYTHONPATH=. OMP_NUM_THREADS=4 .venv/Scripts/python -u scripts/global/h9a_lag_pairs.py --lag 12 --save-diffs"
echo "I6v2 start $(date +%H:%M)" >> $L
$P --out results/H9/h9a_lag12_v2base.csv > data/kit/rebuild/exp_I6v2_base.log 2>&1 || echo "I6v2 failed base $(date +%H:%M)" >> $L
$P --chi-chain --chi-rho 0.5 --out results/H9/h9a_lag12_v2chi05.csv > data/kit/rebuild/exp_I6v2_chi05.log 2>&1 || echo "I6v2 failed chi05 $(date +%H:%M)" >> $L
$P --chi-chain --chi-rho 0.0 --out results/H9/h9a_lag12_v2chi00.csv > data/kit/rebuild/exp_I6v2_chi00.log 2>&1 || echo "I6v2 failed chi00 $(date +%H:%M)" >> $L
echo "I6v2 done $(date +%H:%M)" >> $L
