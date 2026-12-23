cd /c/Users/Senai/Tempest-ARKNET
# RA77br: the RA77b head (ra77b_obs) fed REAL ASOS 10 m observations paired to DEV-2022 launches (ra77_asos_pairs.py). nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
F=data/kit/rebuild/ra77_asos_pad_2022.csv
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
ram 6000000; echo "RA77br start $(date +%H:%M)" >> $L
a=ra77b_obs
test -e data/kit/rebuild/${a}_asos.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --obs pad --obs-file $F --model-out ${a}_asos > data/kit/rebuild/bench_${a}_asos.log 2>&1
test -e data/kit/rebuild/${a}_asos.npz || { echo "RA77br failed: bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_RA77br.log || eval $P scripts/global/rebuild_obs_eval.py i5f_ft pad=${a}_asos file=$F > data/kit/rebuild/exp_RA77br.log 2>&1
echo "RA77br scored $(date +%H:%M)" >> $L
