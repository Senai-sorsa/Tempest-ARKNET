cd /c/Users/Senai/Tempest-ARKNET
# SB9: sb4 + polar-only T bank fade above 12 km. Waits for the SB zone split and SB7 training; takes a free GPU slot. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=sb9_polfade; D=data/train/rebuild_balloon_ft_uvrh_ee.npz
until grep -q "zone_SB scored\|zone_SB failed" $L && grep -q "sb7_tdemean12 trained\|SB7 failed" $L; do sleep 60; done; sleep 120
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 75; done
echo "SB9 start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "SB9 failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "SB9 failed: bench $(date +%H:%M)" >> $L; exit 1; }
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
test -e data/kit/rebuild/exp_SB9.log || eval $P scripts/global/rebuild_t46_score.py t59p_uvrh sb2_tzmax10 sb4_ee sb4_ee_s100 sb5_tbank12 $a > data/kit/rebuild/exp_SB9.log 2>&1
test -e data/kit/rebuild/exp_zone_SB9.log || eval $P scripts/global/rebuild_zone_score.py t59p_uvrh sb4_ee sb4_ee_s100 sb5_tbank12 $a > data/kit/rebuild/exp_zone_SB9.log 2>&1
echo "SB9 scored $(date +%H:%M)" >> $L
