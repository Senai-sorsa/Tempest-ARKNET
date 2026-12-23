cd /c/Users/Senai/Tempest-ARKNET
# PR1: I7e recipe on a polar-x3 100k-ERA5 mix (+ EESC overlay). Mix + overlay (CPU), then a free GPU slot. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=pr1_polar3; M=data/train/rebuild_obsop_mix100k_p3.npz; D=data/train/rebuild_obsop_mix100k_p3_ee.npz
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 10000000 ]; do sleep 60; done
test -e $M || eval $P -u scripts/global/build_obsop_mix.py data/train/rebuild_balloon_ft_uvrh.npz data/train/rebuild_g4v3_1M_vfad.npz $M --n 100000 --max-year 2021 --polar-weight 3 > data/kit/rebuild/pr1_mix.log 2>&1
test -e $M || { echo "PR1 failed: mix $(date +%H:%M)" >> $L; exit 1; }
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
test -e $D || eval $P -u scripts/global/add_eesc_feature.py $M $D > data/kit/rebuild/pr1_overlay.log 2>&1
test -e $D || { echo "PR1 failed: overlay $(date +%H:%M)" >> $L; exit 1; }
echo "PR1 mix built $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done
echo "PR1 start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "PR1 failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "PR1 failed: bench $(date +%H:%M)" >> $L; exit 1; }
until grep -q "SB11b scored\|SB11b failed" $L; do sleep 60; done
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
test -e data/kit/rebuild/exp_PR1.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee sb4_ee_s100 i7e_sb4mix $a > data/kit/rebuild/exp_PR1.log 2>&1
test -e data/kit/rebuild/exp_zone_PR1.log || eval $P scripts/global/rebuild_zone_score.py sb4_ee i7e_sb4mix $a > data/kit/rebuild/exp_zone_PR1.log 2>&1
test -e data/kit/rebuild/exp_qbo_PR1.log || eval $P scripts/global/rebuild_qbo_score.py sb4_ee i7e_sb4mix $a > data/kit/rebuild/exp_qbo_PR1.log 2>&1
echo "PR1 scored $(date +%H:%M)" >> $L
