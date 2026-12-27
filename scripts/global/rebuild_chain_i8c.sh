cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# I8c low-level T climatology inputs: overlays after I6v2 (one heavy CPU job beside BUFR), base + fine-tune after I7 (GPU). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
gpuok() { until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done; }
CL=models/global/clim_1deg_le2020.npz
until grep -q "I6v2 scored\|I6v2 failed" $L; do sleep 60; done
for s in rebuild_g4v3_1M_vfad rebuild_balloon_ft_uvrh; do
  ramok; test -e data/train/${s}_lt.npz || eval $P -u scripts/global/add_clim_wind_feature.py data/train/$s.npz data/train/${s}_lt.npz $CL lowT >> data/kit/rebuild/i8c_overlay.log 2>&1
  test -e data/train/${s}_lt.npz || { echo "I8c failed: overlay $s $(date +%H:%M)" >> $L; exit 1; }
done
echo "I8c overlays built $(date +%H:%M)" >> $L
until grep -q "I7 scored\|I7 failed" $L; do sleep 60; done
gpuok; ramok; echo "I8c start $(date +%H:%M)" >> $L
test -e models/rebuild/i8c_base.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_lt.npz --out models/rebuild/i8c_base.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i8c_base.toml > data/kit/rebuild/train_i8c_base.log 2>&1
test -e models/rebuild/i8c_base.pt || { echo "I8c failed: base train $(date +%H:%M)" >> $L; exit 1; }
echo "i8c_base trained $(date +%H:%M)" >> $L
gpuok; ramok
test -e models/rebuild/i8c_ft.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_lt.npz --out models/rebuild/i8c_ft.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i8c_ft.toml > data/kit/rebuild/train_i8c_ft.log 2>&1
test -e models/rebuild/i8c_ft.pt || { echo "I8c failed: ft train $(date +%H:%M)" >> $L; exit 1; }
echo "i8c_ft trained $(date +%H:%M)" >> $L
for a in i8c_base i8c_ft; do
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "I8c failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
done
test -e data/kit/rebuild/exp_I8c.log || eval $P scripts/global/rebuild_t46_score.py t46c_wind_half i8c_base t59p_uvrh t59p_uvrh_s100 i8c_ft > data/kit/rebuild/exp_I8c.log 2>&1
echo "I8c scored $(date +%H:%M)" >> $L
