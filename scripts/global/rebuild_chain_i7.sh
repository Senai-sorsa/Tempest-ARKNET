cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# I7 observation-operator fine-tune: GPU after I9 is scored. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
gpuok() { until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done; }
until grep -q "I9 scored\|I9 failed" $L; do sleep 60; done
gpuok; ramok; echo "I7 start $(date +%H:%M)" >> $L
test -e models/rebuild/i7_obsop.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_obsop_mix.npz --out models/rebuild/i7_obsop.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i7_obsop.toml > data/kit/rebuild/train_i7_obsop.log 2>&1
test -e models/rebuild/i7_obsop.pt || { echo "I7 failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "i7_obsop trained $(date +%H:%M)" >> $L
ramok; test -e data/kit/rebuild/i7_obsop.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/i7_obsop.pt --raw --model-out i7_obsop > data/kit/rebuild/bench_i7_obsop.log 2>&1
test -e data/kit/rebuild/i7_obsop.npz || { echo "I7 failed: bench $(date +%H:%M)" >> $L; exit 1; }
ramok; test -e data/kit/rebuild/rh_i7_obsop.npz || eval $P -u scripts/global/rebuild_rh.py model --pt models/rebuild/i7_obsop.pt --raw --model-out rh_i7_obsop > data/kit/rebuild/bench_rh_i7_obsop.log 2>&1
test -e data/kit/rebuild/exp_I7.log || eval $P scripts/global/rebuild_t46_score.py t46c_wind_half t59p_uvrh t59p_uvrh_s100 i7_obsop > data/kit/rebuild/exp_I7.log 2>&1
test -e data/kit/rebuild/exp_RH_I7.log || eval $P scripts/global/rebuild_rh.py score rh_t59p_uvrh rh_i7_obsop clim > data/kit/rebuild/exp_RH_I7.log 2>&1
echo "I7 scored $(date +%H:%M)" >> $L
