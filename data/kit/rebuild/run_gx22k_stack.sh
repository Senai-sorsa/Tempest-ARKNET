cd /c/Users/Senai/Tempest-ARKNET
# 0kl: b5 benches for the three GX22k seeds (CPU), then the stacked comparison. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_GX22kS.log
P="CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
for a in gx22k_tfade3 gx22k_tfade3_s100 gx22k_tfade3_s200; do
  until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
  test -e data/kit/rebuild/b5_$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --tag b5 --model-out b5_$a > data/kit/rebuild/bench_b5_$a.log 2>&1
  test -e data/kit/rebuild/b5_$a.npz || { echo "GX22kS failed: b5 $a $(date +%H:%M)" >> $L; exit 1; }
  echo "b5 $a $(date +%H:%M)" >> $L
done
eval $P -u data/kit/rebuild/gx22k_stack.py > data/kit/rebuild/exp_GX22kS.log 2>&1 && echo "GX22kS scored $(date +%H:%M)" >> $L || echo "GX22kS failed: score $(date +%H:%M)" >> $L
