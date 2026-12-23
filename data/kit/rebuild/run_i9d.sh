cd /c/Users/Senai/Tempest-ARKNET
# I9d: i9b_ft seed 100 (low-level T gain check). Takes a GPU slot after SB4b starts. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=i9d_ft_s100; D=data/train/rebuild_balloon_ft_uvrh_eep.npz
until grep -q "SB4b start\|SB4b failed" $L; do sleep 60; done; sleep 300
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done
echo "I9d start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "I9d failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "I9d failed: bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_I9d.log || eval $P scripts/global/rebuild_t46_score.py t59p_uvrh t59p_uvrh_s100 i9_ft i9c_ft_s100 i9b_ft i9d_ft_s100 > data/kit/rebuild/exp_I9d.log 2>&1
echo "I9d scored $(date +%H:%M)" >> $L
