cd /c/Users/Senai/Tempest-ARKNET
# 0ir gate 2: after run_gxcs1.sh scores, bench gxcs1 on B5 2021 (V3 / CM1c refit) and run stack_gxcs1.py. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_GXCS1.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=gxcs1
until grep -q "GXCS1 scored\|GXCS1 failed" $L 2>/dev/null; do sleep 120; done
grep -q "GXCS1 failed" $L && exit 1
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
test -e data/kit/rebuild/b5_$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --tag b5 --model-out b5_$a > data/kit/rebuild/bench_b5_$a.log 2>&1
test -e data/kit/rebuild/b5_$a.npz || { echo "GXCS1 gate2 failed: b5 bench $(date +%H:%M)" >> $L; exit 1; }
eval $P data/kit/rebuild/stack_gxcs1.py > data/kit/rebuild/exp_GXCS1_gate2.log 2>&1
echo "GXCS1 gate2 scored $(date +%H:%M)" >> $L
