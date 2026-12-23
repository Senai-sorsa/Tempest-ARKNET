cd /c/Users/Senai/Tempest-ARKNET
L=data/kit/rebuild/chain_H.log
echo "I6 chi-chain lag12 start $(date +%H:%M)" >> $L
test -e results/H9/h9a_lag12_chichain.csv || OMP_NUM_THREADS=4 PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore -u scripts/global/h9a_lag_pairs.py --lag 12 --chi-chain --out results/H9/h9a_lag12_chichain.csv > data/kit/rebuild/exp_I6_lag12.log 2>&1
test -e results/H9/h9a_lag12_chichain.csv && echo "I6 done $(date +%H:%M)" >> $L || echo "I6 failed $(date +%H:%M)" >> $L
