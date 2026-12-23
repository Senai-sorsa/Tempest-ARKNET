cd /c/Users/Senai/Tempest-ARKNET
# SB5: sb2 + T bank faded out above 12 km (depart_var_zmax). Takes the GPU slot after I7c starts. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=sb5_tbank12; D=data/train/rebuild_balloon_ft_uvrh.npz
until grep -q "I7c start\|I7c failed" $L; do sleep 60; done; sleep 300
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 75; done
echo "SB5 start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "SB5 failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "SB5 failed: bench $(date +%H:%M)" >> $L; exit 1; }
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
test -e data/kit/rebuild/exp_SB5.log || eval $P scripts/global/rebuild_t46_score.py t46c_wind_half t59d_balloon_uv t59p_uvrh t59p_uvrh_s100 sb2_tzmax10 sb_t59_T12 $a > data/kit/rebuild/exp_SB5.log 2>&1
echo "SB5 scored $(date +%H:%M)" >> $L
