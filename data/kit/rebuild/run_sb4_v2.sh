cd /c/Users/Senai/Tempest-ARKNET
# SB4: i9_ft + SB2 T-bank cap (cold-T tail combination), after SB3 trains, in a free GPU slot. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=sb4_ee; D=data/train/rebuild_balloon_ft_uvrh_ee.npz
until grep -q "sb3_uv12 trained\|SB3 failed" $L; do sleep 60; done
sleep 120
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 90; done
echo "SB4 start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "SB4 failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "SB4 failed: bench $(date +%H:%M)" >> $L; exit 1; }
until grep -q "SB3 scored\|SB3 failed" $L; do sleep 60; done
test -e data/kit/rebuild/exp_SB4.log || eval $P scripts/global/rebuild_t46_score.py t59p_uvrh i9_ft i9c_ft_s100 sb2_tzmax10 $(test -e data/kit/rebuild/sb3_uv12.npz && echo sb3_uv12) $a > data/kit/rebuild/exp_SB4.log 2>&1
echo "SB4 scored $(date +%H:%M)" >> $L
