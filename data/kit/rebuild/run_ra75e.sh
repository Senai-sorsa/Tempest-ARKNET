cd /c/Users/Senai/Tempest-ARKNET
# RA75e: station-dropout early stop; runs only if RA75d fails (judged by hand: start it then). nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
slot; echo "RA75e start $(date +%H:%M)" >> $L
a=ra75e_flowhead; b=ra75e_lso_flowhead
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --val-points data/kit/rebuild/ra75e_val_points.txt --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "RA75e failed: train $(date +%H:%M)" >> $L; exit 1; }
slot; test -e models/rebuild/$b.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$b.pt --max-year 2021 --min-year 1991 --exclude-points data/kit/rebuild/ra38_dev_points.txt --val-points data/kit/rebuild/ra75e_val_points.txt --config configs/rebuild/$b.toml > data/kit/rebuild/train_$b.log 2>&1
test -e models/rebuild/$b.pt || { echo "RA75e failed: train lso $(date +%H:%M)" >> $L; exit 1; }
echo "RA75e trained $(date +%H:%M)" >> $L
for m in $a $b; do
  ram 6000000; test -e data/kit/rebuild/$m.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$m.pt --raw --model-out $m > data/kit/rebuild/bench_$m.log 2>&1
  test -e data/kit/rebuild/$m.npz || { echo "RA75e failed: bench $m $(date +%H:%M)" >> $L; exit 1; }
done
A="i5f_ft ra75d_flowhead $a ra38_lso_ft ra75d_lso_flowhead $b"
test -e data/kit/rebuild/exp_RA75e.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb4_ee $A > data/kit/rebuild/exp_RA75e.log 2>&1
test -e data/kit/rebuild/exp_RA75e_oro.log || eval $P $S/oro_split.py $A > data/kit/rebuild/exp_RA75e_oro.log 2>&1
test -e data/kit/rebuild/exp_zone_RA75e.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_RA75e.log 2>&1
echo "RA75e scored $(date +%H:%M)" >> $L
