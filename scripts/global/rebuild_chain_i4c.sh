cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# I4 ladder v3 = I4c: <= 2020 cloud / boundary-layer climatology inputs (cc_). Overlays after the I8d bank frees the CPU slot, base + ft after I8d (GPU). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done; }
gpuok() { until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done; }
CT=models/global/cloud_clim_le2020.npz
until grep -q "I8d bank built\|I8d failed" $L; do sleep 60; done
until test -e $CT || grep -q "Error\|Traceback" data/kit/rebuild/i4c_clim.log; do sleep 60; done
test -e $CT || { echo "I4c failed: cloud clim fit $(date +%H:%M)" >> $L; exit 1; }
for s in rebuild_g4v3_1M_vfad rebuild_balloon_ft_uvrh; do
  ramok; test -e data/train/${s}_cc.npz || eval $P -u scripts/global/add_cloud_clim_feature.py overlay data/train/$s.npz data/train/${s}_cc.npz $CT >> data/kit/rebuild/i4c_overlay.log 2>&1
  test -e data/train/${s}_cc.npz || { echo "I4c failed: overlay $s $(date +%H:%M)" >> $L; exit 1; }
done
echo "I4c overlays built $(date +%H:%M)" >> $L
until grep -q "I8d scored\|I8d failed" $L; do sleep 60; done
gpuok; ramok; echo "I4c start $(date +%H:%M)" >> $L
test -e models/rebuild/i4c_base.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_cc.npz --out models/rebuild/i4c_base.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i4c_base.toml > data/kit/rebuild/train_i4c_base.log 2>&1
test -e models/rebuild/i4c_base.pt || { echo "I4c failed: base train $(date +%H:%M)" >> $L; exit 1; }
echo "i4c_base trained $(date +%H:%M)" >> $L
gpuok; ramok
test -e models/rebuild/i4c_ft.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_cc.npz --out models/rebuild/i4c_ft.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i4c_ft.toml > data/kit/rebuild/train_i4c_ft.log 2>&1
test -e models/rebuild/i4c_ft.pt || { echo "I4c failed: ft train $(date +%H:%M)" >> $L; exit 1; }
echo "i4c_ft trained $(date +%H:%M)" >> $L
for a in i4c_base i4c_ft; do
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "I4c failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
done
ramok; test -e data/kit/rebuild/rh_i4c_ft.npz || eval $P -u scripts/global/rebuild_rh.py model --pt models/rebuild/i4c_ft.pt --raw --model-out rh_i4c_ft > data/kit/rebuild/bench_rh_i4c_ft.log 2>&1
test -e data/kit/rebuild/exp_I4c.log || eval $P scripts/global/rebuild_t46_score.py t46c_wind_half i4c_base t59p_uvrh t59p_uvrh_s100 i4c_ft > data/kit/rebuild/exp_I4c.log 2>&1
test -e data/kit/rebuild/exp_RH_I4c.log || eval $P scripts/global/rebuild_rh.py score rh_t59p_uvrh rh_i4c_ft clim > data/kit/rebuild/exp_RH_I4c.log 2>&1
test -e data/kit/rebuild/innov_I4c_sat.log || eval $P scripts/global/innov_diag.py sat t59p_uvrh i4c_ft > data/kit/rebuild/innov_I4c_sat.log 2>&1
echo "I4c scored $(date +%H:%M)" >> $L
