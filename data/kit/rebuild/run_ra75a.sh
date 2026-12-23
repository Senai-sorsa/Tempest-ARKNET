cd /c/Users/Senai/Tempest-ARKNET
# RA75a (user idea 1): frozen i5f_ft / ra38_lso_ft + flow/noise-aware terrain head (only th_ trains). Waits for the RA23c runner (2-heavy-job rule). nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
while ps | awk '$1==36118' | grep -q .; do sleep 60; done
slot; echo "RA75a start $(date +%H:%M)" >> $L
a=ra75a_flowhead; b=ra75a_lso_flowhead
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "RA75a failed: train $(date +%H:%M)" >> $L; exit 1; }
slot; test -e models/rebuild/$b.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$b.pt --max-year 2021 --min-year 1991 --exclude-points data/kit/rebuild/ra38_dev_points.txt --config configs/rebuild/$b.toml > data/kit/rebuild/train_$b.log 2>&1
test -e models/rebuild/$b.pt || { echo "RA75a failed: train lso $(date +%H:%M)" >> $L; exit 1; }
echo "RA75a trained $(date +%H:%M)" >> $L
for m in $a $b; do
  ram 6000000; test -e data/kit/rebuild/$m.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$m.pt --raw --model-out $m > data/kit/rebuild/bench_$m.log 2>&1
  test -e data/kit/rebuild/$m.npz || { echo "RA75a failed: bench $m $(date +%H:%M)" >> $L; exit 1; }
done
A="i5f_ft $a ra38_lso_ft $b"
test -e data/kit/rebuild/exp_RA75a.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb4_ee $A > data/kit/rebuild/exp_RA75a.log 2>&1
test -e data/kit/rebuild/exp_RA75a_oro.log || eval $P $S/oro_split.py $A > data/kit/rebuild/exp_RA75a_oro.log 2>&1
test -e data/kit/rebuild/exp_zone_RA75a.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_RA75a.log 2>&1
echo "RA75a scored $(date +%H:%M)" >> $L
