cd /c/Users/Senai/Tempest-ARKNET
# I7c: I7b with steps 4800 (balloon-update parity with H5d). After SB4 trains, in a free GPU slot. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=i7c_steps; D=data/train/rebuild_obsop_mix.npz
until grep -q "sb4_ee trained\|SB4 failed" $L; do sleep 60; done
sleep 240
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 90; done
echo "I7c start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "I7c failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "I7c failed: bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_I7c.log || eval $P scripts/global/rebuild_t46_score.py t59p_uvrh t59p_uvrh_s100 i7b_sig800 $a > data/kit/rebuild/exp_I7c.log 2>&1
echo "I7c scored $(date +%H:%M)" >> $L
