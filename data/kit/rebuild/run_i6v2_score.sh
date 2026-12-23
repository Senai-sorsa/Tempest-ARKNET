cd /c/Users/Senai/Tempest-ARKNET
L=data/kit/rebuild/chain_H.log
until grep -q "I6v2 done" $L; do sleep 60; done
R=results/H9
test -e data/kit/rebuild/exp_I6v2_tail.log || env PYTHONPATH=. .venv/Scripts/python -u scripts/global/i6_tail_score.py $R/h9a_lag12_v2base_diffs.npz $R/h9a_lag12_v2chi05_diffs.npz $R/h9a_lag12_v2chi00_diffs.npz > data/kit/rebuild/exp_I6v2_tail.log 2>&1 && echo "I6v2 scored $(date +%H:%M)" >> $L || echo "I6v2 failed tail $(date +%H:%M)" >> $L
