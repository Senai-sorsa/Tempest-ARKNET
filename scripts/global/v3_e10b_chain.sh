cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 E10 retry (0pw): the cond_phys head OOM'd in its one-pass to_physical (fixed: chunked); after the first chain, train it and eval both heads.
L=data/kit/v3/e10/chain_e10.log
P="CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=4 nice .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
until grep -q "^E10 scored" $L; do sleep 60; done
ramok; echo "e10_wh_cp retry start $(date +%H:%M)" >> $L
test -e models/rebuild/e10_wh_cp.pt || eval $P -u scripts/global/v3_e10_whead.py train --inputs cond_phys --out models/rebuild/e10_wh_cp.pt > data/kit/v3/e10/train_e10_wh_cp_r2.log 2>&1
test -e models/rebuild/e10_wh_cp.pt || { echo "E10b failed: cp train $(date +%H:%M)" >> $L; exit 1; }
ramok; eval $P -u scripts/global/v3_e10_whead.py eval --gen models/rebuild/e0_mini.pt --heads models/rebuild/e10_wh_cp.pt models/rebuild/e10_wh_c.pt > data/kit/v3/e10/eval_e10b.log 2>&1
echo "E10b scored $(date +%H:%M)" >> $L
