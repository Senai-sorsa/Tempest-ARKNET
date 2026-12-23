cd /c/Users/Senai/Tempest-ARKNET
# SB11n: SB11k with the anchor from 11 km. Starts on a free GPU slot (beside I5d ft); scores after I5d. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
a=sb11n_anchor11k_taper4500; D=data/train/rebuild_balloon_ft_uvrh_ee.npz
slot; echo "SB11n $a start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "SB11n failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ram 6000000
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "SB11n failed: bench $(date +%H:%M)" >> $L; exit 1; }
until grep -qE "I5d (scored|failed)" $L; do sleep 120; done
A="sb4_ee sb11k_anchor12k_taper4500 sb11k_anchor12k_taper4500_s100 sb11m_anchor13k_taper4500 $a"
test -e data/kit/rebuild/exp_SB11n.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 $A > data/kit/rebuild/exp_SB11n.log 2>&1
test -e data/kit/rebuild/exp_zone_SB11n.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_SB11n.log 2>&1
test -e data/kit/rebuild/exp_qbo_SB11n.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_SB11n.log 2>&1
echo "SB11n scored $(date +%H:%M)" >> $L
