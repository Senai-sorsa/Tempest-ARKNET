cd /c/Users/Senai/Tempest-ARKNET
# RH4: is the out-of-time RH inflation gain (RH3, x1.35 best) a model effect? Same factors on DEV on the non-RH T59p bench (the b5f recipe). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 nice .venv/Scripts/python -W ignore"
O=data/kit/rebuild; B=rh_t59p_balloon_wbank_t17s500
echo "RH4 start $(date +%H:%M)" >> $L
for f in 1.2 1.35 1.5; do n=rh_t59pw_x${f/./}; test -e $O/$n.npz || eval $P scripts/global/rh_snap.py $B $n 101 0 5000 $f >> $O/rh4_snap.log 2>&1; done
test -e $O/exp_RH4.log || eval $P scripts/global/rebuild_rh.py score $B rh_t59pw_x12 rh_t59pw_x135 rh_t59pw_x15 rh_t59p_uvrh > $O/exp_RH4.log 2>&1
test -s $O/exp_RH4.log && echo "RH4 scored $(date +%H:%M)" >> $L || echo "RH4 failed $(date +%H:%M)" >> $L
