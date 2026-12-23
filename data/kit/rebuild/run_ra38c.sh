cd /c/Users/Senai/Tempest-ARKNET
# RA38c: i5i_ft recipe with the 44 DEV stations left out (does the I5i terrain gain transfer off-network?). nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
a=ra38c_i5i_lso_ft
slot; echo "RA38c start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25_tfuh.npz --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --exclude-points data/kit/rebuild/ra38_dev_points.txt --config configs/rebuild/i5i_ft.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "RA38c failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ram 6000000; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "RA38c failed: bench $(date +%H:%M)" >> $L; exit 1; }
A="i5f_ft ra38_lso_ft i5i_ft $a"
test -e data/kit/rebuild/exp_RA38c.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb4_ee $A > data/kit/rebuild/exp_RA38c.log 2>&1
test -e data/kit/rebuild/exp_zone_RA38c.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_RA38c.log 2>&1
test -e data/kit/rebuild/exp_qbo_RA38c.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_RA38c.log 2>&1
test -e data/kit/rebuild/exp_RA38c_oro.log || eval $P $S/oro_split.py $A > data/kit/rebuild/exp_RA38c_oro.log 2>&1
echo "RA38c scored $(date +%H:%M)" >> $L
