cd /c/Users/Senai/Tempest-ARKNET
# WT6: member wind-speed quantile map 1-5 km (fit b5 2019-21) on top of br17b_s4w70, scored on DEV (CPU). nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=4 PYTHONPATH=. PYTHONIOENCODING=utf-8 nice -n 10 .venv/Scripts/python -W ignore"
echo "WT6 start $(date +%H:%M)" >> $L
test -e data/kit/rebuild/exp_WT6_fit.log || eval $P /c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/wt6.py "$(pwd -W)" > data/kit/rebuild/exp_WT6_fit.log 2>&1
test -e data/kit/rebuild/wt6_qm50.npz || { echo "WT6 failed: fit $(date +%H:%M)" >> $L; exit 1; }
A="ra78h_tz1k br17b_s4w70 wt6_qm50 wt6_qm100"
test -e data/kit/rebuild/exp_WT6.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee $A > data/kit/rebuild/exp_WT6.log 2>&1
echo "WT6 scored $(date +%H:%M)" >> $L
