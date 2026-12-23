cd /c/Users/Senai/Tempest-ARKNET
# FIN-4a (2026-12-07): i5f_ft recipe + antithetic noise pairs (configs/rebuild/fin4a_anti.toml). nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
a=fin4a_anti
slot; echo "FIN4a start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "FIN4a failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "FIN4a trained $(date +%H:%M)" >> $L
ram 6000000; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "FIN4a failed: bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_FIN4a.log || eval $P scripts/global/rebuild_t46_score.py i5f_ft i5f_ft_s100 $a > data/kit/rebuild/exp_FIN4a.log 2>&1
echo "FIN4a scored $(date +%H:%M)" >> $L
