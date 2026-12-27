cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 s1.40: b5 (2019-21) benches of the e8_i8b seed pair for the lapse-map 2-seed check; waits for the b5_e0_mini bench.
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 nice .venv/Scripts/python -W ignore"
L=data/kit/v3/e0/chain_s140.log
until test -e data/kit/rebuild/b5_e0_mini.npz; do sleep 60; done
for a in e8_i8b e8_i8b_s1; do
  test -e data/kit/rebuild/b5_$a.npz || eval $P -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/$a.pt --raw --model-out b5_$a > data/kit/v3/e0/bench_b5_$a.log 2>&1
  test -e data/kit/rebuild/b5_$a.npz && echo "b5 $a done $(date +%H:%M)" >> $L || echo "b5 $a failed $(date +%H:%M)" >> $L
done
echo "S140 b5 done $(date +%H:%M)" >> $L
