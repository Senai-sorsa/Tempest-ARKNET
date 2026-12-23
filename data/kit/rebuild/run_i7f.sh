cd /c/Users/Senai/Tempest-ARKNET
# I7f: SB4 recipe on the I7c 400k-ERA5 mix (+ EESC overlay), after I7e scores; then QBO splits of I7e and I7f. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=i7f_sb4mix400; D=data/train/rebuild_obsop_mix_ee.npz
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
ram 7000000
test -e $D || eval $P -u scripts/global/add_eesc_feature.py data/train/rebuild_obsop_mix.npz $D > data/kit/rebuild/i7f_overlay.log 2>&1
test -e $D || { echo "I7f failed: overlay $(date +%H:%M)" >> $L; exit 1; }
echo "I7f overlay built $(date +%H:%M)" >> $L
until grep -q "I7e scored\|I7e failed" $L; do sleep 60; done
ram 6000000
test -e data/kit/rebuild/exp_qbo_I7e.log || eval $P scripts/global/rebuild_qbo_score.py sb4_ee i7c_steps i7d_era100k i7e_sb4mix > data/kit/rebuild/exp_qbo_I7e.log 2>&1
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done
echo "I7f start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "I7f failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ram 6000000
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "I7f failed: bench $(date +%H:%M)" >> $L; exit 1; }
ram 6000000
test -e data/kit/rebuild/exp_I7f.log || eval $P scripts/global/rebuild_t46_score.py t59p_uvrh sb4_ee sb4_ee_s100 i7c_steps i7e_sb4mix $a > data/kit/rebuild/exp_I7f.log 2>&1
test -e data/kit/rebuild/exp_zone_I7f.log || eval $P scripts/global/rebuild_zone_score.py sb4_ee i7c_steps i7e_sb4mix $a > data/kit/rebuild/exp_zone_I7f.log 2>&1
test -e data/kit/rebuild/exp_qbo_I7f.log || eval $P scripts/global/rebuild_qbo_score.py sb4_ee i7c_steps i7e_sb4mix $a > data/kit/rebuild/exp_qbo_I7f.log 2>&1
echo "I7f scored $(date +%H:%M)" >> $L
