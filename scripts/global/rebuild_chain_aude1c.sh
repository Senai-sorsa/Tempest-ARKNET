cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# AUD-E1c: seed-100 replicas of the gap-5 (AUD-E1b) and gap-2 (adopted) recipes, for a paired 2-seed comparison. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
gpuok() { until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done; }
tr() {  # arm data
  gpuok; ramok
  test -e models/rebuild/$1.pt || eval $P -u -m tempest.generator.train --data $2 --out models/rebuild/$1.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$1.toml > data/kit/rebuild/train_$1.log 2>&1
  test -e models/rebuild/$1.pt || { echo "AUDE1c failed: $1 train $(date +%H:%M)" >> $L; exit 1; }
  echo "$1 trained $(date +%H:%M)" >> $L
}
echo "AUDE1c start $(date +%H:%M)" >> $L
tr t46c_g5L_s100 data/train/rebuild_g4v3_1M_vfad_g5.npz
tr t59p_uvrh_g5L_s100 data/train/rebuild_balloon_ft_uvrh_g5.npz
tr t46c_wind_half_s100 data/train/rebuild_g4v3_1M_vfad.npz
tr t59p_uvrh_s100 data/train/rebuild_balloon_ft_uvrh.npz
for a in t59p_uvrh_g5L_s100 t59p_uvrh_s100; do
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "AUDE1c failed: $a bench $(date +%H:%M)" >> $L; exit 1; }
done
test -e data/kit/rebuild/exp_AUDE1c.log || eval $P scripts/global/rebuild_t46_score.py t59p_uvrh t59p_uvrh_s100 t59p_uvrh_g5L t59p_uvrh_g5L_s100 > data/kit/rebuild/exp_AUDE1c.log 2>&1
echo "AUDE1c scored $(date +%H:%M)" >> $L
