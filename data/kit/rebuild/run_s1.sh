cd /c/Users/Senai/Tempest-ARKNET
# S1 combined-stack check: GX19b terrain model + RV1 mean shrink (k refit on GX19b B5 members <= 2021, judged DEV 2022-23).
# Rule (set before the run): RV1 V3 on gx19b_ple16 passes the RV1 rule (v 5-12 or 12-18 km >= 0.5 pt better, station-block CI < 0, no band worse)
# AND its v gain is within +-50 % of the gain on ra78h_tz1k (0fu) -> the two layers add. Waits for the DP5 interim run (one bench at a time).
L=data/kit/rebuild/chain_S1.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
a=gx19b_ple16
until [ -s data/kit/rebuild/dp5_cloudnet_interim.log ] || grep -qE "Traceback|Error" data/kit/rebuild/bench_cn_ra78h_tz1k.log data/kit/rebuild/dp5_cases_interim.log 2>/dev/null; do sleep 60; done
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
echo "S1 start $(date +%H:%M)" >> $L
test -e data/kit/rebuild/b5_$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --tag b5 --model-out b5_$a > data/kit/rebuild/bench_b5_$a.log 2>&1
test -e data/kit/rebuild/b5_$a.npz || { echo "S1 failed: bench $(date +%H:%M)" >> $L; exit 1; }
eval RV1_MODEL=$a $P -u data/kit/rebuild/rv1_vshrink.py > data/kit/rebuild/s1_rv1_on_gx19b.log 2>&1 && echo "S1 scored $(date +%H:%M)" >> $L || echo "S1 failed: rv1 $(date +%H:%M)" >> $L
