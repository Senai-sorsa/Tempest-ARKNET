cd /c/Users/Senai/Tempest-ARKNET
# I5is (2026-12-06 12:5x): seed check of i5i_ft (seed 100, init i5i_base); trains after "I5fs scored". Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
D=data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25_tfuh.npz
until grep -qE "I5fs (scored|failed)" $L; do sleep 120; done
a=i5i_ft_s100
slot; echo "I5is start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "I5is failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ram 6000000; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "I5is failed: bench $(date +%H:%M)" >> $L; exit 1; }
true
A="i5f_ft i5f_ft_s100 i5i_ft i5i_ft_s100"
test -e data/kit/rebuild/exp_I5is.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb4_ee $A > data/kit/rebuild/exp_I5is.log 2>&1
test -e data/kit/rebuild/exp_zone_I5is.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_I5is.log 2>&1
test -e data/kit/rebuild/exp_qbo_I5is.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_I5is.log 2>&1
test -e data/kit/rebuild/exp_I5is_oro.log || eval $P $S/oro_split.py $A > data/kit/rebuild/exp_I5is_oro.log 2>&1
echo "I5is scored $(date +%H:%M)" >> $L
