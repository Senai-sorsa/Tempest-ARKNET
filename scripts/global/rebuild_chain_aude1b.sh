cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# AUD-E1b: AUD-E1 rerun with linear_features vf50g5 (AUD-E1 silently dropped the vortex linear term), MAXY 2021, benched on DEV 2022-23. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
gpuok() { until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done; }
gpuok; ramok; echo "AUDE1b start $(date +%H:%M)" >> $L
test -e models/rebuild/t46c_g5L.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_g5.npz --out models/rebuild/t46c_g5L.pt --max-year 2021 --min-year 1991 --config configs/rebuild/t46c_g5L.toml > data/kit/rebuild/train_t46c_g5L.log 2>&1
test -e models/rebuild/t46c_g5L.pt || { echo "AUDE1b failed: t46c_g5L train $(date +%H:%M)" >> $L; exit 1; }
echo "t46c_g5L trained $(date +%H:%M)" >> $L
gpuok; ramok
test -e models/rebuild/t59p_uvrh_g5L.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_g5.npz --out models/rebuild/t59p_uvrh_g5L.pt --max-year 2021 --min-year 1991 --config configs/rebuild/t59p_uvrh_g5L.toml > data/kit/rebuild/train_t59p_uvrh_g5L.log 2>&1
test -e models/rebuild/t59p_uvrh_g5L.pt || { echo "AUDE1b failed: t59p_uvrh_g5L train $(date +%H:%M)" >> $L; exit 1; }
echo "t59p_uvrh_g5L trained $(date +%H:%M)" >> $L
for a in t46c_g5L t59p_uvrh_g5L; do
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "AUDE1b failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
done
test -e data/kit/rebuild/exp_AUDE1b.log || eval $P scripts/global/rebuild_t46_score.py t46c_wind_half t46c_g5 t46c_g5L t59p_uvrh t59p_uvrh_g5 t59p_uvrh_g5L > data/kit/rebuild/exp_AUDE1b.log 2>&1
echo "AUDE1b scored $(date +%H:%M)" >> $L
