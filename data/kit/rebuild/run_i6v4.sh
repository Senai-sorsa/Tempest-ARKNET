cd /c/Users/Senai/Tempest-ARKNET
# I6 ladder v4: chi00 cut big-change misses at 12 h and 24 h for twCRPS -0.7..+1.2 %. Is there a cheaper middle rho (0.25), and does it hold at 6 h (sequence step)? One heavy CPU job beside BUFR. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
P="env PYTHONPATH=. OMP_NUM_THREADS=4 .venv/Scripts/python -u scripts/global/h9a_lag_pairs.py --save-diffs"
echo "I6v4 start $(date +%H:%M)" >> $L
R=results/H9/h9a_lag12_v4
test -e ${R}chi025.csv || $P --lag 12 --chi-chain --chi-rho 0.25 --out ${R}chi025.csv > data/kit/rebuild/exp_I6v4_l12chi025.log 2>&1 || echo "I6v4 failed l12chi025 $(date +%H:%M)" >> $L
R=results/H9/h9a_lag24_v4
test -e ${R}chi025.csv || $P --lag 24 --chi-chain --chi-rho 0.25 --out ${R}chi025.csv > data/kit/rebuild/exp_I6v4_l24chi025.log 2>&1 || echo "I6v4 failed l24chi025 $(date +%H:%M)" >> $L
R=results/H9/h9a_lag6_v4
test -e ${R}base.csv || $P --lag 6 --out ${R}base.csv > data/kit/rebuild/exp_I6v4_l6base.log 2>&1 || echo "I6v4 failed l6base $(date +%H:%M)" >> $L
test -e ${R}chi00.csv || $P --lag 6 --chi-chain --chi-rho 0.0 --out ${R}chi00.csv > data/kit/rebuild/exp_I6v4_l6chi00.log 2>&1 || echo "I6v4 failed l6chi00 $(date +%H:%M)" >> $L
S="env PYTHONPATH=. .venv/Scripts/python -u scripts/global/i6_tail_score.py"
test -e data/kit/rebuild/exp_I6v4_tail.log || { echo "== lag 12: base chi025 chi05 chi00"; $S results/H9/h9a_lag12_v2base_diffs.npz results/H9/h9a_lag12_v4chi025_diffs.npz results/H9/h9a_lag12_v2chi05_diffs.npz results/H9/h9a_lag12_v2chi00_diffs.npz; echo "== lag 24: base chi025 chi05 chi00"; $S results/H9/h9a_lag24_v3base_diffs.npz results/H9/h9a_lag24_v4chi025_diffs.npz results/H9/h9a_lag24_v3chi05_diffs.npz results/H9/h9a_lag24_v3chi00_diffs.npz; echo "== lag 6: base chi00"; $S results/H9/h9a_lag6_v4base_diffs.npz results/H9/h9a_lag6_v4chi00_diffs.npz; } > data/kit/rebuild/exp_I6v4_tail.log 2>&1 && echo "I6v4 scored $(date +%H:%M)" >> $L || echo "I6v4 failed tail $(date +%H:%M)" >> $L
