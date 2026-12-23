cd /c/Users/Senai/Tempest-ARKNET
# BR17: fit the 10-200 m lapse quantile map on b5 (<= 2021), apply to DEV ra78h_tz1k members, score (CPU). nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=4 PYTHONPATH=. PYTHONIOENCODING=utf-8 nice -n 10 .venv/Scripts/python -W ignore"
grep -q "BR17 b5 sampled" $L || { echo "BR17 failed: no b5 sample $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_BR17_fit.log || eval $P $S/br17.py "$(pwd -W)" > data/kit/rebuild/exp_BR17_fit.log 2>&1
test -e data/kit/rebuild/br17_lqm.npz && test -e data/kit/rebuild/br17_lqm50.npz || { echo "BR17 failed: fit $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_BR17.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee i5f_ft ra78h_tz1k br17_lqm br17_lqm50 > data/kit/rebuild/exp_BR17.log 2>&1
test -e data/kit/rebuild/exp_BR17_blh.log || eval $P $S/ra78a2.py "$(pwd -W)" i5f_ft ra78h_tz1k br17_lqm br17_lqm50 dev_clim > data/kit/rebuild/exp_BR17_blh.log 2>&1
test -e data/kit/rebuild/exp_BR17_bias.log || eval $P $S/br1_bias.py "$(pwd -W)" i5f_ft ra78h_tz1k br17_lqm br17_lqm50 > data/kit/rebuild/exp_BR17_bias.log 2>&1
echo "BR17 scored $(date +%H:%M)" >> $L
