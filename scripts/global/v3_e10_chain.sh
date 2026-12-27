cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 E10 (0pw): w side head re-fit on the V3 build (cond_phys = V2 design, cond = features only), CPU, then DEV eval with e0_mini members.
L=data/kit/v3/e10/chain_e10.log
P="CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=4 nice .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
for i in cp c; do
  inp=$([ $i = cp ] && echo cond_phys || echo cond)
  ramok; echo "e10_wh_$i train start $(date +%H:%M)" >> $L
  test -e models/rebuild/e10_wh_$i.pt || eval $P -u scripts/global/v3_e10_whead.py train --inputs $inp --out models/rebuild/e10_wh_$i.pt > data/kit/v3/e10/train_e10_wh_$i.log 2>&1
  test -e models/rebuild/e10_wh_$i.pt || echo "E10 failed: e10_wh_$i train $(date +%H:%M)" >> $L
done
ramok; eval $P -u scripts/global/v3_e10_whead.py eval --gen models/rebuild/e0_mini.pt --heads models/rebuild/e10_wh_cp.pt models/rebuild/e10_wh_c.pt > data/kit/v3/e10/eval_e10.log 2>&1
echo "E10 scored $(date +%H:%M)" >> $L
