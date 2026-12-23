cd /c/Users/Senai/Tempest-ARKNET
# PR2: sb4_ee recipe on polar-oversampled balloon rows (K=4). Trains while SB11g/SB11h score on CPU; scores after SB11h. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
a=pr2_polarbal4; D=data/train/rebuild_balloon_ft_uvrh_ee_pol4.npz
ram 8000000
test -e $D || eval $P scripts/global/build_polar_dup.py data/train/rebuild_balloon_ft_uvrh_ee.npz $D 4 >> data/kit/rebuild/build_pol4.log 2>&1
test -e $D || { echo "PR2 failed: build $(date +%H:%M)" >> $L; exit 1; }
slot; echo "PR2 $a start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "PR2 failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ram 6000000
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "PR2 failed: bench $(date +%H:%M)" >> $L; exit 1; }
until grep -qE "SB11h (scored|failed)" $L; do sleep 120; done
A="sb4_ee $a"
test -e data/kit/rebuild/exp_PR2.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 $A > data/kit/rebuild/exp_PR2.log 2>&1
test -e data/kit/rebuild/exp_zone_PR2.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_PR2.log 2>&1
test -e data/kit/rebuild/exp_qbo_PR2.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_PR2.log 2>&1
echo "PR2 scored $(date +%H:%M)" >> $L
