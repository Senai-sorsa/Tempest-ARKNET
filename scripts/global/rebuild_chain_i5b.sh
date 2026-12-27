cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# I5 ladder v2 = I5b: station-scale ETOPO terrain inputs (tf_). Overlays once ETOPO is local and the I6v3 CPU job is done, base + ft after I4c (GPU). Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done; }
gpuok() { until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done; }
until grep -q "ETOPO2 done\|ETOPO2 failed" $L; do sleep 60; done
grep -q "ETOPO2 done" $L || { echo "I5b failed: no ETOPO $(date +%H:%M)" >> $L; exit 1; }
until grep -q "I6v3 scored\|I6v3 failed" $L; do sleep 60; done
for s in rebuild_g4v3_1M_vfad rebuild_balloon_ft_uvrh; do
  ramok; test -e data/train/${s}_tf.npz || eval $P -u scripts/global/add_terrain_fine_feature.py data/train/$s.npz data/train/${s}_tf.npz >> data/kit/rebuild/i5b_overlay.log 2>&1
  test -e data/train/${s}_tf.npz || { echo "I5b failed: overlay $s $(date +%H:%M)" >> $L; exit 1; }
done
echo "I5b overlays built $(date +%H:%M)" >> $L
# I5 v3 fix (10:5x): balloon ft rows sit on store points ~10 km from their station, the bench uses the station: ft terrain at the IGRA station
ramok; test -e data/train/rebuild_balloon_ft_uvrh_tfs.npz || eval $P -u scripts/global/add_terrain_fine_feature.py data/train/rebuild_balloon_ft_uvrh.npz data/train/rebuild_balloon_ft_uvrh_tfs.npz --station >> data/kit/rebuild/i5b_overlay.log 2>&1
test -e data/train/rebuild_balloon_ft_uvrh_tfs.npz || { echo "I5b failed: station overlay $(date +%H:%M)" >> $L; exit 1; }
echo "I5b station overlay built $(date +%H:%M)" >> $L
until grep -q "I4c scored\|I4c failed" $L; do sleep 60; done
gpuok; ramok; echo "I5b start $(date +%H:%M)" >> $L
test -e models/rebuild/i5b_base.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_tf.npz --out models/rebuild/i5b_base.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i5b_base.toml > data/kit/rebuild/train_i5b_base.log 2>&1
test -e models/rebuild/i5b_base.pt || { echo "I5b failed: base train $(date +%H:%M)" >> $L; exit 1; }
echo "i5b_base trained $(date +%H:%M)" >> $L
gpuok; ramok
test -e models/rebuild/i5b_ft.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_tfs.npz --out models/rebuild/i5b_ft.pt --max-year 2021 --min-year 1991 --config configs/rebuild/i5b_ft.toml > data/kit/rebuild/train_i5b_ft.log 2>&1
test -e models/rebuild/i5b_ft.pt || { echo "I5b failed: ft train $(date +%H:%M)" >> $L; exit 1; }
echo "i5b_ft trained $(date +%H:%M)" >> $L
for a in i5b_base i5b_ft; do
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "I5b failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
done
test -e data/kit/rebuild/exp_I5b.log || eval $P scripts/global/rebuild_t46_score.py t46c_wind_half i5b_base t59p_uvrh t59p_uvrh_s100 i5b_ft > data/kit/rebuild/exp_I5b.log 2>&1
echo "I5b scored $(date +%H:%M)" >> $L
