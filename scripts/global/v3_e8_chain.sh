cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 s1.33 I8b bench (V3_SPRINT_PLAN s1.33): after the i8b bank, build the overlay, train e8_i8b (seed 0) and e8_i8b_s1 (seed 1), bench raw, score vs e0_mini.
L=data/kit/v3/e0/chain_e8.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 nice .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
S=data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz
D=data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_i8b.npz
B=models/global/i8b_bank_le2020.npz
until test -e $B && grep -q "^wrote" data/kit/v3/e0/i8b_bank_r2.log 2>/dev/null; do sleep 60; done
ramok; test -e $D || eval $P -u scripts/global/add_i8b_loo_clim.py overlay $S $D > data/kit/v3/e0/e8_overlay.log 2>&1
test -e $D || { echo "E8 failed: overlay $(date +%H:%M)" >> $L; exit 1; }
echo "E8 overlay ok $(date +%H:%M)" >> $L
for a in e8_i8b e8_i8b_s1; do
  until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
  ramok; echo "$a train start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/v3/e0/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "E8 failed: $a train $(date +%H:%M)" >> $L; continue; }
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/v3/e0/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || echo "E8 failed: $a bench $(date +%H:%M)" >> $L
done
ramok; eval "E_TARGETS='crps T 0-1 km,crps u 0-1 km,crps v 0-1 km'" $P scripts/global/v3_e_score.py e0_mini e8_i8b e8_i8b_s1 > data/kit/v3/e0/score_e8.log 2>&1
echo "E8 scored $(date +%H:%M)" >> $L
