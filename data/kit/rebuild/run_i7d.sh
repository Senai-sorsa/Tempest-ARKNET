cd /c/Users/Senai/Tempest-ARKNET
# I7d: I7c recipe on a 100k-ERA5 mix (87 % balloon), steps 3450. Mix build (CPU) when RAM allows, GPU slot after I9d starts. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=i7d_era100k; D=data/train/rebuild_obsop_mix100k.npz
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 10000000 ]; do sleep 60; done
test -e $D || eval $P -u scripts/global/build_obsop_mix.py data/train/rebuild_balloon_ft_uvrh.npz data/train/rebuild_g4v3_1M_vfad.npz $D --n 100000 --max-year 2021 > data/kit/rebuild/i7d_mix.log 2>&1
test -e $D || { echo "I7d failed: mix $(date +%H:%M)" >> $L; exit 1; }
echo "I7d mix built $(date +%H:%M)" >> $L
until grep -q "I9d start\|I9d failed" $L; do sleep 60; done; sleep 300
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 95; done
echo "I7d start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "I7d failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "I7d failed: bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_I7d.log || eval $P scripts/global/rebuild_t46_score.py t59p_uvrh t59p_uvrh_s100 i7b_sig800 i7c_steps $a > data/kit/rebuild/exp_I7d.log 2>&1
echo "I7d scored $(date +%H:%M)" >> $L
