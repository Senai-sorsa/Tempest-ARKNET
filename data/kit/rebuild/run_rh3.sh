cd /c/Users/Senai/Tempest-ARKNET
# RH3: RH2 rung 2 - out of time t59p_b5f is under-spread (sd/rmse 0.74, x1.2 -> 0.88); try x1.35 / x1.5 at 0-5 km. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 nice .venv/Scripts/python -W ignore"
O=data/kit/rebuild
echo "RH3 start $(date +%H:%M)" >> $L
for f in 1.35 1.5; do n=rh_b5_x${f/./}; test -e $O/$n.npz || eval $P scripts/global/rh_snap.py rh_b5_t59p_b5f $n 101 0 5000 $f >> $O/rh3_snap.log 2>&1; done
test -e $O/exp_RH3.log || eval $P scripts/global/rebuild_rh.py score --tag b5 rh_b5_t59p_b5f rh_b5_x12 rh_b5_x135 rh_b5_x15 > $O/exp_RH3.log 2>&1
test -s $O/exp_RH3.log && echo "RH3 scored $(date +%H:%M)" >> $L || echo "RH3 failed $(date +%H:%M)" >> $L
