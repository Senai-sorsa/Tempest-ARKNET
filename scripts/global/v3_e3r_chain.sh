cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 E3 restart (2026-12-16): e3_lr8v03 train was cut at 18:49 (no traceback); retrain it after the E5 chain frees the GPU, bench, score all E3 arms (new log tags).
L=data/kit/v3/e0/chain_e3.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 nice .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
D=data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz
a=e3_lr8v03
until grep -q "E5 scored\|E5 skipped" data/kit/v3/e0/chain_e5.log 2>/dev/null; do sleep 60; done
until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
ramok; echo "$a retrain start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/v3/e0/train_${a}_r2.log 2>&1
test -e models/rebuild/$a.pt || { echo "E3 failed: $a retrain $(date +%H:%M)" >> $L; exit 1; }
ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/v3/e0/bench_${a}_r2.log 2>&1
ramok; eval $P scripts/global/v3_e_score.py e0_mini e3_v01 e3_v03 e3_v10 e3_lr8v03 > data/kit/v3/e0/score_e3_r3.log 2>&1
echo "E3 rescored (with lr8v03) $(date +%H:%M)" >> $L
