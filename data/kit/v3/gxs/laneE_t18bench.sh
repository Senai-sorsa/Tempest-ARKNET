#!/bin/bash
# V3 s1.195 part 1 (inference only): t40 benches of the recipe inputs (3 4k seeds, 3 16k seeds, i5e_base); GPU idle, allowed early
cd /c/Users/Senai/Tempest-ARKNET
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 nice -n 19 .venv/Scripts/python -W ignore"
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
echo "laneE_t18bench start $(date '+%m-%d %H:%M')" >> $L
for m in gxs_lr4nf4k_s100 gxs_lr4nf4k_s200 gxs_lr4nf4k_s300 gxs_lr4nf4kb16_s100 gxs_lr4nf4kb16_s200 gxs_lr4nf4kb16_s300 i5e_base; do
  o=t40_$m
  until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
  test -e data/kit/rebuild/$o.npz || eval $P -u scripts/global/rebuild_bench.py model --tag t40 --pt models/rebuild/$m.pt --raw --ix-fill0 --ztrop $Z --model-out $o > $G/bench_$o.log 2>&1
  test -e data/kit/rebuild/$o.npz || echo "$o FAILED bench $(date '+%m-%d %H:%M')" >> $L
done
echo "laneE_t18bench done $(date '+%m-%d %H:%M')" >> $L
