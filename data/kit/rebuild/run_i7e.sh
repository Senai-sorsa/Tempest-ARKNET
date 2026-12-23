cd /c/Users/Senai/Tempest-ARKNET
# I7e: SB4 recipe on the I7d 100k-ERA5 mix (+ EESC overlay). Overlay (CPU, light), then a free GPU slot. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=i7e_sb4mix; D=data/train/rebuild_obsop_mix100k_ee.npz
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
test -e $D || eval $P -u scripts/global/add_eesc_feature.py data/train/rebuild_obsop_mix100k.npz $D > data/kit/rebuild/i7e_overlay.log 2>&1
test -e $D || { echo "I7e failed: overlay $(date +%H:%M)" >> $L; exit 1; }
echo "I7e overlay built $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done
echo "I7e start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "I7e failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "I7e failed: bench $(date +%H:%M)" >> $L; exit 1; }
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ]; do sleep 60; done
test -e data/kit/rebuild/exp_I7e.log || eval $P scripts/global/rebuild_t46_score.py t59p_uvrh sb4_ee sb4_ee_s100 i7d_era100k $a > data/kit/rebuild/exp_I7e.log 2>&1
test -e data/kit/rebuild/exp_zone_I7e.log || eval $P scripts/global/rebuild_zone_score.py sb4_ee sb4_ee_s100 i7d_era100k $a > data/kit/rebuild/exp_zone_I7e.log 2>&1
echo "I7e scored $(date +%H:%M)" >> $L
