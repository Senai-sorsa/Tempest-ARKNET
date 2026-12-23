cd /c/Users/Senai/Tempest-ARKNET
# RH2: out-of-time check of the RH spread inflation (I4d probe): t59p_b5f (<= 2018) on 2019-21. Run with nohup bash <file> &
# Relaunched 01:0x: the model step waits for SB11e scoring so at most 2 heavy jobs run (SB11f train + this).
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 nice .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
O=data/kit/rebuild
test -e $O/b5_truth_rh.npz || { echo "RH2 failed: truth missing $(date +%H:%M)" >> $L; exit 1; }
until grep -qE "SB11e (scored|failed)" $L; do sleep 120; done
ram 7000000; echo "RH2 model start $(date +%H:%M)" >> $L
test -e $O/rh_b5_t59p_b5f.npz || eval $P -u scripts/global/rebuild_rh.py model --pt models/rebuild/t59p_b5f.pt --raw --tag b5 --model-out rh_b5_t59p_b5f > $O/bench_rh_b5_t59p_b5f.log 2>&1
test -e $O/rh_b5_t59p_b5f.npz || { echo "RH2 failed: model $(date +%H:%M)" >> $L; exit 1; }
for f in 1.1 1.2; do test -e $O/rh_b5_x${f/./}.npz || eval $P scripts/global/rh_snap.py rh_b5_t59p_b5f rh_b5_x${f/./} 101 0 5000 $f >> $O/rh2_snap.log 2>&1; done
test -e $O/exp_RH2.log || eval $P scripts/global/rebuild_rh.py score --tag b5 rh_b5_t59p_b5f rh_b5_x11 rh_b5_x12 > $O/exp_RH2.log 2>&1
echo "RH2 scored $(date +%H:%M)" >> $L
