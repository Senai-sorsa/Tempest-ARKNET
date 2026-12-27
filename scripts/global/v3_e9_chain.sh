cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 s1.42 B4 (V3_SPRINT_PLAN s1.42): after the E8 chain, train e9_sm, e9_smr, e9_smr_s1 on the e0_mini data, bench raw, score (generic + BL).
L=data/kit/v3/e0/chain_e9.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 nice .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
D=data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz
until grep -q "^E8 scored" data/kit/v3/e0/chain_e8.log 2>/dev/null; do sleep 120; done
for a in e9_sm e9_smr e9_smr_s1; do
  until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
  ramok; echo "$a train start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/v3/e0/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "E9 failed: $a train $(date +%H:%M)" >> $L; continue; }
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/v3/e0/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || echo "E9 failed: $a bench $(date +%H:%M)" >> $L
done
ramok; eval "E_TARGETS='crps T 0-1 km'" $P scripts/global/v3_e_score.py e0_mini e9_sm e9_smr e9_smr_s1 > data/kit/v3/e0/score_e9.log 2>&1
eval $P scripts/global/v3_bl_score.py e9_sm e9_smr e9_smr_s1 > data/kit/v3/e0/score_e9_bl.log 2>&1
eval $P scripts/global/v3_bl_score.py e0_mini e9_sm e9_smr e9_smr_s1 > data/kit/v3/e0/score_e9_bl0.log 2>&1
echo "E9 scored $(date +%H:%M)" >> $L
