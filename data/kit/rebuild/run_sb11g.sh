cd /c/Users/Senai/Tempest-ARKNET
# SB11g: SB11f taper + half rows (ft_anchor_frac 0.5). Trains while SB11f scores on CPU (01:3x: GPU idle); scores after SB11f. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
a=sb11g_anchor12k_taper_half; D=data/train/rebuild_balloon_ft_uvrh_ee.npz
slot; echo "SB11g $a start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "SB11g failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ram 6000000
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "SB11g failed: bench $(date +%H:%M)" >> $L; exit 1; }
until grep -qE "SB11f (scored|failed)" $L; do sleep 120; done
A="sb4_ee sb11e_anchor12k_half sb11f_anchor12k_taper $a"
test -e data/kit/rebuild/exp_SB11g.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 $A > data/kit/rebuild/exp_SB11g.log 2>&1
test -e data/kit/rebuild/exp_zone_SB11g.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_SB11g.log 2>&1
test -e data/kit/rebuild/exp_qbo_SB11g.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_SB11g.log 2>&1
echo "SB11g scored $(date +%H:%M)" >> $L
