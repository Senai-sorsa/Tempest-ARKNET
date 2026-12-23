cd /c/Users/Senai/Tempest-ARKNET
# SB2: in-model version of SB1 (T bank x1.7 capped at 10 km), ft from t46c_wind_half on the H5d data. Runs beside the I-chain when RAM and GPU allow. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=sb2_tzmax10; D=data/train/rebuild_balloon_ft_uvrh.npz
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ]; do sleep 60; done
echo "SB2 start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "SB2 failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "SB2 failed: bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_SB2.log || eval $P scripts/global/rebuild_t46_score.py t59p_uvrh t59p_uvrh_s100 sb_t59_T12 $a > data/kit/rebuild/exp_SB2.log 2>&1
echo "SB2 scored $(date +%H:%M)" >> $L
