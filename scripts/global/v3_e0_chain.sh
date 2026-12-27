cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 E0 mini baseline (V3_FINAL_PLAN §4): train e0_mini (i5e_base recipe, width 192), bench raw, score vs i5e_base + clim. nohup bash <file> &
L=data/kit/v3/e0/chain_e0.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 nice .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
a=e0_mini; D=data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz
until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
ramok; echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/v3/e0/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "E0 failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/v3/e0/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "E0 failed: bench $(date +%H:%M)" >> $L; exit 1; }
ramok; eval $P scripts/global/v3_e0_mini_score.py $a > data/kit/v3/e0/score_$a.log 2>&1
echo "E0 scored $(date +%H:%M)" >> $L
