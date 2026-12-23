cd /c/Users/Senai/Tempest-ARKNET
# RA77b (rung 2, 10000 steps): frozen i5f_ft + learned observation head; scored vs localised EnKF / reweighting on DEV 2022. nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
slot; echo "RA77b start $(date +%H:%M)" >> $L
a=ra77b_obs
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "RA77b failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "RA77b trained $(date +%H:%M)" >> $L
for s in pad quad sonde; do
  ram 6000000; test -e data/kit/rebuild/${a}_$s.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --obs $s --model-out ${a}_$s > data/kit/rebuild/bench_${a}_$s.log 2>&1
  test -e data/kit/rebuild/${a}_$s.npz || { echo "RA77b failed: bench $s $(date +%H:%M)" >> $L; exit 1; }
done
test -e data/kit/rebuild/exp_RA77b.log || eval $P scripts/global/rebuild_obs_eval.py i5f_ft pad=${a}_pad quad=${a}_quad sonde=${a}_sonde > data/kit/rebuild/exp_RA77b.log 2>&1
echo "RA77b scored $(date +%H:%M)" >> $L
