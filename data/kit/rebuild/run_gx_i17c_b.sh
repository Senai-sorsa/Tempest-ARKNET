cd /c/Users/Senai/Tempest-ARKNET
# GX-I17c resume (2026-12-09 01:5x): the first bench stopped at a 2024-03 case (BoM RMM ends 2024-02-24); re-bench with --ix-fill0 (2024+ cases only), then score as run_gx_i17c.sh.
L=data/kit/rebuild/chain_GXI17c.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=gx_i17c
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
echo "$a bench restart (--ix-fill0) $(date +%H:%M)" >> $L
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "GXI17c failed: bench2 $(date +%H:%M)" >> $L; exit 1; }
echo "$a benched $(date +%H:%M)" >> $L
eval $P scripts/global/rebuild_t46_score.py ra78h_tz1k gx19b_ple16 $a > data/kit/rebuild/exp_GXI17c.log 2>&1
eval ALLDEV=1 $P $S/dev_vs.py ra78h_tz1k gx19b_ple16 $a > data/kit/rebuild/exp_GXI17c_devvs.log 2>&1
echo "GXI17c scored $(date +%H:%M)" >> $L
