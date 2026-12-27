cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 E3c (2026-12-17, 0qo): seed twin + variants of the passing e3_lr8v03 line (lowrank_k 16, vario 0.5); one GPU train at a time; score vs e0_mini with e3_lr8v03.
L=data/kit/v3/e0/chain_e3c.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 nice .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
D=data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz
for a in e3c_lr8v03_s1 e3c_lr16v03 e3c_lr8v05; do
  until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
  ramok; echo "$a train start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/v3/e0/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "E3c failed: $a train $(date +%H:%M)" >> $L; continue; }
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/v3/e0/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || echo "E3c failed: $a bench $(date +%H:%M)" >> $L
done
ramok; eval $P scripts/global/v3_e_score.py e0_mini e3_lr8v03 e3c_lr8v03_s1 e3c_lr16v03 e3c_lr8v05 > data/kit/v3/e0/score_e3c.log 2>&1
echo "E3c scored $(date +%H:%M)" >> $L
