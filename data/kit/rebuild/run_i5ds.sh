cd /c/Users/Senai/Tempest-ARKNET
# I5ds: I5d fine-tune seed 100 + QBO score of both seeds. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
a=i5d_ft_s100
slot; echo "I5ds start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd.npz --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "I5ds failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ram 6000000
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "I5ds failed: bench $(date +%H:%M)" >> $L; exit 1; }
until grep -qE "SB11n (scored|failed)" $L; do sleep 120; done
A="sb4_ee_s100 sb11k_anchor12k_taper4500 sb11k_anchor12k_taper4500_s100 i5d_ft $a"
test -e data/kit/rebuild/exp_I5ds.log || eval $P scripts/global/rebuild_t46_score.py $A > data/kit/rebuild/exp_I5ds.log 2>&1
test -e data/kit/rebuild/exp_qbo_I5ds.log || eval $P scripts/global/rebuild_qbo_score.py sb4_ee $A > data/kit/rebuild/exp_qbo_I5ds.log 2>&1
test -e data/kit/rebuild/exp_I5ds_oro.log || eval $P $S/oro_split.py sb11k_anchor12k_taper4500 sb11k_anchor12k_taper4500_s100 i5d_ft $a > data/kit/rebuild/exp_I5ds_oro.log 2>&1
echo "I5ds scored $(date +%H:%M)" >> $L
