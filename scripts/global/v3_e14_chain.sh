cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 s1.44 diagnosis (2026-12-17): after E13, bench e0_mini through the served path (spread calibration + climatology blend, no --raw)
# to see whether the 10x excess of statically unstable layers (N2 <= 0, raw benches 2.3 % vs truth 0.2 %; v1.001 dev_model 0.2 %) survives serving.
L=data/kit/v3/e0/chain_e14.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 nice .venv/Scripts/python -W ignore"
until grep -q "^E13 scored" data/kit/v3/e0/chain_e13.log 2>/dev/null; do sleep 120; done
echo "e0_mini_cal bench start $(date +%H:%M)" >> $L
test -e data/kit/rebuild/e0_mini_cal.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/e0_mini.pt --model-out e0_mini_cal > data/kit/v3/e0/bench_e0_mini_cal.log 2>&1
test -e data/kit/rebuild/e0_mini_cal.npz && echo "E14 benched $(date +%H:%M)" >> $L || echo "E14 failed: bench $(date +%H:%M)" >> $L
