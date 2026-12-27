cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# I5 flow-frame orography: overlays now (CPU), then base + fine-tune after I4 is scored. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
gpuok() { until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done; }
CL=models/global/clim_1deg_le2020.npz
for s in rebuild_g4v3_1M_vfad rebuild_balloon_ft_uvrh; do
  ramok; test -e data/train/${s}_of.npz || eval $P -u scripts/global/add_oro_flow_feature.py data/train/$s.npz data/train/${s}_of.npz $CL >> data/kit/rebuild/i5_overlay.log 2>&1
  test -e data/train/${s}_of.npz || { echo "I5 failed: overlay $s $(date +%H:%M)" >> $L; exit 1; }
done
echo "I5 overlays built $(date +%H:%M)" >> $L
until grep -q "I4 scored\|I4 failed" $L; do sleep 60; done
gpuok; ramok; echo "I5 start $(date +%H:%M)" >> $L
test -e models/rebuild/i5_base.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_of.npz --out models/rebuild/i5_base.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i5_base.toml > data/kit/rebuild/train_i5_base.log 2>&1
test -e models/rebuild/i5_base.pt || { echo "I5 failed: base train $(date +%H:%M)" >> $L; exit 1; }
echo "i5_base trained $(date +%H:%M)" >> $L
gpuok; ramok
test -e models/rebuild/i5_ft.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_of.npz --out models/rebuild/i5_ft.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i5_ft.toml > data/kit/rebuild/train_i5_ft.log 2>&1
test -e models/rebuild/i5_ft.pt || { echo "I5 failed: ft train $(date +%H:%M)" >> $L; exit 1; }
echo "i5_ft trained $(date +%H:%M)" >> $L
for a in i5_base i5_ft; do
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "I5 failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
done
test -e data/kit/rebuild/exp_I5.log || eval $P scripts/global/rebuild_t46_score.py t46c_wind_half i5_base t59p_uvrh t59p_uvrh_s100 i5_ft > data/kit/rebuild/exp_I5.log 2>&1
echo "I5 scored $(date +%H:%M)" >> $L
