cd /c/Users/Senai/Tempest-ARKNET
# BR17b: lapse quantile map variants (w 0.7; season x day/night), fit b5 2019-21, scored on DEV (CPU). nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=4 PYTHONPATH=. PYTHONIOENCODING=utf-8 nice -n 10 .venv/Scripts/python -W ignore"
echo "BR17b start $(date +%H:%M)" >> $L
test -e data/kit/rebuild/exp_BR17b_fit.log || eval $P $S/br17b.py "$(pwd -W)" > data/kit/rebuild/exp_BR17b_fit.log 2>&1
test -e data/kit/rebuild/br17b_s4w70.npz || { echo "BR17b failed: fit $(date +%H:%M)" >> $L; exit 1; }
A="ra78h_tz1k br17_lqm50 br17b_w70 br17b_s4w50 br17b_s4w70"
test -e data/kit/rebuild/exp_BR17b.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee $A > data/kit/rebuild/exp_BR17b.log 2>&1
test -e data/kit/rebuild/exp_BR17b_blh.log || eval $P $S/ra78a2.py "$(pwd -W)" $A dev_clim > data/kit/rebuild/exp_BR17b_blh.log 2>&1
test -e data/kit/rebuild/exp_BR17b_bias.log || eval $P $S/br1_bias.py "$(pwd -W)" $A > data/kit/rebuild/exp_BR17b_bias.log 2>&1
echo "BR17b scored $(date +%H:%M)" >> $L
