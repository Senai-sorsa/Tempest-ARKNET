cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 E3 variogram / smooth-noise bench (V3_FINAL_PLAN §4): after the E2 chain, train e3_v01 / e3_v03 / e3_v10 / e3_lr8v03 (one at a time on the GPU), bench raw, score vs e0_mini.
L=data/kit/v3/e0/chain_e3.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 nice .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
D=data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz
until grep -q "E2 scored\|E2 skipped" data/kit/v3/e0/chain_e2.log 2>/dev/null; do sleep 60; done
grep -q "E0 failed" data/kit/v3/e0/chain_e0.log && { echo "E3 skipped: E0 failed $(date +%H:%M)" >> $L; exit 1; }
for a in e3_v01 e3_v03 e3_v10 e3_lr8v03; do
  until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
  ramok; echo "$a train start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/v3/e0/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "E3 failed: $a train $(date +%H:%M)" >> $L; continue; }
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/v3/e0/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || echo "E3 failed: $a bench $(date +%H:%M)" >> $L
done
ramok; eval $P scripts/global/v3_e_score.py e0_mini e3_v01 e3_v03 e3_v10 e3_lr8v03 > data/kit/v3/e0/score_e3.log 2>&1
echo "E3 scored $(date +%H:%M)" >> $L
