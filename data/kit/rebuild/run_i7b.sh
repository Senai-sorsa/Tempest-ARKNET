cd /c/Users/Senai/Tempest-ARKNET
# I7b: obs-op start width 800 m. GPU, after I9c trains (at most 2 GPU trainings at once). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=i7b_sig800
until grep -q "i9c_ft_s100 trained\|I9c failed" $L; do sleep 60; done
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ]; do sleep 60; done
echo "I7b start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_obsop_mix.npz --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "I7b failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "I7b failed: bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_I7b.log || eval $P scripts/global/rebuild_t46_score.py t59p_uvrh t59p_uvrh_s100 i7_obsop $a > data/kit/rebuild/exp_I7b.log 2>&1
echo "I7b scored $(date +%H:%M)" >> $L
