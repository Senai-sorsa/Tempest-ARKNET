cd /c/Users/Senai/Tempest-ARKNET
# I9b: EESC x polar spring weight (eesc_pol) on top of I9's eesc. Overlays (CPU), then base + ft once SB3 has trained and a GPU slot is free. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 60; done; }
until grep -q "SB3 data built\|SB3 failed" $L; do sleep 60; done
for s in rebuild_g4v3_1M_vfad rebuild_balloon_ft_uvrh; do
  ramok 8000000; test -e data/train/${s}_eep.npz || eval $P -u scripts/global/add_eesc_feature.py data/train/$s.npz data/train/${s}_eep.npz --polar >> data/kit/rebuild/i9b_overlay.log 2>&1
  test -e data/train/${s}_eep.npz || { echo "I9b failed: overlay $s $(date +%H:%M)" >> $L; exit 1; }
done
echo "I9b overlays built $(date +%H:%M)" >> $L
until grep -q "sb3_uv12 trained\|SB3 failed" $L; do sleep 60; done
slot; echo "I9b start $(date +%H:%M)" >> $L
test -e models/rebuild/i9b_base.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_eep.npz --out models/rebuild/i9b_base.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i9b_base.toml > data/kit/rebuild/train_i9b_base.log 2>&1
test -e models/rebuild/i9b_base.pt || { echo "I9b failed: base train $(date +%H:%M)" >> $L; exit 1; }
echo "i9b_base trained $(date +%H:%M)" >> $L
slot
test -e models/rebuild/i9b_ft.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_eep.npz --out models/rebuild/i9b_ft.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i9b_ft.toml > data/kit/rebuild/train_i9b_ft.log 2>&1
test -e models/rebuild/i9b_ft.pt || { echo "I9b failed: ft train $(date +%H:%M)" >> $L; exit 1; }
echo "i9b_ft trained $(date +%H:%M)" >> $L
for a in i9b_base i9b_ft; do
  ramok 4000000; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "I9b failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
done
test -e data/kit/rebuild/exp_I9b.log || eval $P scripts/global/rebuild_t46_score.py t46c_wind_half i9_base i9b_base t59p_uvrh i9_ft i9c_ft_s100 i9b_ft > data/kit/rebuild/exp_I9b.log 2>&1
echo "I9b scored $(date +%H:%M)" >> $L
