cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 s1.44 (V3_SPRINT_PLAN s1.44): train e15_s2e5 and e15_s1e5 (depart_stab_n2 2e-5, 1e-5) on the e0_mini data, bench raw, score vs e0_mini.
L=data/kit/v3/e0/chain_e15.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 nice .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
D=data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz
until grep -q "^E14" data/kit/v3/e0/chain_e14.log 2>/dev/null || ! pgrep -f v3_e14_chain >/dev/null; do sleep 120; done
for a in e15_s2e5 e15_s1e5; do
  until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
  ramok; echo "$a train start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/v3/e0/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "E15 failed: $a train $(date +%H:%M)" >> $L; continue; }
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/v3/e0/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || echo "E15 failed: $a bench $(date +%H:%M)" >> $L
done
ramok; eval $P scripts/global/v3_e_score.py e0_mini e15_s2e5 e15_s1e5 > data/kit/v3/e0/score_e15.log 2>&1
echo "E15 scored $(date +%H:%M)" >> $L
