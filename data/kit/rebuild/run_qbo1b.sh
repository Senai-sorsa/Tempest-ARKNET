cd /c/Users/Senai/Tempest-ARKNET
# QBO1b: QBO1 ft + ft_anchor_zmin 12 km (anchor qbo1_base). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=qbo1b_anchor12k; D=data/train/rebuild_balloon_ft_uvrh_ee_qnl.npz
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done
echo "QBO1b start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "QBO1b failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ram 6000000
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "QBO1b failed: bench $(date +%H:%M)" >> $L; exit 1; }
ram 6000000
until [ -e data/kit/rebuild/sb11_anchor12k.npz ] || grep -q "SB11 failed" $L; do sleep 120; done
test -e data/kit/rebuild/exp_QBO1b.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee sb4_ee_s100 qbo1_ft sb10_uvT12 sb11_anchor12k $a > data/kit/rebuild/exp_QBO1b.log 2>&1
test -e data/kit/rebuild/exp_zone_QBO1b.log || eval $P scripts/global/rebuild_zone_score.py sb4_ee qbo1_ft sb10_uvT12 sb11_anchor12k $a > data/kit/rebuild/exp_zone_QBO1b.log 2>&1
test -e data/kit/rebuild/exp_qbo_QBO1b.log || eval $P scripts/global/rebuild_qbo_score.py sb4_ee qbo1_ft sb10_uvT12 sb11_anchor12k $a > data/kit/rebuild/exp_qbo_QBO1b.log 2>&1
echo "QBO1b scored $(date +%H:%M)" >> $L
