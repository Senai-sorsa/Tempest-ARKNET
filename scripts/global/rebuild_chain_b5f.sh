cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# B5f (copied from rebuild_chain_template.sh): T46c on <= 2018, then T59p recipe on <= 2018, both benched on 2019-21 (--tag b5). Waits for H1c. Run with nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
gpuok() { until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done; }
until grep -q "H1c scored\|h1c_head_cum_lr1e2 no bench\|h1c_head_cum_lr1e2 train failed" $L; do sleep 60; done
gpuok; ramok; echo "t46c_le2018 train start $(date +%H:%M)" >> $L
test -e models/rebuild/t46c_le2018.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad.npz --out models/rebuild/t46c_le2018.pt --max-year 2018 --min-year 1991 --config configs/rebuild/t46c_wind_half.toml > data/kit/rebuild/train_t46c_le2018.log 2>&1
test -e models/rebuild/t46c_le2018.pt || { echo "t46c_le2018 train failed $(date +%H:%M)" >> $L; exit 1; }
echo "t46c_le2018 trained $(date +%H:%M)" >> $L
gpuok; ramok
test -e models/rebuild/t59p_b5f.pt || eval $P -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uv.npz --out models/rebuild/t59p_b5f.pt --max-year 2018 --min-year 1991 --config configs/rebuild/t59p_b5f.toml > data/kit/rebuild/train_t59p_b5f.log 2>&1
test -e models/rebuild/t59p_b5f.pt || { echo "t59p_b5f train failed $(date +%H:%M)" >> $L; exit 1; }
echo "t59p_b5f trained $(date +%H:%M)" >> $L
for a in t46c_le2018 t59p_b5f; do
  ramok; test -e data/kit/rebuild/b5_$a.npz || eval $P -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/$a.pt --raw --model-out b5_$a > data/kit/rebuild/bench_b5_$a.log 2>&1
done
test -e data/kit/rebuild/exp_B5f.log || eval $P scripts/global/rebuild_b5_score.py t46c_le2018 t59p_b5f t46c_wind_half t59p_le2018 t59p_balloon_wbank_t17s500 > data/kit/rebuild/exp_B5f.log 2>&1
echo "B5f scored $(date +%H:%M)" >> $L
