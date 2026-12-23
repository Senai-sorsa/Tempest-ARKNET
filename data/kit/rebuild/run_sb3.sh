cd /c/Users/Senai/Tempest-ARKNET
# SB3: SB2 (T bank capped at 10 km) + balloon u,v targets capped at 12 km (SB2 narrowed T spread above 12 km below t46c's yet kept tw T<q10 +1.9 %, so spread is not the whole cause). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=sb3_uv12; D=data/train/rebuild_balloon_ft_uvrh_uv12.npz
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ]; do sleep 60; done
echo "SB3 start $(date +%H:%M)" >> $L
test -e $D || eval $P -u scripts/global/build_balloon_ft.py --vars u,v,RH --max-h-var u:12000,v:12000 --base data/train/rebuild_g4v3_1M_vfad.npz --out $D > data/kit/rebuild/build_$a.log 2>&1
test -e $D || { echo "SB3 failed: build $(date +%H:%M)" >> $L; exit 1; }
echo "SB3 data built $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(ps aux | grep -c '[p]ython.*generator.train' )" -lt 2 ]; do sleep 60; done
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "SB3 failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "SB3 failed: bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_SB3.log || eval $P scripts/global/rebuild_t46_score.py t59p_uvrh t59p_uvrh_s100 sb2_tzmax10 sb_t59_T12 $a > data/kit/rebuild/exp_SB3.log 2>&1
echo "SB3 scored $(date +%H:%M)" >> $L
