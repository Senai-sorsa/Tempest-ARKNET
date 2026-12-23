cd /c/Users/Senai/Tempest-ARKNET
# I5f: I5d recipe on the SB11n anchor (zmin 11 km), fine-tune only from i5d_base. Starts after I5e scores. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
a=i5f_ft
until grep -qE "I5e (scored|failed)" $L; do sleep 120; done
sleep 600   # let run_sb11o.sh (same trigger) take its slot first
slot; echo "I5f start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd.npz --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "I5f failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ram 6000000; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "I5f failed: bench $(date +%H:%M)" >> $L; exit 1; }
A="sb11n_anchor11k_taper4500 i5d_ft i5d_ft_s100 $a"
test -e data/kit/rebuild/exp_I5f.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb4_ee $A > data/kit/rebuild/exp_I5f.log 2>&1
test -e data/kit/rebuild/exp_zone_I5f.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_I5f.log 2>&1
test -e data/kit/rebuild/exp_qbo_I5f.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_I5f.log 2>&1
test -e data/kit/rebuild/exp_I5f_oro.log || eval $P $S/oro_split.py $A > data/kit/rebuild/exp_I5f_oro.log 2>&1
echo "I5f scored $(date +%H:%M)" >> $L
