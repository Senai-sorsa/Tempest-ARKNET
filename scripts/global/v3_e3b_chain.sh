cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 E3b (2026-12-16): per-variable variogram weight arms (vario_var_weight), after the E3 restart chain; one GPU train at a time; score vs e0_mini with e3_v10.
L=data/kit/v3/e0/chain_e3b.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 nice .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
D=data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz
until grep -q "E3 rescored (with lr8v03)\|E3 failed: e3_lr8v03 retrain" data/kit/v3/e0/chain_e3.log 2>/dev/null; do sleep 60; done
for a in e3b_uv10 e3b_uvT3 e3b_uv20; do
  until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
  ramok; echo "$a train start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/v3/e0/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "E3b failed: $a train $(date +%H:%M)" >> $L; continue; }
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/v3/e0/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || echo "E3b failed: $a bench $(date +%H:%M)" >> $L
done
ramok; eval $P scripts/global/v3_e_score.py e0_mini e3_v10 e3b_uv10 e3b_uvT3 e3b_uv20 > data/kit/v3/e0/score_e3b.log 2>&1
echo "E3b scored $(date +%H:%M)" >> $L
