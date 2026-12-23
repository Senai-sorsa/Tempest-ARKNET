cd /c/Users/Senai/Tempest-ARKNET
# RA23e: i5f_ft + superadiabatic_weight 0.01, floor 1 km (member realism, loss side). nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
a=ra23e_superad01_z1k
slot; echo "RA23e start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "RA23e failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ram 6000000; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "RA23e failed: bench $(date +%H:%M)" >> $L; exit 1; }
A="i5f_ft ra23d_superad03_z1k $a"
test -e data/kit/rebuild/exp_RA23e.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb4_ee $A > data/kit/rebuild/exp_RA23e.log 2>&1
test -e data/kit/rebuild/exp_zone_RA23e.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_RA23e.log 2>&1
test -e data/kit/rebuild/exp_qbo_RA23e.log || eval $P scripts/global/rebuild_qbo_score.py $A > data/kit/rebuild/exp_qbo_RA23e.log 2>&1
test -e data/kit/rebuild/exp_RA23e_oro.log || eval $P $S/oro_split.py $A > data/kit/rebuild/exp_RA23e_oro.log 2>&1
test -e data/kit/rebuild/exp_RA23e_phys.log || eval $P $S/ra_phys2.py t43_am_daily i5f_ft ra23d_superad03_z1k $a > data/kit/rebuild/exp_RA23e_phys.log 2>&1
echo "RA23e scored $(date +%H:%M)" >> $L
