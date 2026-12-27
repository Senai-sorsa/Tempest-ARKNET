cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# AUD-E1: T46c and T59p_uvrh retrained with vf50 -> vf50g5 (gap 5 days), MAXY 2021, benched on DEV 2022-23. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
gpuok() { until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done; }
gpuok; ramok; echo "AUDE1 start $(date +%H:%M)" >> $L
test -e models/rebuild/t46c_g5.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_g5.npz --out models/rebuild/t46c_g5.pt --max-year 2021 --min-year 1991 --config configs/rebuild/t46c_g5.toml > data/kit/rebuild/train_t46c_g5.log 2>&1
test -e models/rebuild/t46c_g5.pt || { echo "AUDE1 failed: t46c_g5 train $(date +%H:%M)" >> $L; exit 1; }
echo "t46c_g5 trained $(date +%H:%M)" >> $L
gpuok; ramok
test -e models/rebuild/t59p_uvrh_g5.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrh_g5.npz --out models/rebuild/t59p_uvrh_g5.pt --max-year 2021 --min-year 1991 --config configs/rebuild/t59p_uvrh_g5.toml > data/kit/rebuild/train_t59p_uvrh_g5.log 2>&1
test -e models/rebuild/t59p_uvrh_g5.pt || { echo "AUDE1 failed: t59p_uvrh_g5 train $(date +%H:%M)" >> $L; exit 1; }
echo "t59p_uvrh_g5 trained $(date +%H:%M)" >> $L
for a in t46c_g5 t59p_uvrh_g5; do
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "AUDE1 failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
done
test -e data/kit/rebuild/exp_AUDE1.log || eval $P scripts/global/rebuild_t46_score.py t46c_wind_half t46c_g5 t59p_uvrh t59p_uvrh_g5 > data/kit/rebuild/exp_AUDE1.log 2>&1
echo "AUDE1 scored $(date +%H:%M)" >> $L
