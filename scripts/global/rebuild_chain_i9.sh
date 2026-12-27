cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# I9 EESC: overlays now, base + fine-tune after I5 is scored (GPU after I5). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
gpuok() { until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done; }
CL=models/global/clim_1deg_le2020.npz
for s in rebuild_g4v3_1M_vfad rebuild_balloon_ft_uvrh; do
  ramok; test -e data/train/${s}_ee.npz || eval $P -u scripts/global/add_eesc_feature.py data/train/$s.npz data/train/${s}_ee.npz >> data/kit/rebuild/i9_overlay.log 2>&1
  test -e data/train/${s}_ee.npz || { echo "I9 failed: overlay $s $(date +%H:%M)" >> $L; exit 1; }
done
echo "I9 overlays built $(date +%H:%M)" >> $L
until grep -q "I5 scored\|I5 failed" $L; do sleep 60; done
gpuok; ramok; echo "I9 start $(date +%H:%M)" >> $L
test -e models/rebuild/i9_base.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_ee.npz --out models/rebuild/i9_base.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i9_base.toml > data/kit/rebuild/train_i9_base.log 2>&1
test -e models/rebuild/i9_base.pt || { echo "I9 failed: base train $(date +%H:%M)" >> $L; exit 1; }
echo "i9_base trained $(date +%H:%M)" >> $L
gpuok; ramok
test -e models/rebuild/i9_ft.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_ee.npz --out models/rebuild/i9_ft.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i9_ft.toml > data/kit/rebuild/train_i9_ft.log 2>&1
test -e models/rebuild/i9_ft.pt || { echo "I9 failed: ft train $(date +%H:%M)" >> $L; exit 1; }
echo "i9_ft trained $(date +%H:%M)" >> $L
for a in i9_base i9_ft; do
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "I9 failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
done
test -e data/kit/rebuild/exp_I9.log || eval $P scripts/global/rebuild_t46_score.py t46c_wind_half i9_base t59p_uvrh t59p_uvrh_s100 i9_ft > data/kit/rebuild/exp_I9.log 2>&1
echo "I9 scored $(date +%H:%M)" >> $L
