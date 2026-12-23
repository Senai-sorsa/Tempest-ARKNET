cd /c/Users/Senai/Tempest-ARKNET
# RA77r23: RA77b head (ra77b_obs) with REAL ASOS 10 m observations paired to 2023 (selection-year) launches; confirms RA77br. nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
F=data/kit/rebuild/ra77_asos_pad_2023.csv
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
ram 6000000; echo "RA77r23 start $(date +%H:%M)" >> $L
test -e $F || eval $P -u scripts/global/ra77_asos_pairs.py --year 2023 > data/kit/rebuild/pairs_ra77_asos_2023.log 2>&1
test -e $F || { echo "RA77r23 failed: pairs $(date +%H:%M)" >> $L; exit 1; }
a=ra77b_obs
test -e data/kit/rebuild/${a}_asos23.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --obs pad --obs-year 2023 --obs-file $F --model-out ${a}_asos23 > data/kit/rebuild/bench_${a}_asos23.log 2>&1
test -e data/kit/rebuild/${a}_asos23.npz || { echo "RA77r23 failed: bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_RA77r23.log || eval $P scripts/global/rebuild_obs_eval.py i5f_ft pad=${a}_asos23 file=$F year=2023 > data/kit/rebuild/exp_RA77r23.log 2>&1
echo "RA77r23 scored $(date +%H:%M)" >> $L
