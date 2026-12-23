cd /c/Users/Senai/Tempest-ARKNET
# SB11hs: SB11h seed 100. Waits for a GPU slot; scores after SB11i. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
a=sb11h_anchor12k_taper6k_s100; D=data/train/rebuild_balloon_ft_uvrh_ee.npz
slot; echo "SB11hs $a start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "SB11hs failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ram 6000000
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "SB11hs failed: bench $(date +%H:%M)" >> $L; exit 1; }
until grep -qE "SB11i (scored|failed)" $L; do sleep 120; done
A="sb4_ee sb11h_anchor12k_taper6k $a"
test -e data/kit/rebuild/exp_SB11hs.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 $A > data/kit/rebuild/exp_SB11hs.log 2>&1
test -e data/kit/rebuild/exp_zone_SB11hs.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_SB11hs.log 2>&1
test -e data/kit/rebuild/exp_qbo_SB11hs.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_SB11hs.log 2>&1
echo "SB11hs scored $(date +%H:%M)" >> $L
